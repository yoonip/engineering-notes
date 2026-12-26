`timescale 1ns/1ps
`default_nettype none
module popcount #(parameter integer N=8, parameter integer W=$clog2(N+1))
  (input wire [N-1:0] mask, output wire [W-1:0] count);
  wire [W-1:0] partial [0:N];
  assign partial[0]='0;
  for (genvar i=0; i<N; i++) begin : g_add
    assign partial[i+1]=partial[i] + {{(W-1){1'b0}},mask[i]};
  end
  assign count=partial[N];
endmodule

module tb_population;
  logic [7:0] x;
  wire c1;
  wire [2:0] c5;
  wire [3:0] c8;
  popcount #(.N(1)) p1(x[0],c1);
  popcount #(.N(5)) p5(x[4:0],c5);
  popcount #(.N(8)) p8(x,c8);
  integer n;
  initial begin
    for (n=0; n<256; n++) begin
      x=n[7:0]; #1;
      if (c1!==x[0] || c5!==$unsigned($countones(x[4:0])) || c8!==$unsigned($countones(x)))
        $fatal(1,"mask=%h counts=%0d,%0d,%0d",x,c1,c5,c8);
    end
    $display("PASS population widths=1,5,8 vectors=256");
    $finish;
  end
endmodule
`default_nettype wire
