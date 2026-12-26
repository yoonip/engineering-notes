`timescale 1ns/1ps
`default_nettype none
module tb_tick #(parameter integer PERIOD = 4);
  localparam integer WIDTH = PERIOD > 1 ? $clog2(PERIOD) : 1;
  logic clk = 0, rst_n = 0, en = 0;
  wire pulse;
  wire [WIDTH-1:0] count;
  tick #(.PERIOD(PERIOD)) dut(.*);
  always #5 clk = ~clk;
  integer accepted = 0, checks = 0, pulses = 0;
  logic expected;
  task automatic step(input logic reset_n, input logic enable);
    begin
      @(negedge clk);
      rst_n = reset_n;
      en = enable;
      @(posedge clk);
      if (!reset_n) accepted = 0;
      else if (enable) accepted = accepted + 1;
      expected = reset_n && enable && (accepted % PERIOD == 0);
      #1; // observe after NBA writes
      checks = checks + 1;
      if ($test$plusargs("BAD_EXPECT") && checks == 4) expected = !expected;
      if ((pulse !== expected) || (count !== WIDTH'(accepted % PERIOD)))
        $fatal(1, "tick check=%0d enable=%b count=%0d pulse=%b expected=%b",
               checks, en, count, pulse, expected);
      if (pulse) pulses = pulses + 1;
      $display("check=%0d rst_n=%b en=%b count=%0d pulse=%b",
               checks, rst_n, en, count, pulse);
    end
  endtask
  initial begin
    if (PERIOD < 1) $fatal(1, "PERIOD must be positive");
    if ($test$plusargs("VCD")) begin
      $dumpfile("build/tick.vcd");
      $dumpvars(0,tb_tick);
    end
    step(0,0);
    repeat (3) step(1,1);
    step(1,0);
    repeat (5) step(1,1);
    step(0,1);
    repeat (4) step(1,1);
    $display("PASS TICK period=%0d checks=%0d pulses=%0d", PERIOD, checks, pulses);
    $finish;
  end
  initial #1000 $fatal(1, "timeout");
endmodule
`default_nettype wire
