`timescale 1ns/1ps
package patterns_pkg;
  import uvm_pkg::*;
  import bus_pkg::*;
  `include "uvm_macros.svh"

  localparam int unsigned PAIRS = 8;
  localparam int unsigned GOAL = 5 + 2 * PAIRS;

  class payload extends uvm_object;
    `uvm_object_utils(payload)
    rand bit [31:0] data;
    function new(string name="payload");
      super.new(name);
    endfunction
  endclass

  class boundary_payload extends payload;
    `uvm_object_utils(boundary_payload)
    constraint limits {
      data inside {0, 32'hffff_ffff, 32'h8000_0000, 32'h7fff_ffff};
    }
    function new(string name="boundary_payload");
      super.new(name);
    endfunction
  endclass

  class port_sequence extends uvm_sequence #(bus_item);
    `uvm_object_utils(port_sequence)
    bit [31:0] tag;
    function new(string name="port_sequence");
      super.new(name);
    endfunction

    task send(bit wr, bit [31:0] a, bit [31:0] d = 0, bit denied = 0);
      native_op op = native_op::type_id::create("op");
      op.wr = wr;
      op.addr = a;
      op.data = d;
      op.expect_failure = denied;
      op.start(get_sequencer(), this);
    endtask

    task body();
      payload p;
      boundary_payload derived;
      send(1, 4, tag);
      send(0, 4);
      send(1, 8, '1, 1);
      send(0, 8);
      send(0, 2, 0, 1);
      for (int unsigned j = 0; j < PAIRS; j++) begin
        bit [31:0] offset = j[0] ? 4 : 0;
        p = payload::type_id::create("payload");
        if (!$test$plusargs("WIDE") && !$cast(derived, p))
          `uvm_fatal("OVERRIDE", "Boundary override did not take effect")
        if (!p.randomize())
          `uvm_fatal("SOLVE", "Cannot choose a word")
        `uvm_info("INPUT", $sformatf("tag=%h type=%s data=%h",
                  tag, p.get_type_name(), p.data), UVM_MEDIUM)
        send(1, offset, p.data);
        send(0, offset);
      end
    endtask
  endclass

  class parallel_sequence extends uvm_sequence #(uvm_sequence_item);
    `uvm_object_utils(parallel_sequence)
    apb_sqr left, right;
    function new(string name="parallel_sequence");
      super.new(name);
    endfunction
    task body();
      port_sequence a = port_sequence::type_id::create("a");
      port_sequence b = port_sequence::type_id::create("b");
      a.tag = 32'haaaa_0101;
      b.tag = 32'hbbbb_0202;
      fork
        a.start(left, this);
        b.start(right, this);
      join
    endtask
  endclass

  class queued_checker extends uvm_scoreboard;
    `uvm_component_utils(queued_checker)
    uvm_tlm_analysis_fifo #(bus_item) inbox;
    bit [31:0] tag;
    bit inject;
    bit [31:0] shadow[2];
    bit [3:0] seen;
    int unsigned count, bad;
    covergroup coverage with function sample(bit wr, bit err);
      option.per_instance = 1;
      kind: coverpoint wr;
      rejected: coverpoint err;
      matrix: cross kind, rejected;
    endgroup
    function new(string name, uvm_component parent);
      super.new(name, parent);
      inbox = new("inbox", this);
      coverage = new();
    endfunction
    task run_phase(uvm_phase phase);
      bus_item t;
      bit denied, broken;
      logic [31:0] expected, observed;
      forever begin
        inbox.get(t);
        denied = !(t.addr inside {0,4,8}) || (t.addr == 8 && t.wr);
        expected = 0;
        observed = t.rdata;
        if (!denied) begin
          if (t.addr == 8) expected = 32'h5349_5001;
          else if (t.wr) shadow[t.addr[2]] = t.wdata;
          else expected = shadow[t.addr[2]];
        end
        // Mutate a private value, never the object other subscribers can see.
        if (inject && count == 1 && !t.wr) observed ^= 32'd1;
        broken = (count == 0 && !(t.wr && t.addr == 4 && t.wdata == tag)) ||
                 (t.err !== denied) || (!t.wr && observed !== expected);
        if (broken) begin
          bad++;
          `uvm_error("WORD_MISMATCH", $sformatf(
              "index=%0d tag=%h addr=%h read=%h expected=%h err=%b expected_err=%b",
              count, tag, t.addr, observed, expected, t.err, denied))
        end
        if (!$isunknown(t.err)) begin
          seen[{t.wr,t.err}] = 1;
          coverage.sample(t.wr, t.err);
        end
        count++;
      end
    endtask
    function bit complete();
      return count == GOAL && bad == 0 && seen == '1 && inbox.is_empty();
    endfunction
    function void check_phase(uvm_phase phase);
      super.check_phase(phase);
      if (!complete()) `uvm_error("COUNTS", "Queue, coverage or data check failed")
    endfunction
  endclass

  class parallel_test extends uvm_test;
    `uvm_component_utils(parallel_test)
    apb_port left, right;
    queued_checker first, second;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      super.build_phase(phase);
      if (!$test$plusargs("WIDE"))
        payload::type_id::set_type_override(boundary_payload::get_type());
      left = apb_port::type_id::create("left", this);
      right = apb_port::type_id::create("right", this);
      first = queued_checker::type_id::create("first", this);
      second = queued_checker::type_id::create("second", this);
      first.tag = 32'haaaa_0101;
      second.tag = 32'hbbbb_0202;
      first.inject = $test$plusargs("INJECT");
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      left.monitor.observed.connect(first.inbox.analysis_export);
      right.monitor.observed.connect(second.inbox.analysis_export);
    endfunction
    task run_phase(uvm_phase phase);
      parallel_sequence both = parallel_sequence::type_id::create("both");
      phase.raise_objection(this);
      both.left = left.sqr;
      both.right = right.sqr;
      both.start(null);
      wait(first.count >= GOAL && second.count >= GOAL);
      phase.drop_objection(this);
    endtask
    function void report_phase(uvm_phase phase);
      super.report_phase(phase);
      if (first.complete() && second.complete())
        $display("PATTERNS_OK left=%0d right=%0d seen=%04b/%04b",
                 first.count, second.count, first.seen, second.seen);
    endfunction
  endclass
endpackage

module patterns_top;
  import uvm_pkg::*;
  import bus_pkg::*;
  import patterns_pkg::*;
  apb_fixture a();
  apb_fixture b();
  initial begin
    bus_settings x, y;
    x = new("x");
    y = new("y");
    x.vif = a.bus;
    y.vif = b.bus;
    uvm_config_db#(bus_settings)::set(null, "uvm_test_top.left", "cfg", x);
    uvm_config_db#(bus_settings)::set(null, "uvm_test_top.right", "cfg", y);
    run_test("parallel_test");
  end
endmodule
