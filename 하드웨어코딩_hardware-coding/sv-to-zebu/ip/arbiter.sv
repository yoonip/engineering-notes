`timescale 1ns/1ps
`default_nettype none
// requesters keep their request asserted until their grant is accepted.
module arbiter(
    input wire clk, rst_n, ready,
    input wire [3:0] req,
    output logic [3:0] grant
);
    logic [1:0] base;
    logic [3:0] held;
    integer offset;
    always_comb begin
        grant=held;
        // Only the first eligible requester wins.
        for (offset=0; offset<4; offset=offset+1)
            if (!grant && req[(base+offset)%4]) grant[(base+offset)%4]=1'b1;
    end
    always_ff @(posedge clk) begin
        if (!rst_n) begin base<=0; held<=0; end
        else if (!ready) held<=grant;
        else begin
            held<=0;
            case (grant)
                4'b0001: base<=1;
                4'b0010: base<=2;
                4'b0100: base<=3;
                4'b1000: base<=0;
                default: base<=base;
            endcase
        end
    end
endmodule
`default_nettype wire
