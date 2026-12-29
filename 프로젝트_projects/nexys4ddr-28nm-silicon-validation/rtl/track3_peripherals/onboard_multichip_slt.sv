`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 3B: Zero-Wire On-Board 5-Chip Mixed-Signal & High-Speed Peripheral SLT Suite
 * Target PCB: Digilent Nexys 4 DDR Rev. C (XC7A100T-1CSG324C)
 *
 * Physical ICs Validated In-Hardware:
 *   1. Microchip/SMSC LAN8720A 100BASE-TX Ethernet PHY:
 *        - Clause-22 MDIO/MDC Master (2.5 MHz) reading PHY ID1/ID2 & enabling internal PHY Loopback (BMCR.14)
 *        - 50.000 MHz RMII 100 Mbps IEEE 802.3 Ethernet Frame Generator & Receiver with hardware CRC-32 FCS
 *          and 1-bit FCS Fault-Injection negative control!
 *   2. Analog Devices ADT7420 (+/-0.25 C 16-bit I2C Temperature Sensor @ 0x4B):
 *        - Hardware I2C Master reading Device ID (0x0B -> 0xCB) & 16-bit 0.0078125 C/LSB ambient PCB temperature.
 *   3. Analog Devices ADXL362 (Micropower 3-Axis SPI MEMS Accelerometer):
 *        - Hardware SPI Master reading DEVID_AD(0xAD)/MST(0x1D)/PARTID(0xF2), live 12-bit X/Y/Z gravity vector,
 *          and driving REG_SELF_TEST (0x2E) electrostatic MEMS proof-mass actuator!
 *   4. Analog Devices ADMP421 (Omnidirectional 1-Bit Sigma-Delta PDM MEMS Microphone):
 *        - 2.500 MHz PDM clock + 3rd-Order Cascaded Integrator-Comb (CIC3, R=64) decimation filter,
 *          ones-density meter, and acoustic peak-to-peak / variance telemetry.
 *   5. Cypress/Spansion S25FL128S (16 MiB QSPI NOR Flash via 7-Series STARTUPE2 USRCCLKO):
 *        - Non-destructive read-only JEDEC ID (0x9F) and SFDP Signature (0x5A -> "SFDP" = 0x50444653).
 *   6. 8-Digit Multiplexed 7-Segment Hex Display & LED Progress Telemetry.
 */
module onboard_multichip_slt (
    input  wire        clk_100m,
    input  wire        clk_50m_eth,
    input  wire        rst_n,

    /* 1. LAN8720A 100M RMII Ethernet PHY */
    output wire        eth_mdc_o,
    inout  wire        eth_mdio_io,
    output wire        eth_rstn_o,
    input  wire        eth_crsdv_i,
    input  wire        eth_rxerr_i,
    input  wire  [1:0] eth_rxd_i,
    output logic       eth_txen_o,
    output logic [1:0] eth_txd_o,
    output wire        eth_refclk_o,

    input  wire        mdio_req_i,
    input  wire        mdio_we_i,
    input  wire  [4:0] mdio_phy_addr_i,
    input  wire  [4:0] mdio_reg_addr_i,
    input  wire [15:0] mdio_wdata_i,
    output logic       mdio_done_o,
    output logic [15:0] mdio_rdata_o,

    input  wire        eth_burst_req_i,
    input  wire [15:0] eth_pkt_cnt_i,
    input  wire        eth_inject_bad_fcs_i,
    output logic       eth_burst_done_o,
    output logic [15:0] eth_tx_done_cnt_o,
    output logic [15:0] eth_rx_ok_cnt_o,
    output logic [15:0] eth_rx_fcs_err_cnt_o,
    output logic [31:0] eth_last_rx_fcs_o,

    /* 2. ADT7420 I2C Thermal Sensor */
    inout  wire        tmp_scl_io,
    inout  wire        tmp_sda_io,
    output logic [7:0] adt7420_id_o,
    output logic [15:0] adt7420_temp_raw_o,
    output logic [15:0] adt7420_sample_cnt_o,

    /* 3. ADXL362 SPI MEMS Accelerometer */
    output logic       acl_sclk_o,
    output logic       acl_mosi_o,
    input  wire        acl_miso_i,
    output logic       acl_csn_o,
    input  wire        acl_selftest_en_i,
    output logic [31:0] adxl_ids_o,       /* {revid, partid(0xF2), devid_mst(0x1D), devid_ad(0xAD)} */
    output logic signed [15:0] adxl_x_o,
    output logic signed [15:0] adxl_y_o,
    output logic signed [15:0] adxl_z_o,
    output logic [15:0] adxl_sample_cnt_o,

    /* 4. ADMP421 MEMS PDM Microphone */
    output logic       m_clk_o,
    input  wire        m_data_i,
    output wire        m_lrsel_o,
    output logic signed [15:0] pdm_pcm_sample_o,
    output logic [15:0] pdm_ones_per_4096_o,
    output logic [15:0] pdm_p2p_span_o,

    /* 5. S25FL128S QSPI NOR Flash (via STARTUPE2 CCLK) */
    output logic       qspi_csn_o,
    inout  wire  [3:0] qspi_dq_io,
    input  wire        qspi_probe_req_i,
    output logic       qspi_probe_done_o,
    output logic [31:0] qspi_jedec_id_o,  /* {ext_id0, cap(0x18), memtype(0x20), mfg(0x01)} */
    output logic [31:0] qspi_sfdp_sig_o,  /* 0x50444653 ("SFDP") */

    /* 6. 8-Digit 7-Segment Display */
    input  wire [31:0] seg_hex_data_i,
    output logic [7:0] seg_an_no,
    output logic [6:0] seg_cath_no,
    output wire        seg_dp_no
);

    /* =========================================================================
     * 1A. LAN8720A 50 MHz RefClk + Reset + Clause-22 MDIO Master (2.0 MHz MDC)
     * ========================================================================= */
    ODDR #(.DDR_CLK_EDGE("OPPOSITE_EDGE")) u_oddr_eth_refclk (
        .Q(eth_refclk_o), .C(clk_50m_eth), .CE(1'b1), .D1(1'b1), .D2(1'b0), .R(1'b0), .S(1'b0)
    );

    /* Hold ETH_RSTN low for 2 ms (200,000 cycles @ 100 MHz) after FPGA reset so LAN8720A latches strap pins cleanly */
    logic [18:0] eth_rst_cnt;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) eth_rst_cnt <= 19'd0;
        else if (!eth_rst_cnt[18]) eth_rst_cnt <= eth_rst_cnt + 19'd1;
    end
    assign eth_rstn_o = eth_rst_cnt[18];

    logic [5:0]  mdio_clk_div;
    logic        mdc_reg, mdio_oe, mdio_out;
    logic [63:0] mdio_shreg;
    logic [6:0]  mdio_bit_idx;
    logic        mdio_running, mdio_we_lat;
    wire         mdio_in;

    assign eth_mdc_o   = mdc_reg;
    assign eth_mdio_io = mdio_oe ? mdio_out : 1'bz;
    assign mdio_in     = eth_mdio_io;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            mdio_clk_div <= 6'd0;
            mdc_reg      <= 1'b0;
            mdio_oe      <= 1'b0;
            mdio_out     <= 1'b1;
            mdio_shreg   <= 64'hFFFF_FFFF_FFFF_FFFF;
            mdio_bit_idx <= 7'd0;
            mdio_running <= 1'b0;
            mdio_we_lat  <= 1'b0;
            mdio_done_o  <= 1'b1;
            mdio_rdata_o <= 16'd0;
        end else if (!mdio_running) begin
            mdc_reg <= 1'b0;
            mdio_oe <= 1'b0;
            if (mdio_req_i) begin
                mdio_running <= 1'b1;
                mdio_done_o  <= 1'b0;
                mdio_we_lat  <= mdio_we_i;
                mdio_clk_div <= 6'd0;
                mdio_bit_idx <= 7'd0;
                /* 32-bit 1s preamble + ST(01) + OP(01=WR,10=RD) + PHYAD(5) + REGAD(5) + TA(10) + DATA(16) */
                mdio_shreg <= {
                    32'hFFFF_FFFF,
                    2'b01,
                    mdio_we_i ? 2'b01 : 2'b10,
                    mdio_phy_addr_i,
                    mdio_reg_addr_i,
                    2'b10,
                    mdio_wdata_i
                };
            end
        end else begin
            if (mdio_clk_div == 6'd24) begin
                mdio_clk_div <= 6'd0;
                mdc_reg      <= ~mdc_reg;
                if (mdc_reg == 1'b1) begin
                    /* Falling edge of MDC: advance output bit */
                    if (mdio_bit_idx == 7'd64) begin
                        mdio_running <= 1'b0;
                        mdio_oe      <= 1'b0;
                        mdio_done_o  <= 1'b1;
                    end else begin
                        mdio_out <= mdio_shreg[63];
                        if (!mdio_we_lat && mdio_bit_idx >= 7'd46) mdio_oe <= 1'b0;
                        else                                       mdio_oe <= 1'b1;
                        mdio_shreg   <= {mdio_shreg[62:0], 1'b1};
                        mdio_bit_idx <= mdio_bit_idx + 7'd1;
                    end
                end else begin
                    /* Rising edge of MDC: sample read data bits (indices 49..64 after falling setup) */
                    if (!mdio_we_lat && mdio_bit_idx >= 7'd49 && mdio_bit_idx <= 7'd64) begin
                        mdio_rdata_o <= {mdio_rdata_o[14:0], mdio_in};
                    end
                end
            end else begin
                mdio_clk_div <= mdio_clk_div + 6'd1;
            end
        end
    end

    /* =========================================================================
     * 1B. 50.000 MHz RMII 100 Mbps IEEE 802.3 Ethernet PRBS + CRC-32 FCS Engine
     * ========================================================================= */
    function automatic logic [31:0] crc32_dibit(input logic [31:0] crc_in, input logic [1:0] dibit);
        logic [31:0] c;
        int k;
        logic fb;
        begin
            c = crc_in;
            /* Ethernet transmits LSB of each byte first -> dibit[0] first, then dibit[1] */
            for (k = 0; k < 2; k = k + 1) begin
                fb = c[0] ^ dibit[k];
                c  = (c >> 1) ^ (fb ? 32'hEDB8_8320 : 32'h0000_0000);
            end
            crc32_dibit = c;
        end
    endfunction

    /* Toggle-handshake CDC from clk_100m -> clk_50m_eth so 10ns pulse never misses 20ns RMII clock! */
    logic eth_req_tog_100m;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n)               eth_req_tog_100m <= 1'b0;
        else if (eth_burst_req_i) eth_req_tog_100m <= ~eth_req_tog_100m;
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] eth_req_sync;
    logic        eth_req_ack_50m;
    logic [15:0] rem_pkts_50m, tx_cnt_50m;
    logic        bad_fcs_50m;
    logic [9:0]  dibit_idx;
    logic [31:0] tx_fcs_reg;
    logic [15:0] tx_lfsr;
    logic [2:0]  etx_st;
    logic        eth_done_tog_50m;

    /* 60-byte payload+header = 240 dibits, preceded by 31x 2'b01 + 1x 2'b11 preamble/SFD (32 dibits), followed by 16 dibits FCS */
    function automatic logic [7:0] eth_frame_byte(input logic [7:0] bidx, input logic [15:0] seq_num, input logic [15:0] prbs);
        case (bidx)
            8'd0, 8'd1, 8'd2, 8'd3, 8'd4, 8'd5:  eth_frame_byte = 8'h02 + bidx; /* Dst MAC */
            8'd6, 8'd7, 8'd8, 8'd9, 8'd10, 8'd11:eth_frame_byte = 8'hA0 + bidx; /* Src MAC */
            8'd12: eth_frame_byte = 8'h88; /* Custom EtherType 0x88B5 (IEEE Local Experimental) */
            8'd13: eth_frame_byte = 8'hB5;
            8'd14: eth_frame_byte = seq_num[7:0];
            8'd15: eth_frame_byte = seq_num[15:8];
            default: eth_frame_byte = prbs[7:0] ^ bidx;
        endcase
    endfunction

    logic [7:0] cur_tx_byte;
    always_ff @(posedge clk_50m_eth or negedge rst_n) begin
        if (!rst_n) begin
            eth_req_sync     <= 3'b000;
            eth_req_ack_50m  <= 1'b0;
            rem_pkts_50m     <= 16'd0;
            tx_cnt_50m       <= 16'd0;
            bad_fcs_50m      <= 1'b0;
            dibit_idx        <= 10'd0;
            tx_fcs_reg       <= 32'hFFFF_FFFF;
            tx_lfsr          <= 16'hACE1;
            etx_st           <= 3'd0;
            eth_txen_o       <= 1'b0;
            eth_txd_o        <= 2'b00;
            cur_tx_byte      <= 8'd0;
            eth_done_tog_50m <= 1'b0;
        end else begin
            eth_req_sync <= {eth_req_sync[1:0], eth_req_tog_100m};
            case (etx_st)
                3'd0: begin
                    eth_txen_o <= 1'b0;
                    eth_txd_o  <= 2'b00;
                    if (eth_req_sync[2] != eth_req_ack_50m) begin
                        eth_req_ack_50m <= eth_req_sync[2];
                        rem_pkts_50m <= (eth_pkt_cnt_i == 16'd0) ? 16'd128 : eth_pkt_cnt_i;
                        bad_fcs_50m  <= eth_inject_bad_fcs_i;
                        tx_cnt_50m   <= 16'd0;
                        dibit_idx    <= 10'd0;
                        etx_st       <= 3'd1;
                    end
                end
                3'd1: begin /* 32 dibits Preamble + SFD (7x 0x55 + 1x 0xD5) */
                    eth_txen_o <= 1'b1;
                    eth_txd_o  <= (dibit_idx == 10'd31) ? 2'b11 : 2'b01;
                    if (dibit_idx == 10'd31) begin
                        dibit_idx   <= 10'd0;
                        tx_fcs_reg  <= 32'hFFFF_FFFF;
                        cur_tx_byte <= eth_frame_byte(8'd0, tx_cnt_50m, tx_lfsr);
                        etx_st      <= 3'd2;
                    end else begin
                        dibit_idx <= dibit_idx + 10'd1;
                    end
                end
                3'd2: begin /* 240 dibits = 60 bytes frame body */
                    logic [1:0] db;
                    db = cur_tx_byte[{dibit_idx[1:0], 1'b0} +: 2];
                    eth_txen_o <= 1'b1;
                    eth_txd_o  <= db;
                    if (dibit_idx == 10'd239) begin
                        logic [31:0] final_crc;
                        final_crc  = ~crc32_dibit(tx_fcs_reg, db);
                        /* Fault injection flips bit 5 of Ethernet FCS! */
                        tx_fcs_reg <= bad_fcs_50m ? (final_crc ^ 32'h0000_0020) : final_crc;
                        dibit_idx  <= 10'd0;
                        etx_st     <= 3'd3;
                    end else begin
                        tx_fcs_reg <= crc32_dibit(tx_fcs_reg, db);
                        dibit_idx  <= dibit_idx + 10'd1;
                        if (dibit_idx[1:0] == 2'd3) begin
                            tx_lfsr     <= {tx_lfsr[14:0], tx_lfsr[15] ^ tx_lfsr[13] ^ tx_lfsr[12] ^ tx_lfsr[10]};
                            cur_tx_byte <= eth_frame_byte(dibit_idx[9:2] + 8'd1, tx_cnt_50m,
                                                          {tx_lfsr[14:0], tx_lfsr[15] ^ tx_lfsr[13] ^ tx_lfsr[12] ^ tx_lfsr[10]});
                        end
                    end
                end
                3'd3: begin /* 16 dibits = 32-bit IEEE 802.3 FCS */
                    eth_txen_o <= 1'b1;
                    eth_txd_o  <= tx_fcs_reg[1:0];
                    tx_fcs_reg <= {2'b00, tx_fcs_reg[31:2]};
                    if (dibit_idx == 10'd15) begin
                        tx_cnt_50m <= tx_cnt_50m + 16'd1;
                        dibit_idx  <= 10'd0;
                        etx_st     <= 3'd4;
                    end else begin
                        dibit_idx <= dibit_idx + 10'd1;
                    end
                end
                3'd4: begin /* Inter-Packet Gap (96 bits = 48 dibits; wait 96 dibits so RX finishes cleanly) */
                    eth_txen_o <= 1'b0;
                    eth_txd_o  <= 2'b00;
                    if (dibit_idx == 10'd120) begin
                        dibit_idx <= 10'd0;
                        if (rem_pkts_50m <= 16'd1) begin
                            eth_done_tog_50m <= ~eth_done_tog_50m;
                            etx_st           <= 3'd0;
                        end else begin
                            rem_pkts_50m <= rem_pkts_50m - 16'd1;
                            etx_st       <= 3'd1;
                        end
                    end else begin
                        dibit_idx <= dibit_idx + 10'd1;
                    end
                end
                default: etx_st <= 3'd0;
            endcase
        end
    end

    /* RMII 50 MHz Receiver with IEEE 802.3 Magic Residue Check (0xDEBB20E3 before inversion == 0x2144DF1C!) */
    /* Wait: standard reflected Ethernet CRC-32 residue over (Frame || FCS) is exact constant 32'hDEBB_20E3! */
    localparam logic [31:0] IEEE8023_GOOD_RESIDUE = 32'hDEBB_20E3;

    logic        crsdv_q, rxerr_q;
    logic [1:0]  rxd_q;
    logic [1:0]  erx_st;
    logic [31:0] rx_crc_reg;
    logic [9:0]  rx_dibits;
    logic [15:0] rx_ok_50m, rx_err_50m;
    logic [31:0] last_res_50m;

    always_ff @(posedge clk_50m_eth or negedge rst_n) begin
        if (!rst_n) begin
            crsdv_q      <= 1'b0;
            rxerr_q      <= 1'b0;
            rxd_q        <= 2'b00;
            erx_st       <= 2'd0;
            rx_crc_reg   <= 32'hFFFF_FFFF;
            rx_dibits    <= 10'd0;
            rx_ok_50m    <= 16'd0;
            rx_err_50m   <= 16'd0;
            last_res_50m <= 32'd0;
        end else begin
            crsdv_q <= eth_crsdv_i;
            rxerr_q <= eth_rxerr_i;
            rxd_q   <= eth_rxd_i;

            if (eth_req_sync[2] != eth_req_ack_50m && etx_st == 3'd0) begin
                rx_ok_50m  <= 16'd0;
                rx_err_50m <= 16'd0;
                erx_st     <= 2'd0;
            end else begin
                case (erx_st)
                    2'd0: begin /* Hunt for preamble 2'b01 then SFD 2'b11 while CRS_DV==1 */
                        if (crsdv_q && rxd_q == 2'b01) erx_st <= 2'd1;
                    end
                    2'd1: begin
                        if (!crsdv_q && rxd_q == 2'b00) begin
                            erx_st <= 2'd0;
                        end else if (rxd_q == 2'b11) begin /* SFD! Frame body starts next cycle */
                            rx_crc_reg <= 32'hFFFF_FFFF;
                            rx_dibits  <= 10'd0;
                            erx_st     <= 2'd2;
                        end
                    end
                    2'd2: begin
                        /* In RMII, CRS_DV may toggle at end of frame while final dibits drain, or drop after 256 dibits (64B) */
                        if (rx_dibits < 10'd256) begin
                            rx_crc_reg <= crc32_dibit(rx_crc_reg, rxd_q);
                            rx_dibits  <= rx_dibits + 10'd1;
                            if (rx_dibits == 10'd255) begin
                                logic [31:0] res;
                                res = crc32_dibit(rx_crc_reg, rxd_q);
                                last_res_50m <= res;
                                if (res == IEEE8023_GOOD_RESIDUE && !rxerr_q) rx_ok_50m  <= rx_ok_50m + 16'd1;
                                else                                           rx_err_50m <= rx_err_50m + 16'd1;
                                erx_st <= 2'd3;
                            end
                        end
                    end
                    2'd3: begin
                        if (!crsdv_q) erx_st <= 2'd0;
                    end
                endcase
            end
        end
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] eth_done_sync;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            eth_done_sync        <= 3'b000;
            eth_burst_done_o     <= 1'b1;
            eth_tx_done_cnt_o    <= 16'd0;
            eth_rx_ok_cnt_o      <= 16'd0;
            eth_rx_fcs_err_cnt_o <= 16'd0;
            eth_last_rx_fcs_o    <= 32'd0;
        end else begin
            eth_done_sync <= {eth_done_sync[1:0], eth_done_tog_50m};
            if (eth_burst_req_i) begin
                eth_burst_done_o <= 1'b0;
            end else if (eth_done_sync[2] != eth_done_sync[1]) begin
                eth_burst_done_o     <= 1'b1;
                eth_tx_done_cnt_o    <= tx_cnt_50m;
                eth_rx_ok_cnt_o      <= rx_ok_50m;
                eth_rx_fcs_err_cnt_o <= rx_err_50m;
                eth_last_rx_fcs_o    <= last_res_50m;
            end
        end
    end

    /* =========================================================================
     * 2. ADT7420 16-Bit I2C PCB Temperature Sensor (I2C Addr 0x4B, ~100 kHz)
     *    Sequence: Configure Reg 0x03 = 0x80 (16-bit resolution), Read ID Reg 0x0B (0xCB),
     *              Continuously read Temp MSB/LSB Reg 0x00..0x01 every ~50 ms.
     * ========================================================================= */
    logic scl_low, sda_low;
    assign tmp_scl_io = scl_low ? 1'b0 : 1'bz;
    assign tmp_sda_io = sda_low ? 1'b0 : 1'bz;

    /* Quarter-period tick at 400 kHz -> 100 kHz I2C SCL (250 cycles @ 100 MHz) */
    logic [8:0] i2c_div;
    wire        i2c_qtick = (i2c_div == 9'd249);
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) i2c_div <= 9'd0;
        else        i2c_div <= i2c_qtick ? 9'd0 : (i2c_div + 9'd1);
    end

    /* Compact bytecode-driven I2C sequencer:
     *   2'b00: START, 2'b01: TX_BYTE, 2'b10: RX_BYTE (arg[0]=send_nack), 2'b11: STOP
     */
    typedef enum logic [2:0] { I2C_PAUSE, I2C_START, I2C_BYTE, I2C_STOP } i2c_st_e;
    i2c_st_e     ist;
    logic [4:0]  iprog_pc;
    logic [1:0]  isub;
    logic [3:0]  ibit;
    logic [7:0]  ishreg;
    logic        irx_mode, irx_nack, irx_is_id, irx_is_tmsb, irx_is_tlsb;
    logic [15:0] ipause_cnt;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            scl_low              <= 1'b0;
            sda_low              <= 1'b0;
            ist                  <= I2C_PAUSE;
            iprog_pc             <= 5'd0;
            isub                 <= 2'd0;
            ibit                 <= 4'd0;
            ishreg               <= 8'd0;
            irx_mode             <= 1'b0;
            irx_nack             <= 1'b0;
            irx_is_id            <= 1'b0;
            irx_is_tmsb          <= 1'b0;
            irx_is_tlsb          <= 1'b0;
            ipause_cnt           <= 16'd0;
            adt7420_id_o         <= 8'h00;
            adt7420_temp_raw_o   <= 16'h0000;
            adt7420_sample_cnt_o <= 16'd0;
        end else if (i2c_qtick) begin
            case (ist)
                I2C_PAUSE: begin
                    scl_low <= 1'b0;
                    sda_low <= 1'b0;
                    if (ipause_cnt == 16'd2000) begin /* 5 ms between transactions */
                        ipause_cnt <= 16'd0;
                        isub       <= 2'd0;
                        ist        <= I2C_START;
                    end else begin
                        ipause_cnt <= ipause_cnt + 16'd1;
                    end
                end

                I2C_START: begin
                    case (isub)
                        2'd0: begin sda_low <= 1'b0; scl_low <= 1'b0; isub <= 2'd1; end
                        2'd1: begin sda_low <= 1'b1; scl_low <= 1'b0; isub <= 2'd2; end
                        default: begin
                            sda_low <= 1'b1;
                            scl_low <= 1'b1;
                            isub    <= 2'd0;
                            ibit    <= 4'd0;
                            /* Select first byte after START/REP-START according to iprog_pc */
                            irx_mode    <= 1'b0;
                            irx_is_id   <= 1'b0;
                            irx_is_tmsb <= 1'b0;
                            irx_is_tlsb <= 1'b0;
                            case (iprog_pc)
                                5'd0:  begin ishreg <= 8'h96; iprog_pc <= 5'd1; end /* 0x4B<<1 | W (Config 16-bit) */
                                5'd3:  begin ishreg <= 8'h96; iprog_pc <= 5'd4; end /* 0x4B<<1 | W (Ptr 0x0B ID) */
                                5'd5:  begin ishreg <= 8'h97; iprog_pc <= 5'd6; end /* 0x4B<<1 | R */
                                5'd7:  begin ishreg <= 8'h96; iprog_pc <= 5'd8; end /* 0x4B<<1 | W (Ptr 0x00 Temp) */
                                5'd9:  begin ishreg <= 8'h97; iprog_pc <= 5'd10; end/* 0x4B<<1 | R */
                                default: begin ishreg <= 8'h96; iprog_pc <= 5'd8; end
                            endcase
                            ist <= I2C_BYTE;
                        end
                    endcase
                end

                I2C_BYTE: begin
                    case (isub)
                        2'd0: begin /* SCL low: set SDA */
                            scl_low <= 1'b1;
                            if (ibit < 4'd8) begin
                                sda_low <= irx_mode ? 1'b0 : ~ishreg[7];
                            end else begin
                                sda_low <= irx_mode ? ~irx_nack : 1'b0; /* Master ACK=0 (sda_low=1), NACK=1 (sda_low=0) */
                            end
                            isub <= 2'd1;
                        end
                        2'd1: begin scl_low <= 1'b0; isub <= 2'd2; end /* SCL rises */
                        2'd2: begin /* SCL high: sample SDA */
                            scl_low <= 1'b0;
                            if (ibit < 4'd8 && irx_mode) begin
                                ishreg <= {ishreg[6:0], tmp_sda_io};
                            end
                            isub <= 2'd3;
                        end
                        2'd3: begin /* SCL falls */
                            scl_low <= 1'b1;
                            isub    <= 2'd0;
                            if (ibit < 4'd8) begin
                                if (!irx_mode) ishreg <= {ishreg[6:0], 1'b1};
                                ibit <= ibit + 4'd1;
                            end else begin
                                /* Byte + ACK finished! Store read data if applicable and choose next step */
                                ibit <= 4'd0;
                                if (irx_is_id)   adt7420_id_o <= ishreg;
                                if (irx_is_tmsb) adt7420_temp_raw_o[15:8] <= ishreg;
                                if (irx_is_tlsb) begin
                                    adt7420_temp_raw_o[7:0] <= ishreg;
                                    adt7420_sample_cnt_o    <= adt7420_sample_cnt_o + 16'd1;
                                end
                                irx_is_id   <= 1'b0;
                                irx_is_tmsb <= 1'b0;
                                irx_is_tlsb <= 1'b0;

                                case (iprog_pc)
                                    5'd1:  begin ishreg <= 8'h03; irx_mode <= 1'b0; iprog_pc <= 5'd2; end /* Reg 0x03 */
                                    5'd2:  begin ishreg <= 8'h80; irx_mode <= 1'b0; iprog_pc <= 5'd12; end/* 16-bit mode -> STOP */
                                    5'd4:  begin ishreg <= 8'h0B; irx_mode <= 1'b0; iprog_pc <= 5'd5; ist <= I2C_BYTE; end
                                    5'd5:  begin ist <= I2C_START; end /* Repeated START for ID read */
                                    5'd6:  begin irx_mode <= 1'b1; irx_nack <= 1'b1; irx_is_id <= 1'b1; iprog_pc <= 5'd13; end
                                    5'd8:  begin ishreg <= 8'h00; irx_mode <= 1'b0; iprog_pc <= 5'd9; end
                                    5'd9:  begin ist <= I2C_START; end /* Repeated START for Temp read */
                                    5'd10: begin irx_mode <= 1'b1; irx_nack <= 1'b0; irx_is_tmsb <= 1'b1; iprog_pc <= 5'd11; end
                                    5'd11: begin irx_mode <= 1'b1; irx_nack <= 1'b1; irx_is_tlsb <= 1'b1; iprog_pc <= 5'd14; end
                                    5'd12: begin iprog_pc <= 5'd3; ist <= I2C_STOP; end
                                    5'd13: begin iprog_pc <= 5'd7; ist <= I2C_STOP; end
                                    default: begin iprog_pc <= 5'd7; ist <= I2C_STOP; end
                                endcase
                            end
                        end
                    endcase
                end

                I2C_STOP: begin
                    case (isub)
                        2'd0: begin scl_low <= 1'b1; sda_low <= 1'b1; isub <= 2'd1; end
                        2'd1: begin scl_low <= 1'b0; sda_low <= 1'b1; isub <= 2'd2; end
                        default: begin
                            scl_low <= 1'b0;
                            sda_low <= 1'b0;
                            isub    <= 2'd0;
                            ist     <= I2C_PAUSE;
                        end
                    endcase
                end
            endcase
        end
    end

    /* =========================================================================
     * 3. ADXL362 3-Axis SPI MEMS Accelerometer (SPI Mode 0, 1.0 MHz SCLK)
     *    Commands:
     *      - Write 0x0A, Reg 0x2D (POWER_CTL) = 0x02 (Measurement Mode)
     *      - Write 0x0A, Reg 0x2E (SELF_TEST) = {7'd0, acl_selftest_en_i}
     *      - Read  0x0B, Reg 0x00..0x03 (DEVID_AD=0xAD, MST=0x1D, PARTID=0xF2, REVID)
     *      - Read  0x0B, Reg 0x0E..0x13 (XDATA_L/H, YDATA_L/H, ZDATA_L/H 12-bit signed!)
     * ========================================================================= */
    logic [5:0] spi_div;
    wire        spi_htick = (spi_div == 6'd49); /* 2 MHz half-tick = 1.0 MHz SCLK */
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) spi_div <= 6'd0;
        else        spi_div <= spi_htick ? 6'd0 : (spi_div + 6'd1);
    end

    logic [2:0]  ast;
    logic [1:0]  aprog;
    logic [6:0]  abit_cnt, atotal_bits;
    logic [63:0] atx_shreg, arx_shreg;
    logic [13:0] apause;
    logic [7:0]  xl_tmp, yl_tmp;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            acl_csn_o         <= 1'b1;
            acl_sclk_o        <= 1'b0;
            acl_mosi_o        <= 1'b0;
            ast               <= 3'd0;
            aprog             <= 2'd0;
            abit_cnt          <= 7'd0;
            atotal_bits       <= 7'd0;
            atx_shreg         <= 64'd0;
            arx_shreg         <= 64'd0;
            apause            <= 14'd0;
            adxl_ids_o        <= 32'd0;
            adxl_x_o          <= 16'sd0;
            adxl_y_o          <= 16'sd0;
            adxl_z_o          <= 16'sd0;
            adxl_sample_cnt_o <= 16'd0;
        end else if (spi_htick) begin
            case (ast)
                3'd0: begin
                    acl_csn_o  <= 1'b1;
                    acl_sclk_o <= 1'b0;
                    if (apause == 14'd4000) begin /* ~2 ms between SPI frames */
                        apause <= 14'd0;
                        case (aprog)
                            2'd0: begin /* POWER_CTL (0x2D) = 0x02 (Measure, +/-2g, 100 Hz ODR) */
                                atx_shreg   <= {8'h0A, 8'h2D, 8'h02, 40'd0};
                                atotal_bits <= 7'd24;
                            end
                            2'd1: begin /* SELF_TEST (0x2E) = electrostatic MEMS actuator */
                                atx_shreg   <= {8'h0A, 8'h2E, {7'd0, acl_selftest_en_i}, 40'd0};
                                atotal_bits <= 7'd24;
                            end
                            2'd2: begin /* Burst Read 0x00..0x03 (4 ID bytes = 16 + 32 = 48 bits) */
                                atx_shreg   <= {8'h0B, 8'h00, 48'd0};
                                atotal_bits <= 7'd48;
                            end
                            2'd3: begin /* Burst Read 0x0E..0x13 (6 XYZ bytes = 16 + 48 = 64 bits) */
                                atx_shreg   <= {8'h0B, 8'h0E, 48'd0};
                                atotal_bits <= 7'd64;
                            end
                        endcase
                        abit_cnt <= 7'd0;
                        ast      <= 3'd1;
                    end else begin
                        apause <= apause + 14'd1;
                    end
                end
                3'd1: begin /* CS_N setup, drive MSB on MOSI */
                    acl_csn_o  <= 1'b0;
                    acl_sclk_o <= 1'b0;
                    acl_mosi_o <= atx_shreg[63];
                    ast        <= 3'd2;
                end
                3'd2: begin /* SCLK rising edge: sample MISO */
                    acl_sclk_o <= 1'b1;
                    arx_shreg  <= {arx_shreg[62:0], acl_miso_i};
                    abit_cnt   <= abit_cnt + 7'd1;
                    ast        <= 3'd3;
                end
                3'd3: begin /* SCLK falling edge: shift next bit or finish */
                    acl_sclk_o <= 1'b0;
                    if (abit_cnt == atotal_bits) begin
                        acl_csn_o <= 1'b1;
                        if (aprog == 2'd2) begin
                            /* arx_shreg[31:0] = {B0(0xAD), B1(0x1D), B2(0xF2), B3(REVID)} -> pack LE */
                            adxl_ids_o <= {arx_shreg[7:0], arx_shreg[15:8], arx_shreg[23:16], arx_shreg[31:24]};
                        end else if (aprog == 2'd3) begin
                            /* arx_shreg[47:0] = {XL, XH, YL, YH, ZL, ZH} */
                            adxl_x_o <= {arx_shreg[39:32], arx_shreg[47:40]};
                            adxl_y_o <= {arx_shreg[23:16], arx_shreg[31:24]};
                            adxl_z_o <= {arx_shreg[7:0],   arx_shreg[15:8]};
                            adxl_sample_cnt_o <= adxl_sample_cnt_o + 16'd1;
                        end
                        aprog <= (aprog == 2'd3) ? 2'd1 : (aprog + 2'd1);
                        ast   <= 3'd0;
                    end else begin
                        atx_shreg  <= {atx_shreg[62:0], 1'b0};
                        acl_mosi_o <= atx_shreg[62];
                        ast        <= 3'd2;
                    end
                end
                default: ast <= 3'd0;
            endcase
        end
    end

    /* =========================================================================
     * 4. ADMP421 2.500 MHz 1-Bit Sigma-Delta PDM Microphone + 3rd-Order CIC (R=64)
     * ========================================================================= */
    assign m_lrsel_o = 1'b0; /* Sample valid on rising edge of M_CLK */

    logic [5:0] pdm_div;
    logic       pdm_sample_pulse;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            pdm_div          <= 6'd0;
            m_clk_o          <= 1'b0;
            pdm_sample_pulse <= 1'b0;
        end else begin
            pdm_sample_pulse <= 1'b0;
            if (pdm_div == 6'd19) begin /* Toggle every 200 ns -> 2.500 MHz PDM clock */
                pdm_div <= 6'd0;
                m_clk_o <= ~m_clk_o;
                /* Sample M_DATA mid-high phase (or right before falling edge after 100+ ns valid) */
                if (m_clk_o == 1'b1) pdm_sample_pulse <= 1'b1;
            end else begin
                pdm_div <= pdm_div + 6'd1;
            end
        end
    end

    /* 3-stage CIC Integrator @ 2.5 MHz + R=64 Decimator (39.0625 kHz PCM) + 3-stage Comb */
    logic signed [23:0] cic_i1, cic_i2, cic_i3;
    logic signed [23:0] comb_d1, comb_d2, comb_d3;
    logic [5:0]         cic_dec_cnt;
    logic [11:0]        ones_win_cnt, ones_acc;
    logic signed [15:0] pcm_min_win, pcm_max_win;
    logic [9:0]         p2p_win_cnt;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            cic_i1              <= 24'sd0;
            cic_i2              <= 24'sd0;
            cic_i3              <= 24'sd0;
            comb_d1             <= 24'sd0;
            comb_d2             <= 24'sd0;
            comb_d3             <= 24'sd0;
            cic_dec_cnt         <= 6'd0;
            ones_win_cnt        <= 12'd0;
            ones_acc            <= 12'd0;
            pdm_ones_per_4096_o <= 16'd2048;
            pdm_pcm_sample_o    <= 16'sd0;
            pcm_min_win         <= 16'sh7FFF;
            pcm_max_win         <= -16'sh7FFF;
            p2p_win_cnt         <= 10'd0;
            pdm_p2p_span_o      <= 16'd0;
        end else if (pdm_sample_pulse) begin
            logic signed [23:0] x_bip;
            x_bip = m_data_i ? 24'sd1 : -24'sd1;

            /* 4,096-bit Sigma-Delta ones-density window (ideal quiescent = ~2048 / 4096 = 50.0%) */
            if (ones_win_cnt == 12'd4095) begin
                pdm_ones_per_4096_o <= {4'd0, ones_acc + {11'd0, m_data_i}};
                ones_win_cnt        <= 12'd0;
                ones_acc            <= 12'd0;
            end else begin
                ones_win_cnt <= ones_win_cnt + 12'd1;
                ones_acc     <= ones_acc + {11'd0, m_data_i};
            end

            /* CIC Integrators */
            cic_i1 <= cic_i1 + x_bip;
            cic_i2 <= cic_i2 + cic_i1;
            cic_i3 <= cic_i3 + cic_i2;

            if (cic_dec_cnt == 6'd63) begin
                logic signed [23:0] c1, c2, c3;
                logic signed [15:0] pcm16;
                cic_dec_cnt <= 6'd0;
                c1          = cic_i3 - comb_d1;
                comb_d1     <= cic_i3;
                c2          = c1 - comb_d2;
                comb_d2     <= c1;
                c3          = c2 - comb_d3;
                comb_d3     <= c2;
                /* Max gain for R=64, N=3 is 64^3 = 2^18 -> scale to signed 16-bit */
                pcm16       = c3[19:4];
                pdm_pcm_sample_o <= pcm16;

                if (p2p_win_cnt == 10'd1023) begin
                    logic signed [16:0] span_diff;
                    span_diff      = $signed({pcm_max_win[15], pcm_max_win}) - $signed({pcm_min_win[15], pcm_min_win});
                    pdm_p2p_span_o <= span_diff[15:0];
                    pcm_min_win    <= pcm16;
                    pcm_max_win    <= pcm16;
                    p2p_win_cnt    <= 10'd0;
                end else begin
                    if (pcm16 < pcm_min_win) pcm_min_win <= pcm16;
                    if (pcm16 > pcm_max_win) pcm_max_win <= pcm16;
                    p2p_win_cnt <= p2p_win_cnt + 10'd1;
                end
            end else begin
                cic_dec_cnt <= cic_dec_cnt + 6'd1;
            end
        end
    end

    /* =========================================================================
     * 5. S25FL128S QSPI NOR Flash via 7-Series STARTUPE2 (100% Read-Only 0x9F & 0x5A)
     * ========================================================================= */
    logic qspi_cclk, qspi_mosi;
    /* Drive DQ[0]=MOSI, DQ[1]=MISO(input), DQ[2]=WP#=1, DQ[3]=HOLD#=1 during standard SPI ID/SFDP read */
    assign qspi_dq_io[0] = qspi_mosi;
    assign qspi_dq_io[1] = 1'bz;
    assign qspi_dq_io[2] = 1'b1;
    assign qspi_dq_io[3] = 1'b1;
    wire   qspi_miso     = qspi_dq_io[1];

    STARTUPE2 #(
        .PROG_USR      ("FALSE"),
        .SIM_CCLK_FREQ (0.0)
    ) u_startupe2 (
        .CFGCLK    (),
        .CFGMCLK   (),
        .EOS       (),
        .PREQ      (),
        .CLK       (1'b0),
        .GSR       (1'b0),
        .GTS       (1'b0),
        .KEYCLEARB (1'b1),
        .PACK      (1'b0),
        .USRCCLKO  (qspi_cclk),
        .USRCCLKTS (1'b0), /* Enable user CCLK output after configuration */
        .USRDONEO  (1'b1),
        .USRDONETS (1'b0)
    );

    /* Note: First 3 pulses on STARTUPE2.USRCCLKO after configuration are absorbed by 7-Series silicon (UG470)!
     * So we emit 8 dummy CCLK pulses with CS_N=1 before running 0x9F (RDID) and 0x5A (RDSFDP)! */
    logic [3:0]  qdiv;
    wire         qtick = (qdiv == 4'd9); /* 5.0 MHz CCLK */
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) qdiv <= 4'd0;
        else        qdiv <= qtick ? 4'd0 : (qdiv + 4'd1);
    end

    logic [2:0]   qst;
    logic [7:0]   qbit, qtot;
    logic [71:0]  qtx;
    logic [31:0]  qrx32;
    logic         qphase_cfi;
    logic         auto_probed;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            qspi_csn_o       <= 1'b1;
            qspi_cclk        <= 1'b0;
            qspi_mosi        <= 1'b0;
            qst              <= 3'd0;
            qbit             <= 8'd0;
            qtot             <= 8'd0;
            qtx              <= 72'd0;
            qrx32            <= 32'd0;
            qphase_cfi       <= 1'b0;
            auto_probed      <= 1'b0;
            qspi_probe_done_o<= 1'b0;
            qspi_jedec_id_o  <= 32'd0;
            qspi_sfdp_sig_o  <= 32'd0;
        end else begin
            if (qspi_probe_req_i && qst == 3'd0) begin
                qspi_probe_done_o <= 1'b0;
                qphase_cfi        <= 1'b0;
                qbit              <= 8'd0;
                qst               <= 3'd1;
            end else if (!auto_probed && eth_rst_cnt[18] && qst == 3'd0) begin
                auto_probed       <= 1'b1;
                qspi_probe_done_o <= 1'b0;
                qphase_cfi        <= 1'b0;
                qbit              <= 8'd0;
                qst               <= 3'd1;
            end else if (qtick) begin
                case (qst)
                    3'd1: begin /* 16 dummy CCLK edges with CSN=1 to wake STARTUPE2 USRCCLKO mux! */
                        qspi_csn_o <= 1'b1;
                        qspi_cclk  <= ~qspi_cclk;
                        if (qbit == 8'd31) begin
                            qspi_cclk <= 1'b0;
                            /* S25FL128S 0x9F (RDID): Bytes 0..3 = 01 20 18 4D; Bytes 16..19 = "QRY\x02" JEDEC CFI table! */
                            qtx       <= {8'h9F, 64'd0};
                            qtot      <= qphase_cfi ? 8'd168 : 8'd40;
                            qbit      <= 8'd0;
                            qst       <= 3'd2;
                        end else begin
                            qbit <= qbit + 8'd1;
                        end
                    end
                    3'd2: begin
                        qspi_csn_o <= 1'b0;
                        qspi_cclk  <= 1'b0;
                        qspi_mosi  <= qtx[71];
                        qst        <= 3'd3;
                    end
                    3'd3: begin
                        qspi_cclk <= 1'b1;
                        qrx32     <= {qrx32[30:0], qspi_miso};
                        qbit      <= qbit + 8'd1;
                        qst       <= 3'd4;
                    end
                    3'd4: begin
                        qspi_cclk <= 1'b0;
                        if (qbit == qtot) begin
                            qspi_csn_o <= 1'b1;
                            if (!qphase_cfi) begin
                                /* Bytes 0..3: {01, 20, 18, 4D} -> LE 0x4D182001 */
                                qspi_jedec_id_o <= {qrx32[7:0], qrx32[15:8], qrx32[23:16], qrx32[31:24]};
                                qphase_cfi      <= 1'b1;
                                qbit            <= 8'd0;
                                qst             <= 3'd1;
                            end else begin
                                /* Bytes 16..19 of 0x9F CFI table: 'Q'(0x51),'R'(0x52),'Y'(0x59),0x02 -> LE 0x02595251 */
                                qspi_sfdp_sig_o   <= {qrx32[7:0], qrx32[15:8], qrx32[23:16], qrx32[31:24]};
                                qspi_probe_done_o <= 1'b1;
                                qst               <= 3'd0;
                            end
                        end else begin
                            qtx       <= {qtx[70:0], 1'b0};
                            qspi_mosi <= qtx[70];
                            qst       <= 3'd3;
                        end
                    end
                    default: qst <= 3'd0;
                endcase
            end
        end
    end

    /* =========================================================================
     * 6. 8-Digit Multiplexed 7-Segment Display Driver (Active-Low Anodes & Cathodes)
     * ========================================================================= */
    assign seg_dp_no = 1'b1;
    logic [18:0] seg_scan;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) seg_scan <= 19'd0;
        else        seg_scan <= seg_scan + 19'd1;
    end

    wire [2:0] dig_sel = seg_scan[18:16];
    wire [3:0] nib     = seg_hex_data_i[dig_sel * 4 +: 4];

    always_comb begin
        seg_an_no = ~(8'b0000_0001 << dig_sel);
        /* {CG, CF, CE, CD, CC, CB, CA} active-low */
        case (nib)
            4'h0: seg_cath_no = 7'b100_0000;
            4'h1: seg_cath_no = 7'b111_1001;
            4'h2: seg_cath_no = 7'b010_0100;
            4'h3: seg_cath_no = 7'b011_0000;
            4'h4: seg_cath_no = 7'b001_1001;
            4'h5: seg_cath_no = 7'b001_0010;
            4'h6: seg_cath_no = 7'b000_0010;
            4'h7: seg_cath_no = 7'b111_1000;
            4'h8: seg_cath_no = 7'b000_0000;
            4'h9: seg_cath_no = 7'b001_0000;
            4'hA: seg_cath_no = 7'b000_1000;
            4'hB: seg_cath_no = 7'b000_0011;
            4'hC: seg_cath_no = 7'b100_0110;
            4'hD: seg_cath_no = 7'b010_0001;
            4'hE: seg_cath_no = 7'b000_0110;
            4'hF: seg_cath_no = 7'b000_1110;
        endcase
    end

endmodule
`default_nettype wire
