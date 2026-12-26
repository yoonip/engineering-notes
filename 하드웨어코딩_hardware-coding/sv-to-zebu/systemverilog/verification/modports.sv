`timescale 1ns/1ps
`default_nettype none
interface word_link(input wire clk);
  logic valid,ready;
  logic [7:0] data;
  modport sink(input clk,valid,data,output ready);
  modport observe(input clk,valid,ready,data);
endinterface

module word_sink(word_link.sink bus, input wire accept);
  assign bus.ready=accept;
endmodule

module event_count(word_link.observe bus,output int unsigned total=0);
  always @(posedge bus.clk)
    if (bus.valid && bus.ready) total<=total+1;
endmodule

module tb_modports;
  bit clk=0,accept=0;
  wire [31:0] total;
  word_link link(clk);
  word_sink sink(link,accept);
  event_count counter(link,total);
  always #5 clk=~clk;
  initial #200 $fatal(1,"timeout");
  initial begin
    link.valid=0; link.data=0;
    @(negedge clk);
    link.valid=1; link.data=8'hb4;
    repeat (2) @(negedge clk);
    if (total!==0 || link.data!==8'hb4) $fatal(1,"stall");
    accept=1;
    @(negedge clk);
    link.valid=0;
    @(negedge clk);
    if (total!==1) $fatal(1,"transfer count");
    $display("PASS modports stalls=2 transfers=1");
    $finish;
  end
endmodule
`default_nettype wire
