`timescale 1ns/1ps

// Single-clock, ordered channel. Each payload contains one beat and its sideband bits.
module rv_skid_buffer #(
    parameter int WIDTH = 10,
    parameter bit SECOND_SLOT = 1'b1
) (
    input  logic             clk,
    input  logic             reset,
    input  logic             s_valid,
    output logic             s_ready,
    input  logic [WIDTH-1:0] s_payload,
    output logic             m_valid,
    input  logic             m_ready,
    output logic [WIDTH-1:0] m_payload
);
    localparam logic [1:0] CAPACITY = SECOND_SLOT ? 2'd2 : 2'd1;
    logic [1:0] used;
    logic [WIDTH-1:0] head, spill;
    logic push, pop;

    assign s_ready = (used < CAPACITY);
    assign m_valid = (used != 0);
    assign m_payload = head;
    assign push = s_valid && s_ready;
    assign pop = m_valid && m_ready;

    always_ff @(posedge clk) begin
        if (reset) begin
            used  <= 0;
            head  <= '0;
            spill <= '0;
        end else begin
            case ({push, pop})
                2'b10: begin
                    if (used == 0)
                        head <= s_payload;
                    else
                        spill <= s_payload;
                    used <= used + 2'd1;
                end
                2'b01: begin
                    if (used == 2)
                        head <= spill;
                    used <= used - 2'd1;
                end
                2'b11: begin
                    // Push and pop can coincide only with one beat buffered.
                    head <= s_payload;
                end
                default: ; // Hold the buffered beats and the occupancy.
            endcase
        end
    end
endmodule
