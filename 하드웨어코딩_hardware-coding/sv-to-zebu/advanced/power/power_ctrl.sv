`timescale 1ns/1ps
`default_nettype none
// All feedback is already synchronized to the always-on clock.
// Outputs are requests to qualified power, reset, clock and isolation cells.
module power_ctrl #(
    parameter integer LIMIT=16
) (
    input wire clk, rst_n, sleep_req,
    input wire power_good, clock_ok, init_ok, iso_ack, drained,
    output logic stop_req, isolate, domain_rst_n, clock_en, switch_en,
    output wire running, sleeping,
    output logic [1:0] fault,
    output logic [3:0] state
);
    localparam logic [3:0] BOOT=0, OFF=1, RAMP=2, START=3, RELEASE=4,
        JOIN=5, ARM=6, RUN=7, DRAIN=8, CLAMP=9, RESET=10, HALT=11, DROP=12;
    localparam integer CW=(LIMIT>1) ? $clog2(LIMIT) : 1;
    localparam logic [CW-1:0] LAST=CW'(LIMIT-1);
    logic [CW-1:0] age;
    logic done;
    assign running = (state==RUN) && (fault==0);
    assign sleeping = (state==OFF) && (fault==0);
    generate
        if (LIMIT<1) begin : bad_limit
            initial $fatal(1,"LIMIT must be positive");
        end
    endgenerate

    always_comb begin
        case (state)
            BOOT: done = iso_ack && !power_good && !clock_ok && !init_ok && !drained;
            OFF: done = 1'b1;
            RAMP: done = power_good;
            START: done = clock_ok;
            RELEASE: done = init_ok && drained;
            JOIN: done = !iso_ack;
            ARM: done = !drained;
            RUN: done = 1'b1;
            DRAIN: done = drained;
            CLAMP: done = iso_ack;
            RESET: done = !init_ok && !drained;
            HALT: done = !clock_ok;
            DROP: done = !power_good;
            default: done = 1'b0;
        endcase
    end

    // Fail-stop on timeout. Never advance a destructive transition by timer.
    // State is retained for diagnosis. A system reset is destructive.
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state<=BOOT;
            age<='0;
            fault<=0;
            stop_req<=1;
            isolate<=1;
            domain_rst_n<=0;
            clock_en<=0;
            switch_en<=0;
        end else if (fault==0) begin
            if ((state>=START && state<=HALT && !power_good) ||
                (state>=RELEASE && state<=RESET && !clock_ok)) begin
                // Detection is synchronous. A real rail needs independent protection.
                fault<=2;
                stop_req<=1;
                isolate<=1;
                domain_rst_n<=0;
                clock_en<=0;
            end else if (!done) begin
                if (age==LAST) begin
                    fault<=1;
                    stop_req<=1;
                end else age<=age+1'b1;
            end else begin
                age<='0;
                case (state)
                    BOOT: state<=OFF;
                    OFF: if (!sleep_req) begin switch_en<=1; state<=RAMP; end
                    RAMP: begin clock_en<=1; state<=START; end
                    START: begin domain_rst_n<=1; state<=RELEASE; end
                    RELEASE: begin isolate<=0; state<=JOIN; end
                    JOIN: begin stop_req<=0; state<=ARM; end
                    ARM: state<=RUN;
                    RUN: if (sleep_req) begin stop_req<=1; state<=DRAIN; end
                    DRAIN: begin isolate<=1; state<=CLAMP; end
                    CLAMP: begin domain_rst_n<=0; state<=RESET; end
                    RESET: begin clock_en<=0; state<=HALT; end
                    HALT: begin switch_en<=0; state<=DROP; end
                    DROP: state<=OFF;
                    default: begin fault<=3; stop_req<=1; end
                endcase
            end
        end
    end
endmodule
`default_nettype wire
