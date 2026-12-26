`timescale 1ns/1ps
`default_nettype none
// W-bit phase, W+1-bit requested duty. Commit at rollover only.
module pwm #(parameter integer W=3)(
    input wire clk, rst_n,
    input wire [W:0] duty,
    output logic [W-1:0] phase,
    output logic pulse
);
    logic [W:0] active;
    always_ff @(posedge clk) begin
        if (!rst_n) begin phase<=0; active<=0; pulse<=0; end
        else if (&phase) begin
            phase<=0;
            active<=duty;
            pulse<=duty!=0;
        end else begin
            phase<=phase+1'b1;
            pulse<=({1'b0,phase}+1'b1)<active;
        end
    end
endmodule
`default_nettype wire
