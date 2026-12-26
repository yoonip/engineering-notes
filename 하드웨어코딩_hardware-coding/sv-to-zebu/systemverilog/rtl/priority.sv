`timescale 1ns/1ps
`default_nettype none
module priority_low(input wire [7:0] req,output logic [7:0] grant);
  integer i;
  logic taken;
  always_comb begin
    taken=0;
    grant='0;
    for (i=0; i<8; i++) begin
      if (req[i] && !taken) begin
        grant[i]=1'b1;
        taken=1'b1;
      end
    end
  end
endmodule

module tb_priority;
  logic [7:0] req;
  wire [7:0] grant;
  priority_low dut(.*);
  integer j;
  logic [7:0] expected;
  initial begin
    for (j=0; j<256; j++) begin
      req=j[7:0]; #1;
      expected=req & (~req+8'd1);
      if (grant!==expected)
        $fatal(1,"req=%h grant=%h want=%h",req,grant,expected);
    end
    $display("PASS priority vectors=256");
    $finish;
  end
endmodule
`default_nettype wire
