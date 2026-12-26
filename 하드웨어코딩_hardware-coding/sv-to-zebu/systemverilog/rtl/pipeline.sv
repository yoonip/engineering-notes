`timescale 1ns/1ps
`default_nettype none
module mul_bias(input wire clk,rst,vin, input wire [7:0] a,b,bias,
                output logic vout,output logic [15:0] result);
  logic v1;
  logic [15:0] product;
  logic [7:0] bias_q;
  always_ff @(posedge clk) begin
    if (rst) begin v1<=0; vout<=0; end
    else begin
      v1<=vin;
      vout<=v1;
      if (vin) begin product<=a*b; bias_q<=bias; end
      if (v1) result<=product+{8'b0,bias_q};
    end
  end
endmodule

module tb_pipeline;
  logic clk=0,rst,vin;
  logic [7:0] a,b,bias;
  wire vout;
  wire [15:0] result;
  mul_bias dut(.*);
  always #5 clk=~clk;
  initial #500 $fatal(1,"timeout");
  task automatic step(input logic reset,valid,input logic [7:0] x,y,z,
                      input logic expected_v,input logic [15:0] expected);
    begin
      rst=reset; vin=valid; a=x; b=y; bias=z;
      @(negedge clk);
      if (vout!==expected_v || (expected_v && result!==expected))
        $fatal(1,"v=%b value=%0d want=%b/%0d",vout,result,expected_v,expected);
    end
  endtask
  initial begin
    step(1,0,  0,  0,  0, 0,0);
    step(0,1,  3,  4,  5, 0,0);
    step(0,1,  7,  6,  1, 1,17);
    step(0,0,  0,  0,  0, 1,43);
    step(0,1,255,255,255, 0,0);
    step(0,1,  2,  3,  4, 1,65280);
    step(1,0,  0,  0,  0, 0,0);
    step(0,0,  0,  0,  0, 0,0);
    $display("PASS pipeline cycles=8 delivered=3 flushed=1");
    $finish;
  end
endmodule
`default_nettype wire
