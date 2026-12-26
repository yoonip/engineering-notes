`timescale 1ns/1ps
package registers_pkg;
  import uvm_pkg::*;
  import bus_pkg::*;
  `include "uvm_macros.svh"

  class word_reg extends uvm_reg;
    `uvm_object_utils(word_reg)
    uvm_reg_field value;
    function new(string name="word_reg");
      super.new(name, 32, UVM_NO_COVERAGE);
    endfunction
    function void build(string rights, bit [31:0] reset_value);
      value = uvm_reg_field::type_id::create("value");
      value.configure(this, 32, 0, rights, 0, uvm_reg_data_t'(reset_value), 1, 0, 0);
    endfunction
  endclass

  class peripheral extends uvm_reg_block;
    `uvm_object_utils(peripheral)
    word_reg control, scratch, ident;
    function new(string name="peripheral");
      super.new(name, UVM_NO_COVERAGE);
    endfunction
    function word_reg add_word(string name, int unsigned offset,
                               string access, bit [31:0] reset_value);
      word_reg r = word_reg::type_id::create(name);
      r.configure(this);
      r.build(access, reset_value);
      default_map.add_reg(r, uvm_reg_addr_t'(offset), access);
      return r;
    endfunction
    function void build();
      default_map = create_map("apb", 0, 4, UVM_LITTLE_ENDIAN, 1);
      control = add_word("control", 0, "RW", 0);
      scratch = add_word("scratch", 4, "RW", 0);
      ident   = add_word("ident",   8, "RO", 32'h5349_5001);
      lock_model();
    endfunction
  endclass

  class apb_adapter extends uvm_reg_adapter;
    `uvm_object_utils(apb_adapter)
    function new(string name="apb_adapter");
      super.new(name);
      supports_byte_enable = 0;
      provides_responses = 0;
    endfunction
    virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw);
      bus_item t = bus_item::type_id::create("access");
      if (rw.addr > 32'hffff_ffff)
        `uvm_fatal("ADDR_WIDTH", "Upper address bits would be lost")
      t.wr = rw.kind == UVM_WRITE;
      t.addr = rw.addr[31:0];
      t.wdata = t.wr ? rw.data[31:0] : 0;
      return t;
    endfunction
    virtual function void bus2reg(uvm_sequence_item bus_item,
                                  ref uvm_reg_bus_op rw);
      bus_pkg::bus_item t;
      if (!$cast(t, bus_item))
        `uvm_fatal("CAST", "Expected bus_item")
      rw.addr = uvm_reg_addr_t'(t.addr);
      rw.kind = t.wr ? UVM_WRITE : UVM_READ;
      rw.data = uvm_reg_data_t'(t.wr ? t.wdata : t.rdata);
      rw.n_bits = 32;
      rw.byte_en = '1;
      if (t.err !== 1'b0) rw.status = UVM_NOT_OK;
      else if (!t.wr && $isunknown(t.rdata)) rw.status = UVM_HAS_X;
      else rw.status = UVM_IS_OK;
    endfunction
  endclass

  // A rejected transfer must not affect the mirror.
  class response_filter extends uvm_subscriber #(bus_item);
    `uvm_component_utils(response_filter)
    uvm_analysis_port #(bus_item) accepted;
    int unsigned total, rejected, dropped;
    function new(string name, uvm_component parent);
      super.new(name, parent);
      accepted = new("accepted", this);
    endfunction
    virtual function void write(bus_item t);
      total++;
      if ($isunknown(t.err) || (!t.wr && $isunknown(t.rdata)))
        `uvm_error("UNKNOWN", "Bus response contains X/Z")
      else if (t.err) rejected++;
      else if ($test$plusargs("INJECT") && t.wr && t.addr == 4 &&
               t.wdata == 32'hca11_ab1e)
        dropped++;
      else accepted.write(t);
    endfunction
  endclass

  class register_test extends uvm_test;
    `uvm_component_utils(register_test)
    apb_port agent;
    peripheral model;
    apb_adapter adapter;
    response_filter gate;
    uvm_reg_predictor #(bus_item) predictor;
    int unsigned failures;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      agent = apb_port::type_id::create("agent", this);
      model = peripheral::type_id::create("model");
      model.build();
      adapter = apb_adapter::type_id::create("adapter");
      gate = response_filter::type_id::create("gate", this);
      predictor = new("predictor", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      model.default_map.set_sequencer(agent.sqr, adapter);
      model.default_map.set_auto_predict(0);
      predictor.map = model.default_map;
      predictor.adapter = adapter;
      agent.monitor.observed.connect(gate.analysis_export);
      gate.accepted.connect(predictor.bus_in);
    endfunction
    function void expect_ok(uvm_status_e status, string operation);
      if (status != UVM_IS_OK) begin
        failures++;
        `uvm_error("ACCESS", operation)
      end
    endfunction
    function void check_word(string where, uvm_reg_data_t actual, uvm_reg_data_t expected);
      if (actual !== expected) begin
        failures++;
        `uvm_error("MIRROR_DIFF",
          $sformatf("%s expected=%h got=%h", where, expected, actual))
      end
    endfunction
    task native(bit wr, bit [31:0] a, d, bit denied);
      native_op seq = native_op::type_id::create("direct");
      seq.wr = wr;
      seq.addr = a;
      seq.data = d;
      seq.expect_failure = denied;
      seq.start(agent.sqr);
    endtask
    task run_phase(uvm_phase phase);
      uvm_status_e status;
      uvm_reg_data_t data;
      phase.raise_objection(this);
      wait (agent.driver.vif.reset_n === 1'b1);
      model.reset();

      model.control.mirror(status, UVM_CHECK, UVM_FRONTDOOR); // 1
      expect_ok(status, "control after reset");
      model.control.set(32'h0000_0081);
      check_word("desired", model.control.get(), 32'h81);
      check_word("before update", model.control.get_mirrored_value(), 0);
      model.control.update(status, UVM_FRONTDOOR);             // 2
      expect_ok(status, "control update");
      check_word("control", model.control.get_mirrored_value(), 32'h81);
      model.control.update(status, UVM_FRONTDOOR);             // no transfer
      if (gate.total != 2) `uvm_error("REDUNDANT", "Expected two transfers")

      model.scratch.write(status, 32'h0102_0304, UVM_FRONTDOOR); // 3
      expect_ok(status, "scratch write");
      model.scratch.read(status, data, UVM_FRONTDOOR);           // 4
      expect_ok(status, "scratch read");
      check_word("readback", data, 32'h0102_0304);
      native(1, 4, 32'hca11_ab1e, 0);                          // 5
      check_word("native write", model.scratch.get_mirrored_value(), 32'hca11_ab1e);
      model.scratch.mirror(status, UVM_CHECK, UVM_FRONTDOOR);    // 6
      expect_ok(status, "scratch mirror");
      model.ident.read(status, data, UVM_FRONTDOOR);             // 7
      expect_ok(status, "ID");
      check_word("ID read", data, 32'h5349_5001);
      native(1, 8, '1, 1);                                     // 8
      native(0, 12, 0, 1);                                     // 9
      check_word("rejected write", model.ident.get_mirrored_value(), 32'h5349_5001);
      model.ident.mirror(status, UVM_CHECK, UVM_FRONTDOOR);      // 10
      expect_ok(status, "ID unchanged");
      phase.drop_objection(this);
    endtask
    function void check_phase(uvm_phase phase);
      super.check_phase(phase);
      if (gate.total != 10 || gate.rejected != 2 || gate.dropped != 0 || failures != 0)
        `uvm_error("RAL_COUNTS", $sformatf("total=%0d rejected=%0d dropped=%0d failures=%0d",
                                         gate.total, gate.rejected, gate.dropped, failures))
      else $display("RAL_OK total=10 rejected=2 forwarded=8");
    endfunction
  endclass
endpackage

module registers_top;
  import uvm_pkg::*;
  import bus_pkg::*;
  import registers_pkg::*;
  apb_fixture f();
  initial begin
    bus_settings cfg;
    cfg = new("cfg");
    cfg.vif = f.bus;
    uvm_config_db#(bus_settings)::set(null, "uvm_test_top.agent", "cfg", cfg);
    run_test("register_test");
  end
endmodule
