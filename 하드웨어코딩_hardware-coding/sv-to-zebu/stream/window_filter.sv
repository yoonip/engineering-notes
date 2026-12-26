`timescale 1ns/1ps
`default_nettype none
// One unsigned byte per beat. Two registered output slots; no bypass.
// The previous two samples are zero at the start of each packet.
module window_filter (
    input wire clk, rst_n,
    input wire [7:0] s_tdata,
    input wire s_tvalid, s_tlast, output wire s_tready,
    output wire [7:0] m_tdata,
    output wire m_tvalid, m_tlast, input wire m_tready
);
    logic [7:0] prev1, prev2;
    logic [8:0] head, tail;
    logic [1:0] used;
    wire [9:0] total = {2'b0,s_tdata} + {1'b0,prev1,1'b0} + {2'b0,prev2};
    wire [8:0] item = {s_tlast, total[9:2]};
    assign s_tready = (used != 2);
    assign m_tvalid = (used != 0);
    assign {m_tlast, m_tdata} = head;
    wire take = s_tvalid && s_tready;
    wire send = m_tvalid && m_tready;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            prev1 <= 0; prev2 <= 0;
            head <= 0; tail <= 0; used <= 0;
        end else begin
            if (take) begin
                prev1 <= s_tlast ? 0 : s_tdata;
                prev2 <= s_tlast ? 0 : prev1;
            end
            case ({take,send})
                2'b10: begin
                    if (used == 0) head <= item;
                    else tail <= item;
                    used <= used + 1'b1;
                end
                2'b01: begin
                    if (used == 2) head <= tail;
                    used <= used - 1'b1;
                end
                // Both can occur only when one entry was occupied.
                2'b11: head <= item;
                default: ;
            endcase
        end
    end
endmodule
`default_nettype wire
