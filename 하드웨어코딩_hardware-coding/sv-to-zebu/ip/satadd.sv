`timescale 1ns/1ps
`default_nettype none
module satadd(
    input wire signed [7:0] a,b,
    output wire signed [7:0] result,
    output wire clipped
);
    wire signed [8:0] sum = $signed({a[7],a}) + $signed({b[7],b});
    assign clipped = sum[8] ^ sum[7];
    assign result = clipped ? (sum[8] ? 8'h80 : 8'h7f) : sum[7:0];
endmodule
`default_nettype wire
