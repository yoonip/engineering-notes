`timescale 1ns/1ps
`default_nettype none
// Single clock. No bypass on empty. Simultaneous replacement when full.
module fifo #(
    parameter integer DEPTH=3, WIDTH=8
)(
    input wire clk, rst_n, put, take,
    input wire [WIDTH-1:0] din,
    output wire [WIDTH-1:0] dout,
    output wire full, empty,
    output logic [$clog2(DEPTH+1)-1:0] used
);
    localparam integer AW = DEPTH > 1 ? $clog2(DEPTH) : 1;
    logic [AW-1:0] rp, wp;
    logic [WIDTH-1:0] words[0:DEPTH-1];
    assign empty = used == 0;
    assign full  = used == DEPTH;
    assign dout  = empty ? '0 : words[rp];
    wire pop = take && !empty;
    wire push = put && (!full || pop);

    function automatic logic [AW-1:0] next_ptr(input logic [AW-1:0] p);
        next_ptr = (p == DEPTH-1) ? '0 : p + 1'b1;
    endfunction

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            used <= '0;
            rp <= '0;
            wp <= '0;
        end else begin
            if (push) begin
                words[wp] <= din;
                wp <= next_ptr(wp);
            end
            if (pop) rp <= next_ptr(rp);
            case ({push,pop})
                2'b10: used <= used + 1'b1;
                2'b01: used <= used - 1'b1;
                default: used <= used;
            endcase
        end
    end
endmodule
`default_nettype wire
