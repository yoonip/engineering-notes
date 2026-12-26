`timescale 1ns/1ps
`default_nettype none
module sat8(input wire signed [7:0] a,b, output logic signed [7:0] y);
  wire signed [8:0] sum = $signed({a[7],a}) + $signed({b[7],b});
  always_comb begin
    if      (sum >  9'sd127) y = 8'sd127;
    else if (sum < -9'sd128) y = 8'sh80;
    else                     y = 8'(sum);
  end
endmodule

module tb_saturate;
  logic signed [7:0] a,b;
  wire signed [7:0] y;
  sat8 dut(.*);
  int x,z,expected;
  initial begin
    for (x=-128; x<=127; x++) for (z=-128; z<=127; z++) begin
      a=8'(x); b=8'(z); #1;
      expected=x+z;
      if (expected>127) expected=127;
      if (expected< -128) expected=-128;
      if (y !== 8'(expected))
        $fatal(1,"a=%0d b=%0d got=%0d expected=%0d",x,z,y,expected);
    end
    $display("PASS saturate pairs=65536");
    $finish;
  end
endmodule
`default_nettype wire
