`timescale 1ns/1ps
`default_nettype none
// One memory interface and one asynchronous consumer.
// Reset contract: the memory fabric retires or cancels all old work before reuse.
module read_path #(
    parameter integer DEPTH=8
) (
    input wire clk, out_clk, arst_n,
    input wire req_valid, output wire req_ready,
    input wire [31:0] req_addr, input wire [15:0] req_beats,
    output wire rejected, protocol_fault,
    output wire arvalid, input wire arready, output wire [31:0] araddr,
    output wire [1:0] arid, output wire [7:0] arlen, output wire [2:0] arsize,
    output wire [1:0] arburst,
    input wire rvalid, output wire rready, input wire [1:0] rid,
    input wire [127:0] rdata, input wire [1:0] rresp, input wire rlast,
    output wire out_valid, input wire out_ready,
    output wire [127:0] out_data, output wire out_last, out_err
);
    (* ASYNC_REG = "TRUE" *) reg [1:0] release_ff;
    always @(posedge clk or negedge arst_n)
        if (!arst_n) release_ff<=0;
        else release_ff<={release_ff[0],1'b1};
    wire rst_n=release_ff[1];
    wire cmd_valid,cmd_ready,plan_ready;
    wire [31:0] cmd_addr;
    wire [7:0] cmd_len;
    wire m_valid,m_ready,m_last,m_err;
    wire [127:0] m_data;
    assign req_ready=plan_ready && !protocol_fault;
    burst_plan planner(.req_valid(req_valid && !protocol_fault),
                       .req_ready(plan_ready),.*);
    axi_read_engine engine(.*);
    async_fifo #(.WIDTH(130),.DEPTH(DEPTH)) bridge (
        .wclk(clk),.rclk(out_clk),.arst_n(arst_n),
        .s_data({m_err,m_last,m_data}),.s_valid(m_valid),.s_ready(m_ready),
        .m_data({out_err,out_last,out_data}),.m_valid(out_valid),.m_ready(out_ready)
    );
endmodule
`default_nettype wire
