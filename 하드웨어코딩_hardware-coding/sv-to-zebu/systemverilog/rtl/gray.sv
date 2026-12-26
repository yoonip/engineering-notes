`timescale 1ns/1ps
`default_nettype none
module gray_codec #(parameter integer W=4)
  (input wire [W-1:0] binary, output wire [W-1:0] code,decoded);
  assign code=binary ^ (binary>>1);
  for (genvar i=0;i<W;i++) begin : g_bit
    assign decoded[i]=^code[W-1:i];
  end
endmodule

module tb_gray;
  logic [3:0] binary,prev_code,delta;
  wire [3:0] code,decoded;
  gray_codec dut(.*);
  integer n;
  initial begin
    for (n=0; n<=16; n++) begin
      binary=n[3:0]; #1;
      if (decoded!==binary) $fatal(1,"decode at %0d",n);
      if (n>0) begin
        delta=code^prev_code;
        if ($countones(delta)!=1)
          $fatal(1,"not one bit at %0d",n);
      end
      prev_code=code;
    end
    $display("PASS gray states=16 transitions=16");
    $finish;
  end
endmodule
`default_nettype wire
