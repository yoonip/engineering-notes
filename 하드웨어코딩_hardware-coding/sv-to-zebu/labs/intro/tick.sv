`timescale 1ns/1ps
`default_nettype none
// Synchronous active-low reset. One pulse per PERIOD enabled rising edges.
module tick #(parameter integer PERIOD = 4) (
  input  wire clk, rst_n, en,
  output logic pulse,
  output logic [((PERIOD > 1) ? $clog2(PERIOD) : 1)-1:0] count
);
  localparam integer WIDTH = (PERIOD > 1) ? $clog2(PERIOD) : 1;
  localparam logic [WIDTH-1:0] LAST = WIDTH'(PERIOD - 1);
  always_ff @(posedge clk) begin
    if (!rst_n) begin
      count <= '0;
      pulse <= 1'b0;
    end else begin
      pulse <= en && (count == LAST);
      if (en)
        count <= (count == LAST) ? '0 : count + 1'b1;
    end
  end
endmodule
`default_nettype wire
