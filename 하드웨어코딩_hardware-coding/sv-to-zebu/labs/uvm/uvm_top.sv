`timescale 1ns/1ps
package reg_test_pkg;
  import uvm_pkg::*;
  import model_pkg::*;
  `include "uvm_macros.svh"

  class reg_item extends uvm_sequence_item;
    `uvm_object_utils(reg_item)
    logic wr, err;
    logic [31:0] addr, data, actual;
    function new(string name = "reg_item");
      super.new(name);
    endfunction
  endclass

  class reg_sequence extends uvm_sequence #(reg_item);
    `uvm_object_utils(reg_sequence)
    function new(string name = "reg_sequence");
      super.new(name);
    endfunction
    task body();
      for (int unsigned i = 0; i < N_TRANSFERS; i++) begin
        reg_item it;
        operation op;
        it = reg_item::type_id::create("it");
        op = new();
        start_item(it);
        op.prepare(i);
        it.wr = op.wr; it.addr = op.addr; it.data = op.data;
        finish_item(it);
      end
    endtask
  endclass

  class reg_driver extends uvm_driver #(reg_item);
    `uvm_component_utils(reg_driver)
    virtual apb_link vif;
    function new(string name, uvm_component parent);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if (!uvm_config_db#(virtual apb_link)::get(this, "", "bus", vif))
        `uvm_fatal("NOVIF", "No APB interface for driver")
    endfunction
    task run_phase(uvm_phase phase);
      forever begin
        seq_item_port.get_next_item(req);
        vif.transfer(req.wr, req.addr, req.data);
        seq_item_port.item_done();
      end
    endtask
  endclass

  class reg_monitor extends uvm_monitor;
    `uvm_component_utils(reg_monitor)
    virtual apb_link vif;
    uvm_analysis_port #(reg_item) completed;
    function new(string name, uvm_component parent);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      completed = new("completed", this);
      if (!uvm_config_db#(virtual apb_link)::get(this, "", "bus", vif))
        `uvm_fatal("NOVIF", "No APB interface for monitor")
    endfunction
    task run_phase(uvm_phase phase);
      reg_item it;
      forever begin
        @(vif.observed);
        if (vif.observed.reset_n && vif.observed.sel &&
            vif.observed.en && vif.observed.ready) begin
          it = reg_item::type_id::create("sample");
          it.addr = vif.observed.addr;
          it.wr = vif.observed.wr;
          it.data = vif.observed.wdata;
          it.actual = vif.observed.rdata;
          it.err = vif.observed.err;
          completed.write(it);
        end
      end
    endtask
  endclass

  class reg_scoreboard extends uvm_scoreboard;
    `uvm_component_utils(reg_scoreboard)
    uvm_analysis_imp #(reg_item, reg_scoreboard) sink;
    register_model model;
    function new(string name, uvm_component parent);
      super.new(name,parent);
      sink = new("sink", this);
      model = new();
    endfunction
    function void write(reg_item it);
      model.check(it.wr, it.addr, it.data, it.err, it.actual);
    endfunction
    function void check_phase(uvm_phase phase);
      super.check_phase(phase);
      if (!model.passed()) begin
        `uvm_error("MODEL", "Count, coverage or response check failed")
      end else begin
        `uvm_info("MODEL", "UVM_LAB_PASS", UVM_NONE)
      end
    endfunction
  endclass

  typedef uvm_sequencer #(reg_item) reg_sequencer;
  class reg_agent extends uvm_agent;
    `uvm_component_utils(reg_agent)
    reg_sequencer sqr;
    reg_driver drv;
    reg_monitor mon;
    function new(string name, uvm_component parent);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      mon = reg_monitor::type_id::create("mon", this);
      if (get_is_active() == UVM_ACTIVE) begin
        sqr = reg_sequencer::type_id::create("sqr", this);
        drv = reg_driver::type_id::create("drv", this);
      end
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      if (get_is_active() == UVM_ACTIVE)
        drv.seq_item_port.connect(sqr.seq_item_export);
    endfunction
  endclass

  class reg_env extends uvm_env;
    `uvm_component_utils(reg_env)
    reg_agent agent;
    reg_scoreboard sb;
    function new(string name, uvm_component parent);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      agent = reg_agent::type_id::create("agent", this);
      sb = reg_scoreboard::type_id::create("sb", this);
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      agent.mon.completed.connect(sb.sink);
    endfunction
  endclass

  class reg_test extends uvm_test;
    `uvm_component_utils(reg_test)
    reg_env env;
    function new(string name, uvm_component parent);
      super.new(name,parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      env = reg_env::type_id::create("env", this);
    endfunction
    function void end_of_elaboration_phase(uvm_phase phase);
      super.end_of_elaboration_phase(phase);
      uvm_root::get().print_topology();
    endfunction
    task run_phase(uvm_phase phase);
      reg_sequence seq;
      phase.raise_objection(this);
      seq = reg_sequence::type_id::create("seq");
      if (env.agent.sqr == null)
        `uvm_fatal("PASSIVE", "reg_test requires an active agent")
      seq.start(env.agent.sqr);
      repeat (2) @(env.agent.mon.vif.observed);
      phase.drop_objection(this);
    endtask
  endclass
endpackage

module uvm_top;
  import uvm_pkg::*;
  import reg_test_pkg::*;
  apb_fixture f();
  initial begin
    uvm_config_db#(virtual apb_link)::set(null, "uvm_test_top.env.agent.*", "bus", f.bus);
    run_test("reg_test");
  end
endmodule
