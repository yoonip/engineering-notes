`timescale 1ns/1ps
`default_nettype none
module detect101(input wire clk,rst,bit_in,output logic hit);
  typedef enum logic [1:0] {IDLE, HAVE1, HAVE10} state_t;
  state_t state,next_state;
  always_comb begin
    next_state=IDLE;
    case (state)
      IDLE:   if (bit_in) next_state=HAVE1;
      HAVE1:  if (bit_in) next_state=HAVE1; else next_state=HAVE10;
      HAVE10: if (bit_in) next_state=HAVE1;
      default: next_state=IDLE;
    endcase
  end
  always_ff @(posedge clk) begin
    if (rst) begin state<=IDLE; hit<=0; end
    else begin
      state<=next_state;
      hit<=(state==HAVE10 && bit_in);
    end
  end
endmodule

module tb_matcher;
  logic clk=0,rst,bit_in;
  wire hit;
  detect101 dut(.*);
  localparam logic [11:0] STREAM=12'b10101_1101_101;
  integer j,hits;
  logic [2:0] window;
  always #5 clk=~clk;
  initial #500 $fatal(1,"timeout");
  initial begin
    rst=1; bit_in=0; window='0; hits=0;
    @(negedge clk); rst=0;
    for (j=11; j>=0; j--) begin
      bit_in=STREAM[j]; window={window[1:0],bit_in};
      @(negedge clk);
      if (hit!==(window==3'b101)) $fatal(1,"input number %0d",12-j);
      if (hit) hits++;
    end
    if (hits!=4) $fatal(1,"expected 4 hits, got %0d",hits);
    $display("PASS matcher bits=12 hits=4");
    $finish;
  end
endmodule
`default_nettype wire
