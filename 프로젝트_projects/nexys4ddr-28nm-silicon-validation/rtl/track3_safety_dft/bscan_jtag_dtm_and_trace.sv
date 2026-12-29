`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 3A-1: Custom IEEE 1149.1 JTAG Silicon Debug Transport Module (BSCANE2 USER1/USER2)
 *             & 256-Entry x 64-Bit On-Chip Silicon Trace Logic Analyzer Buffer
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C
 *
 * JTAG TAP Protocol (Accessible via OpenOCD `irscan`/`drscan` or Vivado JTAG):
 *   - USER1 (7-Series 6-bit IR = 6'b000010 = 0x02): 64-bit Command DR
 *       Shift-In  [63]    = 1'b1 to trigger MMIO transaction on UPDATE, 1'b0 = NOP
 *       Shift-In  [62]    = write_en (1 = 32-bit MMIO Write, 0 = 32-bit MMIO Read)
 *       Shift-In  [47:32] = MMIO Address [15:0]
 *       Shift-In  [31:0]  = Write Data [31:0]
 *   - USER2 (7-Series 6-bit IR = 6'b000011 = 0x03): 64-bit Response/Status DR
 *       Shift-Out [63:48] = 16'hA55A (Custom Silicon DTM Signature)
 *       Shift-Out [47:32] = {jtag_tx_count[14:0], busy_flag}
 *       Shift-Out [31:0]  = Latched 32-bit MMIO Read Data
 */
module bscan_jtag_dtm_and_trace (
    input  wire        clk_100m,
    input  wire        rst_n,

    /* Secondary Bus Master Interface to Internal 32-Bit MMIO Fabric */
    output logic        jtag_req_valid_o,
    output logic        jtag_req_we_o,
    output logic [15:0] jtag_req_addr_o,
    output logic [31:0] jtag_req_wdata_o,
    input  wire         jtag_rsp_done_i,
    input  wire  [31:0] jtag_rsp_rdata_i,
    output logic [15:0] jtag_access_cnt_o,

    /* On-Chip 256 x 64-Bit Trace Logic Analyzer Inputs */
    input  wire         trace_sample_trig_i,
    input  wire  [63:0] trace_event_word_i,
    input  wire  [7:0]  trace_rd_idx_i,
    output logic [63:0] trace_rd_word_o,
    output logic [15:0] trace_wr_total_o
);

    /* --- 1. BSCANE2 USER1 (Command Shift & Update) --- */
    wire u1_capture, u1_drck, u1_reset, u1_sel, u1_shift, u1_tck, u1_tdi, u1_update;
    wire u1_tdo;

    BSCANE2 #(.JTAG_CHAIN(1)) u_bscan_user1 (
        .CAPTURE (u1_capture),
        .DRCK    (u1_drck),
        .RESET   (u1_reset),
        .RUNTEST (),
        .SEL     (u1_sel),
        .SHIFT   (u1_shift),
        .TCK     (u1_tck),
        .TDI     (u1_tdi),
        .TMS     (),
        .UPDATE  (u1_update),
        .TDO     (u1_tdo)
    );

    logic [63:0] u1_shreg = 64'd0;
    logic [63:0] u1_latched_tck = 64'd0;
    logic        u1_req_tog_tck = 1'b0;

    assign u1_tdo = u1_shreg[0];

    always_ff @(posedge u1_tck) begin
        if (u1_sel) begin
            if (u1_capture) begin
                u1_shreg <= {16'h4E58, 16'h3741, u1_latched_tck[31:0]};
            end else if (u1_shift) begin
                /* JTAG shifts LSB-first: TDI enters bit 63, TDO exits bit 0 */
                u1_shreg <= {u1_tdi, u1_shreg[63:1]};
            end
        end
    end

    /* Latch command on UPDATE rising edge (or TCK gated with UPDATE; BSCANE2 UPDATE is a pulse in TCK domain) */
    logic u1_upd_d;
    always_ff @(posedge u1_tck) begin
        u1_upd_d <= u1_update && u1_sel;
        if ((u1_update && u1_sel) && !u1_upd_d) begin
            if (u1_shreg[63]) begin
                u1_latched_tck <= u1_shreg;
                u1_req_tog_tck <= ~u1_req_tog_tck;
            end
        end
    end

    /* CDC into clk_100m */
    (* ASYNC_REG = "TRUE" *) logic [2:0] u1_tog_sync;
    logic        jtag_inflight;
    logic [31:0] last_jtag_rdata;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            u1_tog_sync       <= 3'b000;
            jtag_req_valid_o  <= 1'b0;
            jtag_req_we_o     <= 1'b0;
            jtag_req_addr_o   <= 16'd0;
            jtag_req_wdata_o  <= 32'd0;
            jtag_inflight     <= 1'b0;
            last_jtag_rdata   <= 32'h1363_1093;
            jtag_access_cnt_o <= 16'd0;
        end else begin
            u1_tog_sync <= {u1_tog_sync[1:0], u1_req_tog_tck};
            if (u1_tog_sync[2] != u1_tog_sync[1] && !jtag_inflight) begin
                jtag_req_valid_o <= 1'b1;
                jtag_req_we_o    <= u1_latched_tck[62];
                jtag_req_addr_o  <= u1_latched_tck[47:32];
                jtag_req_wdata_o <= u1_latched_tck[31:0];
                jtag_inflight    <= 1'b1;
            end else if (jtag_inflight) begin
                if (jtag_rsp_done_i) begin
                    jtag_req_valid_o  <= 1'b0;
                    jtag_inflight     <= 1'b0;
                    last_jtag_rdata   <= jtag_rsp_rdata_i;
                    jtag_access_cnt_o <= jtag_access_cnt_o + 16'd1;
                end
            end
        end
    end

    /* --- 2. BSCANE2 USER2 (64-Bit Status & Readback DR) --- */
    wire u2_capture, u2_sel, u2_shift, u2_tck, u2_tdi;
    wire u2_tdo;

    BSCANE2 #(.JTAG_CHAIN(2)) u_bscan_user2 (
        .CAPTURE (u2_capture),
        .DRCK    (),
        .RESET   (),
        .RUNTEST (),
        .SEL     (u2_sel),
        .SHIFT   (u2_shift),
        .TCK     (u2_tck),
        .TDI     (u2_tdi),
        .TMS     (),
        .UPDATE  (),
        .TDO     (u2_tdo)
    );

    logic [63:0] u2_shreg = 64'd0;
    assign u2_tdo = u2_shreg[0];

    always_ff @(posedge u2_tck) begin
        if (u2_sel) begin
            if (u2_capture) begin
                u2_shreg <= {16'hA55A, jtag_access_cnt_o[14:0], jtag_inflight, last_jtag_rdata};
            end else if (u2_shift) begin
                u2_shreg <= {u2_tdi, u2_shreg[63:1]};
            end
        end
    end

    /* --- 3. 256-Entry x 64-Bit On-Chip Silicon Trace Ring Buffer (Inferred Block RAM) --- */
    logic [63:0] trace_bram [0:255];
    logic [7:0]  trace_wptr;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            trace_wptr     <= 8'd0;
            trace_wr_total_o <= 16'd0;
        end else if (trace_sample_trig_i) begin
            trace_bram[trace_wptr] <= trace_event_word_i;
            trace_wptr             <= trace_wptr + 8'd1;
            trace_wr_total_o       <= trace_wr_total_o + 16'd1;
        end
    end

    always_ff @(posedge clk_100m) begin
        trace_rd_word_o <= trace_bram[trace_rd_idx_i];
    end

endmodule
`default_nettype wire
