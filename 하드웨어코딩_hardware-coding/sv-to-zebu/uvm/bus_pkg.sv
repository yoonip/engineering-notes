`timescale 1ns/1ps
package bus_pkg;
  import uvm_pkg::*;
  `include "uvm_macros.svh"

  // A request is updated in-place with the sampled response.
  class bus_item extends uvm_sequence_item;
    `uvm_object_utils(bus_item)
    bit wr;
    bit [31:0] addr, wdata;
    logic [31:0] rdata;
    logic err;
    function new(string name="bus_item");
      super.new(name);
    endfunction
  endclass

  class bus_settings extends uvm_object;
    `uvm_object_utils(bus_settings)
    virtual apb_link vif;
    function new(string name="bus_settings");
      super.new(name);
    endfunction
  endclass

  class apb_master extends uvm_driver #(bus_item);
    `uvm_component_utils(apb_master)
    virtual apb_link vif;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    task run_phase(uvm_phase phase);
      forever begin
        seq_item_port.get_next_item(req);
        fork
          vif.transfer(req.wr, req.addr, req.wdata);
          begin
            // transfer() returns AFTER deselection, when combinational PRDATA is lost.
            do @(vif.observed);
            while (!(vif.observed.reset_n && vif.observed.sel &&
                     vif.observed.en && vif.observed.ready));
            req.rdata = vif.observed.rdata;
            req.err   = vif.observed.err;
          end
        join
        seq_item_port.item_done();
      end
    endtask
  endclass

  class apb_observer extends uvm_monitor;
    `uvm_component_utils(apb_observer)
    virtual apb_link vif;
    uvm_analysis_port #(bus_item) observed;
    function new(string name, uvm_component parent);
      super.new(name, parent);
      observed = new("observed", this);
    endfunction
    task run_phase(uvm_phase phase);
      bus_item tr;
      forever begin
        @(vif.observed);
        if (vif.observed.reset_n && vif.observed.sel &&
            vif.observed.en && vif.observed.ready) begin
          tr = bus_item::type_id::create("sample");
          tr.wr    = vif.observed.wr;
          tr.addr  = vif.observed.addr;
          tr.wdata = vif.observed.wdata;
          tr.rdata = vif.observed.rdata;
          tr.err   = vif.observed.err;
          observed.write(tr);
        end
      end
    endtask
  endclass

  typedef uvm_sequencer #(bus_item) apb_sqr;

  class apb_port extends uvm_agent;
    `uvm_component_utils(apb_port)
    apb_master driver;
    apb_sqr sqr;
    apb_observer monitor;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
    function void build_phase(uvm_phase phase);
      bus_settings cfg;
      super.build_phase(phase);
      if (!uvm_config_db#(bus_settings)::get(this, "", "cfg", cfg))
        `uvm_fatal("CFG", "Agent requires a bus_settings object")
      if (cfg == null || cfg.vif == null)
        `uvm_fatal("VIF", "No interface bound")
      if (get_is_active() != UVM_ACTIVE)
        `uvm_fatal("ACTIVE", "This environment needs a master")
      sqr = apb_sqr::type_id::create("sqr", this);
      driver = apb_master::type_id::create("driver", this);
      monitor = apb_observer::type_id::create("monitor", this);
      driver.vif = cfg.vif;
      monitor.vif = cfg.vif;
    endfunction
    function void connect_phase(uvm_phase phase);
      super.connect_phase(phase);
      driver.seq_item_port.connect(sqr.seq_item_export);
    endfunction
  endclass

  // A native bus access can bypass RAL. Use it to test explicit prediction.
  class native_op extends uvm_sequence #(bus_item);
    `uvm_object_utils(native_op)
    bit wr;
    bit [31:0] addr, data;
    bit expect_failure;
    function new(string name="native_op");
      super.new(name);
    endfunction
    task body();
      bus_item tr = bus_item::type_id::create("native");
      start_item(tr);
      tr.wr = wr;
      tr.addr = addr;
      tr.wdata = data;
      finish_item(tr);
      if (tr.err !== expect_failure)
        `uvm_error("BUS_STATUS", $sformatf("addr=%h expected error=%b got=%b",
                                          addr, expect_failure, tr.err))
    endtask
  endclass
endpackage
