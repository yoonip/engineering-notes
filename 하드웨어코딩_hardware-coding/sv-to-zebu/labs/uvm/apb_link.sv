`timescale 1ns/1ps
interface apb_link(input logic clk, input logic reset_n);
  logic sel = 0, en = 0, wr = 0;
  logic [31:0] addr = 0, wdata = 0;
  logic ready, err;
  logic [31:0] rdata;

  // Stimulus changes on the falling edge. The monitor samples BEFORE the rise.
  clocking observed @(posedge clk);
    default input #1step;
    input reset_n, sel, en, wr, addr, wdata, ready, err, rdata;
  endclocking

  task automatic transfer(input bit write_op, input bit [31:0] a, data);
    int unsigned stalls;
    stalls = 0;
    wait (reset_n === 1'b1);
    @(negedge clk);
    sel = 1; en = 0; wr = write_op; addr = a; wdata = data;
    @(negedge clk);
    en = 1;
    @(posedge clk);
    while (ready !== 1'b1) begin
      stalls++;
      if (stalls > 16) $fatal(1, "Timeout at %08h", a);
      @(posedge clk);
    end
    @(negedge clk);
    sel = 0; en = 0;
  endtask

  setup_access: assert property (@(posedge clk) disable iff (!reset_n)
    sel && !en |=> sel && en && $stable({wr,addr}) && (!wr || $stable(wdata)))
    else $fatal(1, "SETUP did not progress correctly");
  hold_wait: assert property (@(posedge clk) disable iff (!reset_n)
    sel && en && !ready |=> sel && en && $stable({wr,addr}) && (!wr || $stable(wdata)))
    else $fatal(1, "Request changed during wait");
  finish_access: assert property (@(posedge clk) disable iff (!reset_n)
    sel && en && ready |=> !en)
    else $fatal(1, "ENABLE stayed asserted");
  known: assert property (@(posedge clk) disable iff (!reset_n)
    sel && en |-> !$isunknown({wr,addr,ready}) &&
      (!wr || !$isunknown(wdata)) &&
      (!ready || (!$isunknown(err) && (wr || !$isunknown(rdata)))))
    else $fatal(1, "X or Z on active APB signal");
  error_seen: cover property (@(posedge clk) disable iff (!reset_n)
    sel && en && ready && err);
endinterface

module apb_fixture;
  logic clk = 0, reset_n = 0;
  always #5 clk = ~clk;
  initial begin
    repeat (3) @(negedge clk);
    reset_n = 1;
  end
  initial begin
    #100000;
    $fatal(1, "Global timeout");
  end
  apb_link bus(clk, reset_n);
  apb_regs #(.WAIT_CYCLES(1)) dut (
    .pclk(clk), .presetn(reset_n),
    .psel(bus.sel), .penable(bus.en), .pwrite(bus.wr),
    .paddr(bus.addr), .pwdata(bus.wdata), .pready(bus.ready),
    .pslverr(bus.err), .prdata(bus.rdata)
  );
  initial if ($test$plusargs("TRACE")) begin
    $dumpfile("apb.vcd");
    $dumpvars(0, dut);
  end
endmodule
