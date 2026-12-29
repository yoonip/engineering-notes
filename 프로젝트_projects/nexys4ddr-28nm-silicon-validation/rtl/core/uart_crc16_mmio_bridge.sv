`timescale 1ns / 1ps
`default_nettype none

/*
 * Dual-Master CRC-16-CCITT Framed UART (921,600 bps) + JTAG MMIO Bus Bridge
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C (100.000 MHz clk_sys)
 *
 * Frame Format (Little-Endian Multi-Byte Fields):
 *   Request:  [0xA5][0x5A][SEQ][OP][LEN][Payload (LEN bytes)][CRC16_LO][CRC16_HI]
 *   Response: [0xA5][0x5A][SEQ][OP|0x80][LEN][Payload (LEN bytes)][CRC16_LO][CRC16_HI]
 *   CRC-16-CCITT (poly 0x1021, init 0xFFFF) covers [SEQ, OP, LEN, Payload].
 *
 * Supported Opcodes:
 *   0x01: OP_PING         Req LEN=0 -> Rsp LEN=12: [u32 magic 0x4E583741 ("NX7A"), u32 uptime_cyc, u16 rx_ok, u16 crc_err]
 *   0x02: OP_READ32       Req LEN=2 [u16 addr] -> Rsp LEN=6 [u16 addr, u32 rdata]
 *   0x03: OP_WRITE32      Req LEN=6 [u16 addr, u32 wdata] -> Rsp LEN=6 [u16 addr, u32 rdata_after]
 *   0x04: OP_BURST_READ32 Req LEN=4 [u16 base_addr, u8 count(1..48), u8 step_mode(0=inc4,1=fixed)] -> Rsp LEN=4*count
 */
module uart_crc16_mmio_bridge #(
    parameter int CLK_HZ  = 100_000_000,
    parameter int BAUD_HZ = 921_600
) (
    input  wire        clk,
    input  wire        rst_n,

    /* FT2232HQ UART Pins */
    input  wire        uart_rx_i,
    output wire        uart_tx_o,

    /* Secondary Bus Master Port (from BSCANE2 Custom JTAG DTM) */
    input  wire        jtag_req_valid_i,
    input  wire        jtag_req_we_i,
    input  wire [15:0] jtag_req_addr_i,
    input  wire [31:0] jtag_req_wdata_i,
    output logic       jtag_rsp_done_o,
    output logic [31:0] jtag_rsp_rdata_o,

    /* Unified 32-bit Internal Silicon Characterization MMIO Bus */
    output logic        bus_req_o,
    output logic        bus_we_o,
    output logic [15:0] bus_addr_o,
    output logic [31:0] bus_wdata_o,
    input  wire  [31:0] bus_rdata_i,
    input  wire         bus_ack_i,

    /* Diagnostics */
    output logic [31:0] uptime_cycles_o,
    output logic [15:0] rx_frames_ok_o,
    output logic [15:0] rx_crc_err_o
);

    localparam int CLKS_PER_BIT = (CLK_HZ + (BAUD_HZ / 2)) / BAUD_HZ; /* 108 -> 925,926 bps (+0.47%) */
    localparam int HALF_BIT     = CLKS_PER_BIT / 2;

    /* --- 1. 2-FF Synchronized 8N1 UART Receiver --- */
    logic [2:0] rx_sync;
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) rx_sync <= 3'b111;
        else        rx_sync <= {rx_sync[1:0], uart_rx_i};
    end
    wire rx_bit = rx_sync[2];

    typedef enum logic [1:0] { RX_IDLE, RX_START, RX_DATA, RX_STOP } rx_state_e;
    rx_state_e   rxs;
    logic [15:0] rx_cnt;
    logic [2:0]  rx_idx;
    logic [7:0]  rx_shreg;
    logic        rx_byte_valid;
    logic [7:0]  rx_byte;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rxs           <= RX_IDLE;
            rx_cnt        <= 16'd0;
            rx_idx        <= 3'd0;
            rx_shreg      <= 8'd0;
            rx_byte_valid <= 1'b0;
            rx_byte       <= 8'd0;
        end else begin
            rx_byte_valid <= 1'b0;
            case (rxs)
                RX_IDLE: begin
                    if (!rx_bit) begin
                        rxs    <= RX_START;
                        rx_cnt <= 16'd0;
                    end
                end
                RX_START: begin
                    if (rx_cnt == HALF_BIT - 1) begin
                        if (!rx_bit) begin
                            rxs    <= RX_DATA;
                            rx_cnt <= 16'd0;
                            rx_idx <= 3'd0;
                        end else begin
                            rxs <= RX_IDLE;
                        end
                    end else begin
                        rx_cnt <= rx_cnt + 16'd1;
                    end
                end
                RX_DATA: begin
                    if (rx_cnt == CLKS_PER_BIT - 1) begin
                        rx_cnt           <= 16'd0;
                        rx_shreg[rx_idx] <= rx_bit;
                        if (rx_idx == 3'd7) rxs <= RX_STOP;
                        else                rx_idx <= rx_idx + 3'd1;
                    end else begin
                        rx_cnt <= rx_cnt + 16'd1;
                    end
                end
                RX_STOP: begin
                    if (rx_cnt == CLKS_PER_BIT - 1) begin
                        rxs <= RX_IDLE;
                        if (rx_bit) begin
                            rx_byte       <= rx_shreg;
                            rx_byte_valid <= 1'b1;
                        end
                    end else begin
                        rx_cnt <= rx_cnt + 16'd1;
                    end
                end
            endcase
        end
    end

    /* --- 2. 8N1 UART Transmitter --- */
    typedef enum logic [1:0] { TX_IDLE, TX_START, TX_DATA, TX_STOP } tx_state_e;
    tx_state_e   txs;
    logic [15:0] tx_cnt;
    logic [2:0]  tx_idx;
    logic [7:0]  tx_shreg;
    logic        tx_pin;
    logic        tx_start_req;
    logic [7:0]  tx_start_byte;
    wire         tx_busy = (txs != TX_IDLE);

    assign uart_tx_o = tx_pin;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            txs      <= TX_IDLE;
            tx_cnt   <= 16'd0;
            tx_idx   <= 3'd0;
            tx_shreg <= 8'hFF;
            tx_pin   <= 1'b1;
        end else begin
            case (txs)
                TX_IDLE: begin
                    tx_pin <= 1'b1;
                    if (tx_start_req) begin
                        tx_shreg <= tx_start_byte;
                        tx_cnt   <= 16'd0;
                        txs      <= TX_START;
                    end
                end
                TX_START: begin
                    tx_pin <= 1'b0;
                    if (tx_cnt == CLKS_PER_BIT - 1) begin
                        tx_cnt <= 16'd0;
                        tx_idx <= 3'd0;
                        txs    <= TX_DATA;
                    end else begin
                        tx_cnt <= tx_cnt + 16'd1;
                    end
                end
                TX_DATA: begin
                    tx_pin <= tx_shreg[tx_idx];
                    if (tx_cnt == CLKS_PER_BIT - 1) begin
                        tx_cnt <= 16'd0;
                        if (tx_idx == 3'd7) txs <= TX_STOP;
                        else                tx_idx <= tx_idx + 3'd1;
                    end else begin
                        tx_cnt <= tx_cnt + 16'd1;
                    end
                end
                TX_STOP: begin
                    tx_pin <= 1'b1;
                    if (tx_cnt == CLKS_PER_BIT - 1) begin
                        tx_cnt <= 16'd0;
                        txs    <= TX_IDLE;
                    end else begin
                        tx_cnt <= tx_cnt + 16'd1;
                    end
                end
            endcase
        end
    end

    /* --- 3. Combinational Byte-Wide CRC-16-CCITT Step Function --- */
    function automatic logic [15:0] crc16_step(input logic [15:0] crc_in, input logic [7:0] data_byte);
        logic [15:0] c;
        int k;
        begin
            c = crc_in ^ {data_byte, 8'h00};
            for (k = 0; k < 8; k = k + 1) begin
                if (c[15]) c = (c << 1) ^ 16'h1021;
                else       c = (c << 1);
            end
            crc16_step = c;
        end
    endfunction

    /* --- 4. Packet Parser, MMIO Arbiter & Response Framer --- */
    typedef enum logic [4:0] {
        ST_SOF0,
        ST_SOF1,
        ST_SEQ,
        ST_OP,
        ST_LEN,
        ST_PAYLOAD,
        ST_CRC_LO,
        ST_CRC_HI,
        ST_EXEC_CMD,
        ST_BUS_WAIT,
        ST_BUILD_ERR,
        ST_TX_SOF0,
        ST_TX_SOF1,
        ST_TX_HDR,
        ST_TX_PAYLOAD,
        ST_TX_CRC_LO,
        ST_TX_CRC_HI,
        ST_JTAG_WAIT
    } proto_state_e;

    proto_state_e pst;
    logic [7:0]  f_seq, f_op, f_len, f_idx;
    logic [7:0]  rx_pl [0:15];
    logic [7:0]  tx_pl [0:195]; /* Up to 48 * 4 = 192 bytes */
    logic [7:0]  rsp_op, rsp_len, tx_idx_p;
    logic [15:0] crc_acc, rx_crc_latch, tx_crc_acc;
    logic [2:0]  hdr_idx;

    /* Burst execution state */
    logic [15:0] cur_addr;
    logic [7:0]  burst_rem;
    logic [7:0]  burst_done_words;
    logic        burst_fixed;
    logic        post_write_read;

    /* Frame inter-byte timeout (25 ms = 2,500,000 cycles) prevents hung partial frames */
    logic [21:0] frame_watchdog;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            uptime_cycles_o <= 32'd0;
        end else begin
            uptime_cycles_o <= uptime_cycles_o + 32'd1;
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            pst              <= ST_SOF0;
            f_seq            <= 8'd0;
            f_op             <= 8'd0;
            f_len            <= 8'd0;
            f_idx            <= 8'd0;
            rsp_op           <= 8'd0;
            rsp_len          <= 8'd0;
            tx_idx_p         <= 8'd0;
            crc_acc          <= 16'hFFFF;
            rx_crc_latch     <= 16'h0000;
            tx_crc_acc       <= 16'hFFFF;
            hdr_idx          <= 3'd0;
            cur_addr         <= 16'd0;
            burst_rem        <= 8'd0;
            burst_done_words <= 8'd0;
            burst_fixed      <= 1'b0;
            post_write_read  <= 1'b0;
            frame_watchdog   <= 22'd0;
            bus_req_o        <= 1'b0;
            bus_we_o         <= 1'b0;
            bus_addr_o       <= 16'd0;
            bus_wdata_o      <= 32'd0;
            tx_start_req     <= 1'b0;
            tx_start_byte    <= 8'd0;
            rx_frames_ok_o   <= 16'd0;
            rx_crc_err_o     <= 16'd0;
            jtag_rsp_done_o  <= 1'b0;
            jtag_rsp_rdata_o <= 32'd0;
        end else begin
            tx_start_req    <= 1'b0;
            bus_req_o       <= 1'b0;
            jtag_rsp_done_o <= 1'b0;

            /* Partial-frame deadlock watchdog */
            if (pst == ST_SOF0) begin
                frame_watchdog <= 22'd0;
            end else if (pst <= ST_CRC_HI) begin
                if (rx_byte_valid) frame_watchdog <= 22'd0;
                else if (frame_watchdog == 22'd2_500_000) pst <= ST_SOF0;
                else frame_watchdog <= frame_watchdog + 22'd1;
            end

            case (pst)
                ST_SOF0: begin
                    /* Service JTAG BSCANE2 secondary master whenever UART parser is idle */
                    if (rx_byte_valid && rx_byte == 8'hA5) begin
                        pst <= ST_SOF1;
                    end else if (jtag_req_valid_i) begin
                        bus_req_o   <= 1'b1;
                        bus_we_o    <= jtag_req_we_i;
                        bus_addr_o  <= jtag_req_addr_i;
                        bus_wdata_o <= jtag_req_wdata_i;
                        pst         <= ST_JTAG_WAIT;
                    end
                end

                ST_JTAG_WAIT: begin
                    if (bus_ack_i) begin
                        jtag_rsp_rdata_o <= bus_rdata_i;
                        jtag_rsp_done_o  <= 1'b1;
                        pst              <= ST_SOF0;
                    end else begin
                        bus_req_o <= 1'b1;
                    end
                end

                ST_SOF1: begin
                    if (rx_byte_valid) begin
                        if (rx_byte == 8'h5A) begin
                            crc_acc <= 16'hFFFF;
                            pst     <= ST_SEQ;
                        end else if (rx_byte == 8'hA5) begin
                            pst     <= ST_SOF1;
                        end else begin
                            pst     <= ST_SOF0;
                        end
                    end
                end

                ST_SEQ: begin
                    if (rx_byte_valid) begin
                        f_seq   <= rx_byte;
                        crc_acc <= crc16_step(crc_acc, rx_byte);
                        pst     <= ST_OP;
                    end
                end

                ST_OP: begin
                    if (rx_byte_valid) begin
                        f_op    <= rx_byte;
                        crc_acc <= crc16_step(crc_acc, rx_byte);
                        pst     <= ST_LEN;
                    end
                end

                ST_LEN: begin
                    if (rx_byte_valid) begin
                        if (rx_byte > 8'd16) begin
                            rx_crc_err_o <= rx_crc_err_o + 16'd1;
                            pst          <= ST_SOF0;
                        end else begin
                            f_len   <= rx_byte;
                            f_idx   <= 8'd0;
                            crc_acc <= crc16_step(crc_acc, rx_byte);
                            pst     <= (rx_byte == 8'd0) ? ST_CRC_LO : ST_PAYLOAD;
                        end
                    end
                end

                ST_PAYLOAD: begin
                    if (rx_byte_valid) begin
                        rx_pl[f_idx[3:0]] <= rx_byte;
                        crc_acc           <= crc16_step(crc_acc, rx_byte);
                        if (f_idx + 8'd1 == f_len) pst <= ST_CRC_LO;
                        else                       f_idx <= f_idx + 8'd1;
                    end
                end

                ST_CRC_LO: begin
                    if (rx_byte_valid) begin
                        rx_crc_latch[7:0] <= rx_byte;
                        pst               <= ST_CRC_HI;
                    end
                end

                ST_CRC_HI: begin
                    if (rx_byte_valid) begin
                        if ({rx_byte, rx_crc_latch[7:0]} == crc_acc) begin
                            rx_frames_ok_o <= rx_frames_ok_o + 16'd1;
                            pst            <= ST_EXEC_CMD;
                        end else begin
                            rx_crc_err_o <= rx_crc_err_o + 16'd1;
                            pst          <= ST_SOF0;
                        end
                    end
                end

                ST_EXEC_CMD: begin
                    post_write_read <= 1'b0;
                    case (f_op)
                        8'h01: begin /* OP_PING */
                            rsp_op  <= 8'h81;
                            rsp_len <= 8'd12;
                            /* Magic "NX7A" = 0x4E583741 */
                            {tx_pl[3], tx_pl[2], tx_pl[1], tx_pl[0]}   <= 32'h4E58_3741;
                            {tx_pl[7], tx_pl[6], tx_pl[5], tx_pl[4]}   <= uptime_cycles_o;
                            {tx_pl[9], tx_pl[8]}                       <= rx_frames_ok_o;
                            {tx_pl[11], tx_pl[10]}                     <= rx_crc_err_o;
                            pst <= ST_TX_SOF0;
                        end

                        8'h02: begin /* OP_READ32 */
                            if (f_len < 8'd2) begin
                                pst <= ST_BUILD_ERR;
                            end else begin
                                cur_addr         <= {rx_pl[1], rx_pl[0]};
                                tx_pl[0]         <= rx_pl[0];
                                tx_pl[1]         <= rx_pl[1];
                                rsp_op           <= 8'h82;
                                rsp_len          <= 8'd6;
                                burst_rem        <= 8'd1;
                                burst_done_words <= 8'd0;
                                burst_fixed      <= 1'b1;
                                bus_req_o        <= 1'b1;
                                bus_we_o         <= 1'b0;
                                bus_addr_o       <= {rx_pl[1], rx_pl[0]};
                                pst              <= ST_BUS_WAIT;
                            end
                        end

                        8'h03: begin /* OP_WRITE32 */
                            if (f_len < 8'd6) begin
                                pst <= ST_BUILD_ERR;
                            end else begin
                                cur_addr        <= {rx_pl[1], rx_pl[0]};
                                tx_pl[0]        <= rx_pl[0];
                                tx_pl[1]        <= rx_pl[1];
                                rsp_op          <= 8'h83;
                                rsp_len         <= 8'd6;
                                post_write_read <= 1'b1;
                                bus_req_o       <= 1'b1;
                                bus_we_o        <= 1'b1;
                                bus_addr_o      <= {rx_pl[1], rx_pl[0]};
                                bus_wdata_o     <= {rx_pl[5], rx_pl[4], rx_pl[3], rx_pl[2]};
                                pst             <= ST_BUS_WAIT;
                            end
                        end

                        8'h04: begin /* OP_BURST_READ32 */
                            if (f_len < 8'd4 || rx_pl[2] == 8'd0 || rx_pl[2] > 8'd48) begin
                                pst <= ST_BUILD_ERR;
                            end else begin
                                cur_addr         <= {rx_pl[1], rx_pl[0]};
                                burst_rem        <= rx_pl[2];
                                burst_done_words <= 8'd0;
                                burst_fixed      <= rx_pl[3][0];
                                rsp_op           <= 8'h84;
                                rsp_len          <= {rx_pl[2][5:0], 2'b00};
                                bus_req_o        <= 1'b1;
                                bus_we_o         <= 1'b0;
                                bus_addr_o       <= {rx_pl[1], rx_pl[0]};
                                pst              <= ST_BUS_WAIT;
                            end
                        end

                        default: pst <= ST_BUILD_ERR;
                    endcase
                end

                ST_BUS_WAIT: begin
                    if (bus_ack_i) begin
                        if (post_write_read) begin
                            /* Immediately read back register value after write */
                            post_write_read  <= 1'b0;
                            burst_rem        <= 8'd1;
                            burst_done_words <= 8'd0;
                            burst_fixed      <= 1'b1;
                            bus_req_o        <= 1'b1;
                            bus_we_o         <= 1'b0;
                            bus_addr_o       <= cur_addr;
                        end else if (f_op == 8'h02 || f_op == 8'h03) begin
                            {tx_pl[5], tx_pl[4], tx_pl[3], tx_pl[2]} <= bus_rdata_i;
                            pst <= ST_TX_SOF0;
                        end else begin
                            /* OP_BURST_READ32 */
                            tx_pl[{burst_done_words[5:0], 2'b00} + 8'd0] <= bus_rdata_i[7:0];
                            tx_pl[{burst_done_words[5:0], 2'b00} + 8'd1] <= bus_rdata_i[15:8];
                            tx_pl[{burst_done_words[5:0], 2'b00} + 8'd2] <= bus_rdata_i[23:16];
                            tx_pl[{burst_done_words[5:0], 2'b00} + 8'd3] <= bus_rdata_i[31:24];
                            if (burst_rem == 8'd1) begin
                                pst <= ST_TX_SOF0;
                            end else begin
                                burst_rem        <= burst_rem - 8'd1;
                                burst_done_words <= burst_done_words + 8'd1;
                                cur_addr         <= burst_fixed ? cur_addr : (cur_addr + 16'd4);
                                bus_req_o        <= 1'b1;
                                bus_we_o         <= 1'b0;
                                bus_addr_o       <= burst_fixed ? cur_addr : (cur_addr + 16'd4);
                            end
                        end
                    end else begin
                        bus_req_o <= 1'b1;
                    end
                end

                ST_BUILD_ERR: begin
                    rsp_op    <= 8'hFF;
                    rsp_len   <= 8'd2;
                    tx_pl[0]  <= f_op;
                    tx_pl[1]  <= 8'hE1;
                    pst       <= ST_TX_SOF0;
                end

                ST_TX_SOF0: begin
                    if (!tx_busy && !tx_start_req) begin
                        tx_start_byte <= 8'hA5;
                        tx_start_req  <= 1'b1;
                        pst           <= ST_TX_SOF1;
                    end
                end

                ST_TX_SOF1: begin
                    if (!tx_busy && !tx_start_req) begin
                        tx_start_byte <= 8'h5A;
                        tx_start_req  <= 1'b1;
                        tx_crc_acc    <= 16'hFFFF;
                        hdr_idx       <= 3'd0;
                        pst           <= ST_TX_HDR;
                    end
                end

                ST_TX_HDR: begin
                    if (!tx_busy && !tx_start_req) begin
                        logic [7:0] hb;
                        hb = (hdr_idx == 3'd0) ? f_seq : ((hdr_idx == 3'd1) ? rsp_op : rsp_len);
                        tx_start_byte <= hb;
                        tx_start_req  <= 1'b1;
                        tx_crc_acc    <= crc16_step(tx_crc_acc, hb);
                        if (hdr_idx == 3'd2) begin
                            tx_idx_p <= 8'd0;
                            pst      <= (rsp_len == 8'd0) ? ST_TX_CRC_LO : ST_TX_PAYLOAD;
                        end else begin
                            hdr_idx <= hdr_idx + 3'd1;
                        end
                    end
                end

                ST_TX_PAYLOAD: begin
                    if (!tx_busy && !tx_start_req) begin
                        tx_start_byte <= tx_pl[tx_idx_p];
                        tx_start_req  <= 1'b1;
                        tx_crc_acc    <= crc16_step(tx_crc_acc, tx_pl[tx_idx_p]);
                        if (tx_idx_p + 8'd1 == rsp_len) pst <= ST_TX_CRC_LO;
                        else                            tx_idx_p <= tx_idx_p + 8'd1;
                    end
                end

                ST_TX_CRC_LO: begin
                    if (!tx_busy && !tx_start_req) begin
                        tx_start_byte <= tx_crc_acc[7:0];
                        tx_start_req  <= 1'b1;
                        pst           <= ST_TX_CRC_HI;
                    end
                end

                ST_TX_CRC_HI: begin
                    if (!tx_busy && !tx_start_req) begin
                        tx_start_byte <= tx_crc_acc[15:8];
                        tx_start_req  <= 1'b1;
                        pst           <= ST_SOF0;
                    end
                end

                default: pst <= ST_SOF0;
            endcase
        end
    end

endmodule
`default_nettype wire
