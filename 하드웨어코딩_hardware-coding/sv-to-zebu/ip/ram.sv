`timescale 1ns/1ps
`default_nettype none
// 16x32 synchronous single-port, byte enables, read-first on a write.
module ram(
    input wire clk, en,
    input wire [3:0] addr, be,
    input wire [31:0] din,
    output logic [31:0] dout
);
    logic [31:0] words[0:15];
    integer i;
    always_ff @(posedge clk) begin
        if (en) begin
            dout <= words[addr];
            for(i=0;i<4;i=i+1)
                if (be[i]) words[addr][8*i +: 8] <= din[8*i +: 8];
        end
    end
endmodule
`default_nettype wire
