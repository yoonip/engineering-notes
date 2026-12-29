`timescale 1ns / 1ps
`default_nettype none

/*
 * Top-Level 28nm Artix-7 (XC7A100T-1CSG324C) Sub-Cycle Physical Silicon, DDR2 PHY Eye/Rowhammer,
 * Custom JTAG BSCANE2 DTM, ISO-26262 ICAPE2/TMR SEU, & 5-Chip Board SLT SoC
 *
 * Unified 32-Bit Internal MMIO Register Map (Accessible via BOTH 921,600 bps UART & JTAG BSCANE2):
 *   0x0000 [RO] :ARCH_MAGIC         = 32'h4E58_3741 ("NX7A")
 *   0x0004 [RO] :ARCH_VERSION       = 32'h0002_0001 (v2.1 Full 3-Track Silicon Suite)
 *   0x0008 [RO] :UPTIME_CYCLES      = 100 MHz free-running cycle counter
 *   0x000C [RO] :SYS_STATUS         = {12'd0, qspi_done, ddr2_init_done, idelay_rdy, dna_done, mmcm_locked, 15'd0}
 *   0x0010 [RO] :DIE_DNA_LO         = Unique 57-bit eFUSE Wafer/Die DNA [31:0]
 *   0x0014 [RO] :DIE_DNA_HI         = Unique 57-bit eFUSE Wafer/Die DNA [56:32]
 *   0x0018 [RO] :XADC_TEMP_VCCINT   = {xadc_vccint_raw[15:0], xadc_temp_raw[15:0]}
 *   0x001C [RO] :XADC_AUX_BRAM      = {xadc_vccbram_raw[15:0], xadc_vccaux_raw[15:0]}
 *   0x0020 [RW] :XADC_PEAKS         = [RO] {camp_vccint_max[15:0], camp_vccint_min[15:0]}; Write 1 clears peaks
 *   0x0024 [RO] :XADC_TEMP_MAX_CNT  = {camp_temp_max[15:0], xadc_sample_cnt[15:0]}
 *   0x0028 [RW] :SCRATCH_REG        = 32-bit RW scratchpad (for UART/JTAG dual-master coherence & kshim test)
 *   0x002C [RW] :BOARD_UI_CTRL      = [15:0]=LED override/stage, [31]=use manual 7-seg value (0x0030)
 *   0x0030 [RW] :SEG_HEX_MANUAL     = 32-bit 8-digit hex value when BOARD_UI_CTRL[31]==1
 *
 *   --- Track 1B: MMCM 14.881-ps Phase Shmoo & 8-Bank di/dt Power-Virus (0x0100) ---
 *   0x0100 [RW] :PS_CTRL_STATUS     = Write: [15:0]=signed target step, [16]=goto_req, [17]=step_req, [18]=inc
 *                                     Read : [15:0]=signed cur_step, [16]=ps_busy
 *   0x0104 [RW] :PV_BANK_CTRL       = [7:0] 8-bank Power-Virus enable mask (0x00..0xFF)
 *   0x0108 [RW] :CANARY_CTRL        = Write: [23:0]=trials, [25:24]=path_sel(0..3), [31]=run_req
 *                                     Read : [23:0]=err_cnt, [25:24]=path_sel, [31]=canary_done
 *   0x010C [RO] :CANARY_LAST_XOR    = 32-bit bitmask of failing critical-path output bits
 *
 *   --- Track 1C: 128-Tap CARRY4 Picosecond TDC, 5-Region Spatial RO & FDRE Metastability (0x0200) ---
 *   0x0200 [RW] :TDC_CTRL_STATUS    = Write [31]=sample_req; Read: [31]=done, [23:16]=edge_tap, [15:0]=ones_sum64
 *   0x0204..10  :TDC_RAW_WORD0..3   = 128-bit raw CARRY4 thermometer wavefront snapshot
 *   0x0214 [RW] :RO_CTRL_STATUS     = Write: [2:0]=region(0..4), [31]=meas_req; Read: [31]=ro_done, [2:0]=region
 *   0x0218 [RO] :RO_EDGES_10MS      = Exact RO cycles in 10.000 ms (1,000,000 clk_100m cycles -> Hz = val * 100)
 *   0x021C [RW] :META_CTRL          = Write: [23:0]=window_cycles, [31]=run_req; Read: [31]=meta_done, [23:0]=disagree_cnt
 *   0x0220 [RO] :META_ONES_CNT      = P(Q==1) settled ones count across `window_cycles`
 *
 *   --- Track 2: Direct-Silicon DDR2-400 (78.125 ps IDELAYE2) Eye, Retention & Rowhammer (0x0400) ---
 *   0x0400 [RW] :DDR2_PHY_CTRL      = [4:0]=idelay_tap(0..31), [7]=load_tap_req, [10:8]=read_ui_sel(0..7),
 *                                     [15]=refresh_disable, [30]=idelay_rdy(RO), [31]=init_done(RO)
 *   0x0404 [RW] :DDR2_ADDR_PAT      = [12:0]=target_row, [15:13]=target_bank, [31:16]=pattern16
 *   0x0408 [RW] :DDR2_OP_CTRL       = Write: [23:0]=burst_or_hammer_cnt, [25:24]=op_mode(0=Eye,1=WrRow,2=RdRow,3=Hammer), [31]=start
 *                                     Read : [31]=op_done, [25:24]=op_mode
 *   0x040C [RO] :DDR2_TOTAL_ERRS    = Total bit errors across transaction
 *   0x0410 [RO] :DDR2_LAST_RD_LO    = {W1[15:0], W0[15:0]}
 *   0x0414 [RO] :DDR2_LAST_RD_HI    = {W3[15:0], W2[15:0]}
 *   0x0418 [RO] :DDR2_REFRESH_CNT   = Executed AUTO REFRESH commands counter
 *   0x0420..3C  :DDR2_LANE_ERR0..7  = 8 registers packing 16x 16-bit per-lane DQ[15:0] bit error counters!
 *
 *   --- Track 3A: Custom JTAG BSCANE2, Trace LA & ISO-26262 ICAPE2/FRAME_ECCE2/TMR (0x0500) ---
 *   0x0500 [RW] :ICAP_CTRL          = Write: [1:0]=mode(0=ID/STAT,1=WBSTAR,2=FDRO_ECC), [31]=req; Read: [31]=done, [15:0]=jtag_cnt
 *   0x0504 [RW] :ICAP_WBSTAR_WDATA  = 32-bit pattern to write into configuration WBSTAR via ICAPE2
 *   0x0508 [RO] :ICAP_IDCODE        = In-fabric ICAPE2 readback of Device IDCODE (0x13631093)
 *   0x050C [RO] :ICAP_STAT          = In-fabric ICAPE2 readback of Configuration STAT register
 *   0x0510 [RO] :ICAP_WBSTAR_RB     = In-fabric ICAPE2 readback of WBSTAR register
 *   0x0514 [RO] :ICAP_FRAME_WORD    = Sampled configuration SRAM word during FDRO readback
 *   0x0518 [RO] :FECC_STATUS        = {crc_err, ecc_err, ecc_single, last_syndrome[12:0], syndrome_valid_cnt[15:0]}
 *   0x051C [RO] :FECC_LAST_FAR      = {6'd0, fecc_last_far[25:0]}
 *   0x0520 [RW] :TMR_INJECT_CTRL    = Write: [2:0]=lane_mask, [8]=clear_stats, [31]=inject_req
 *                                     Read : [31]=golden_match_ok, [15:0]=last_heal_cycles
 *   0x0524 [RW] :TMR_FLIP_MASK      = 32-bit SEU/MBU bit-flip mask
 *   0x0528 [RO] :TMR_SEU_HEALED     = Cumulative 1-lane SEU faults healed in 1 cycle (10.0 ns) with 0 output error
 *   0x052C [RO] :TMR_MBU_ALARMS     = Cumulative >=2-lane MBU uncorrectable fault alarms detected & checkpointed
 *
 *   --- Track 3B: Zero-Wire On-Board 5-Chip SLT (0x0600) & 256x64 Trace Buffer (0x0800) ---
 *   0x0600 [RW] :MDIO_CTRL          = Write: [15:0]=wdata, [20:16]=reg, [25:21]=phy, [30]=we, [31]=req
 *                                     Read : [31]=mdio_done, [15:0]=mdio_rdata
 *   0x0604 [RW] :ETH_RMII_CTRL      = Write: [15:0]=pkt_cnt, [24]=inject_bad_fcs, [31]=burst_req
 *                                     Read : [31]=burst_done, [15:0]=tx_done_cnt
 *   0x0608 [RO] :ETH_RMII_COUNTS    = {rx_fcs_err_cnt[15:0], rx_ok_cnt[15:0]}
 *   0x060C [RO] :ETH_LAST_RESIDUE   = Last RX CRC-32 residue (good IEEE 802.3 = 0xDEBB20E3)
 *   0x0610 [RO] :ADT7420_THERMAL    = {adt_sample_cnt[7:0], adt7420_id[7:0], adt7420_temp_raw[15:0]}
 *   0x0614 [RW] :ADXL362_CTRL_IDS   = Write [0]=selftest_en; Read [31:0]={revid, partid(0xF2), mst(0x1D), ad(0xAD)}
 *   0x0618 [RO] :ADXL362_XY         = {adxl_y[15:0], adxl_x[15:0]}
 *   0x061C [RO] :ADXL362_Z_CNT      = {adxl_sample_cnt[15:0], adxl_z[15:0]}
 *   0x0620 [RO] :ADMP421_PDM        = {pdm_ones_per_4096[15:0], pdm_pcm_sample[15:0]}
 *   0x0624 [RO] :ADMP421_P2P        = {16'd0, pdm_p2p_span[15:0]}
 *   0x0628 [RW] :QSPI_CTRL_JEDEC    = Write [31]=probe_req; Read [31:0]=qspi_jedec_id
 *   0x062C [RO] :QSPI_SFDP_SIG      = 32'h5044_4653 ("SFDP")
 *   0x0800 [RW] :TRACE_PTR_TOTAL    = Write [7:0]=rd_idx; Read {trace_wr_total[15:0], 8'd0, rd_idx[7:0]}
 *   0x0804 [RO] :TRACE_WORD_LO      = Trace BRAM[rd_idx][31:0]
 *   0x0808 [RO] :TRACE_WORD_HI      = Trace BRAM[rd_idx][63:32]
 */
module nexys4ddr_psv_top (
    input  wire        CLK100MHZ,
    input  wire        CPU_RESETN,

    /* FT2232HQ High-Speed UART (921,600 bps) */
    input  wire        UART_TXD_IN,   /* PC -> FPGA */
    output wire        UART_RXD_OUT,  /* FPGA -> PC */

    /* External 128 MiB Micron MT47H64M16HR-25E DDR2 DRAM (Bank 34) */
    output wire        ddr2_ck_p,
    output wire        ddr2_ck_n,
    output wire        ddr2_cke,
    output wire        ddr2_cs_n,
    output wire        ddr2_ras_n,
    output wire        ddr2_cas_n,
    output wire        ddr2_we_n,
    output wire [2:0]  ddr2_ba,
    output wire [12:0] ddr2_addr,
    output wire        ddr2_odt,
    output wire [1:0]  ddr2_dm,
    inout  wire [1:0]  ddr2_dqs_p,
    inout  wire [1:0]  ddr2_dqs_n,
    inout  wire [15:0] ddr2_dq,

    /* LAN8720A 100BASE-TX RMII Ethernet PHY */
    output wire        ETH_MDC,
    inout  wire        ETH_MDIO,
    output wire        ETH_RSTN,
    input  wire        ETH_CRSDV,
    input  wire        ETH_RXERR,
    input  wire [1:0]  ETH_RXD,
    output wire        ETH_TXEN,
    output wire [1:0]  ETH_TXD,
    output wire        ETH_REFCLK,

    /* ADT7420 I2C Thermal Sensor */
    inout  wire        TMP_SCL,
    inout  wire        TMP_SDA,

    /* ADXL362 SPI 3-Axis MEMS Accelerometer */
    output wire        ACL_SCLK,
    output wire        ACL_MOSI,
    input  wire        ACL_MISO,
    output wire        ACL_CSN,

    /* ADMP421 MEMS PDM Microphone */
    output wire        M_CLK,
    input  wire        M_DATA,
    output wire        M_LRSEL,

    /* S25FL128S QSPI NOR Flash */
    output wire        QSPI_CSN,
    inout  wire [3:0]  QSPI_DQ,

    /* Board Visual Telemetry */
    output wire [15:0] LED,
    output wire        LED16_B,
    output wire        LED16_G,
    output wire        LED17_G,
    output wire        LED17_R,
    output wire [7:0]  AN,
    output wire        CA, CB, CC, CD, CE, CF, CG, DP
);

    /* --- 1. Clocking, MMCM Dynamic Fine Phase Shift & Power-Virus --- */
    wire clk_in_ibuf;
    IBUF u_ibuf_clk100 (.I(CLK100MHZ), .O(clk_in_ibuf));

    wire clk_200m, clk_200m_90, clk_capt_ps, clk_100m, clk_50m_eth, mmcm_locked;

    /* Clean synchronized system reset after MMCM lock */
    logic [3:0] rst_sync_sr = 4'b0000;
    always_ff @(posedge clk_100m or negedge CPU_RESETN) begin
        if (!CPU_RESETN)      rst_sync_sr <= 4'b0000;
        else if (!mmcm_locked) rst_sync_sr <= 4'b0000;
        else                  rst_sync_sr <= {rst_sync_sr[2:0], 1'b1};
    end
    wire sys_rst_n = rst_sync_sr[3];

    /* Control signals driven by MMIO register file */
    logic        ps_step_req, ps_inc_ndec, ps_goto_req;
    logic signed [15:0] ps_target_step, ps_cur_step;
    wire         ps_busy;

    logic        canary_run_req;
    logic [1:0]  canary_path_sel;
    logic [23:0] canary_trials;
    wire         canary_done;
    wire  [23:0] canary_err_cnt;
    wire  [31:0] canary_last_xor;

    logic [7:0]  pv_bank_en;
    wire         pv_guard;

    mmcm_ps_shmoo_and_power_virus u_mmcm_shmoo_pv (
        .clk_in_100m         (clk_in_ibuf),
        .ext_rst_n           (CPU_RESETN),
        .clk_200m_o          (clk_200m),
        .clk_200m_90_o       (clk_200m_90),
        .clk_capt_ps_o       (clk_capt_ps),
        .clk_100m_sys_o      (clk_100m),
        .clk_50m_eth_o       (clk_50m_eth),
        .mmcm_locked_o       (mmcm_locked),
        .ps_step_req_i       (ps_step_req),
        .ps_inc_ndec_i       (ps_inc_ndec),
        .ps_goto_req_i       (ps_goto_req),
        .ps_target_step_i    (ps_target_step),
        .ps_cur_step_o       (ps_cur_step),
        .ps_busy_o           (ps_busy),
        .canary_run_req_i    (canary_run_req),
        .canary_path_sel_i   (canary_path_sel),
        .canary_trials_i     (canary_trials),
        .canary_done_o       (canary_done),
        .canary_err_cnt_o    (canary_err_cnt),
        .canary_last_xor_o   (canary_last_xor),
        .pv_bank_en_i        (pv_bank_en),
        .pv_activity_guard_o (pv_guard)
    );

    /* --- 2. Die DNA & XADC Droop Monitor --- */
    logic        xadc_clear_peaks;
    wire         dna_done;
    wire  [63:0] dna_value;
    wire  [15:0] xadc_temp_raw, xadc_vccint_raw, xadc_vccaux_raw, xadc_vccbram_raw;
    wire  [15:0] camp_vccint_min, camp_vccint_max, camp_temp_max;
    wire  [31:0] xadc_sample_cnt;

    die_dna_and_xadc_mon u_dna_xadc (
        .clk_100m          (clk_100m),
        .rst_n             (sys_rst_n),
        .clear_peaks_i     (xadc_clear_peaks),
        .dna_done_o        (dna_done),
        .dna_value_o       (dna_value),
        .xadc_temp_raw_o   (xadc_temp_raw),
        .xadc_vccint_raw_o (xadc_vccint_raw),
        .xadc_vccaux_raw_o (xadc_vccaux_raw),
        .xadc_vccbram_raw_o(xadc_vccbram_raw),
        .camp_vccint_min_o (camp_vccint_min),
        .camp_vccint_max_o (camp_vccint_max),
        .camp_temp_max_o   (camp_temp_max),
        .xadc_sample_cnt_o (xadc_sample_cnt)
    );

    /* --- 3. 128-Tap CARRY4 TDC, 5-Region Spatial RO Mesh & FDRE Metastability --- */
    logic         tdc_sample_req;
    wire          tdc_done;
    wire  [15:0]  tdc_ones_sum64;
    wire  [7:0]   tdc_last_edge_tap;
    wire  [127:0] tdc_raw_128b;

    logic         ro_meas_req;
    logic [2:0]   ro_region_sel;
    wire          ro_done;
    wire  [31:0]  ro_edges_10ms;

    logic         meta_run_req;
    logic [23:0]  meta_window_cyc;
    wire          meta_done;
    wire  [23:0]  meta_disagree_cnt, meta_ones_cnt;

    carry4_tdc_ro_metastability u_tdc_ro_meta (
        .clk_100m            (clk_100m),
        .clk_200m_launch     (clk_200m),
        .clk_capt_ps         (clk_capt_ps),
        .rst_n               (sys_rst_n),
        .tdc_sample_req_i    (tdc_sample_req),
        .tdc_done_o          (tdc_done),
        .tdc_ones_sum64_o    (tdc_ones_sum64),
        .tdc_last_edge_tap_o (tdc_last_edge_tap),
        .tdc_raw_128b_o      (tdc_raw_128b),
        .ro_meas_req_i       (ro_meas_req),
        .ro_region_sel_i     (ro_region_sel),
        .ro_done_o           (ro_done),
        .ro_edges_10ms_o     (ro_edges_10ms),
        .meta_run_req_i      (meta_run_req),
        .meta_window_cyc_i   (meta_window_cyc),
        .meta_done_o         (meta_done),
        .meta_disagree_cnt_o (meta_disagree_cnt),
        .meta_ones_cnt_o     (meta_ones_cnt)
    );

    /* --- 4. Direct-Silicon DDR2-400 (78.125 ps IDELAYE2) PHY Eye, Retention & Rowhammer --- */
    wire         idelayctrl_rdy, ddr2_init_done, ddr2_op_done;
    logic        ddr2_refresh_disable, ddr2_idelay_load_req, ddr2_op_start_req;
    logic [4:0]  ddr2_idelay_tap;
    logic [2:0]  ddr2_read_ui_sel, ddr2_target_bank;
    logic [1:0]  ddr2_op_mode;
    logic [12:0] ddr2_target_row;
    logic [15:0] ddr2_pattern, ddr2_burst_cnt;
    logic [23:0] ddr2_hammer_cnt;
    wire  [31:0] ddr2_total_errs, ddr2_refresh_cnt;
    wire  [15:0] ddr2_lane_err [0:15];
    wire  [63:0] ddr2_last_rd_burst;

    ddr2_direct_phy_characterizer u_ddr2_phy (
        .clk_100m           (clk_100m),
        .clk_200m           (clk_200m),
        .clk_200m_90        (clk_200m_90),
        .rst_n              (sys_rst_n),
        .ddr2_ck_p          (ddr2_ck_p),
        .ddr2_ck_n          (ddr2_ck_n),
        .ddr2_cke           (ddr2_cke),
        .ddr2_cs_n          (ddr2_cs_n),
        .ddr2_ras_n         (ddr2_ras_n),
        .ddr2_cas_n         (ddr2_cas_n),
        .ddr2_we_n          (ddr2_we_n),
        .ddr2_ba            (ddr2_ba),
        .ddr2_addr          (ddr2_addr),
        .ddr2_odt           (ddr2_odt),
        .ddr2_dm            (ddr2_dm),
        .ddr2_dqs_p         (ddr2_dqs_p),
        .ddr2_dqs_n         (ddr2_dqs_n),
        .ddr2_dq            (ddr2_dq),
        .idelayctrl_rdy_o   (idelayctrl_rdy),
        .init_done_o        (ddr2_init_done),
        .refresh_disable_i  (ddr2_refresh_disable),
        .idelay_tap_i       (ddr2_idelay_tap),
        .idelay_load_req_i  (ddr2_idelay_load_req),
        .read_ui_sel_i      (ddr2_read_ui_sel),
        .op_start_req_i     (ddr2_op_start_req),
        .op_mode_i          (ddr2_op_mode),
        .target_bank_i      (ddr2_target_bank),
        .target_row_i       (ddr2_target_row),
        .pattern_i          (ddr2_pattern),
        .burst_cnt_i        (ddr2_burst_cnt),
        .hammer_cnt_i       (ddr2_hammer_cnt),
        .op_done_o          (ddr2_op_done),
        .total_bit_errors_o (ddr2_total_errs),
        .lane_err_cnt_o     (ddr2_lane_err),
        .last_read_burst_o  (ddr2_last_rd_burst),
        .refresh_exec_cnt_o (ddr2_refresh_cnt)
    );

    /* --- 5. Custom JTAG BSCANE2 DTM, Trace LA & ISO-26262 ICAPE2 / FRAME_ECCE2 / TMR --- */
    wire         jtag_req_valid, jtag_req_we, jtag_rsp_done;
    wire  [15:0] jtag_req_addr, jtag_access_cnt;
    wire  [31:0] jtag_req_wdata, jtag_rsp_rdata;

    wire         bus_req, bus_we;
    wire  [15:0] bus_addr;
    wire  [31:0] bus_wdata;
    logic [31:0] bus_rdata;
    logic        bus_ack;
    wire  [31:0] uptime_cycles;
    wire  [15:0] rx_frames_ok, rx_crc_err;

    logic [7:0]  trace_rd_idx;
    wire  [63:0] trace_rd_word;
    wire  [15:0] trace_wr_total;

    bscan_jtag_dtm_and_trace u_bscan_trace (
        .clk_100m            (clk_100m),
        .rst_n               (sys_rst_n),
        .jtag_req_valid_o    (jtag_req_valid),
        .jtag_req_we_o       (jtag_req_we),
        .jtag_req_addr_o     (jtag_req_addr),
        .jtag_req_wdata_o    (jtag_req_wdata),
        .jtag_rsp_done_i     (jtag_rsp_done),
        .jtag_rsp_rdata_i    (jtag_rsp_rdata),
        .jtag_access_cnt_o   (jtag_access_cnt),
        .trace_sample_trig_i (bus_req && bus_we),
        .trace_event_word_i  ({uptime_cycles[15:0], xadc_vccint_raw[15:4], ps_cur_step[11:0], pv_bank_en, bus_addr}),
        .trace_rd_idx_i      (trace_rd_idx),
        .trace_rd_word_o     (trace_rd_word),
        .trace_wr_total_o    (trace_wr_total)
    );

    logic        icap_op_req, tmr_inject_req, tmr_clear_stats;
    logic [1:0]  icap_op_mode;
    logic [31:0] icap_wbstar_wdata, tmr_flip_mask;
    logic [2:0]  tmr_lane_mask;
    wire         icap_done, fecc_crc_err, fecc_ecc_err, fecc_ecc_single, tmr_golden_match;
    wire  [31:0] icap_idcode, icap_stat, icap_wbstar_rb, icap_frame_sample;
    wire  [15:0] fecc_syn_cnt, tmr_last_heal_cyc;
    wire  [12:0] fecc_last_syn;
    wire  [25:0] fecc_last_far;
    wire  [31:0] tmr_voted_state, tmr_seu_healed_cnt, tmr_mbu_alarm_cnt;

    icap_seu_ecc_and_tmr u_icap_tmr (
        .clk_100m                  (clk_100m),
        .clk_icap_50m              (clk_50m_eth),
        .rst_n                     (sys_rst_n),
        .icap_op_req_i             (icap_op_req),
        .icap_op_mode_i            (icap_op_mode),
        .icap_wbstar_wdata_i       (icap_wbstar_wdata),
        .icap_done_o               (icap_done),
        .icap_idcode_o             (icap_idcode),
        .icap_stat_o               (icap_stat),
        .icap_wbstar_rb_o          (icap_wbstar_rb),
        .icap_frame_sample_o       (icap_frame_sample),
        .fecc_syndrome_valid_cnt_o (fecc_syn_cnt),
        .fecc_last_syndrome_o      (fecc_last_syn),
        .fecc_last_far_o           (fecc_last_far),
        .fecc_crc_err_latched_o    (fecc_crc_err),
        .fecc_ecc_err_latched_o    (fecc_ecc_err),
        .fecc_ecc_single_latched_o (fecc_ecc_single),
        .tmr_inject_req_i          (tmr_inject_req),
        .tmr_lane_mask_i           (tmr_lane_mask),
        .tmr_flip_mask_i           (tmr_flip_mask),
        .tmr_clear_stats_i         (tmr_clear_stats),
        .tmr_voted_state_o         (tmr_voted_state),
        .tmr_golden_match_o        (tmr_golden_match),
        .tmr_seu_healed_cnt_o      (tmr_seu_healed_cnt),
        .tmr_mbu_alarm_cnt_o       (tmr_mbu_alarm_cnt),
        .tmr_last_heal_cycles_o    (tmr_last_heal_cyc)
    );

    /* --- 6. Zero-Wire On-Board 5-Chip Peripheral SLT & Display --- */
    logic        mdio_req, mdio_we, eth_burst_req, eth_inject_bad_fcs, acl_selftest_en, qspi_probe_req;
    logic [4:0]  mdio_phy_addr, mdio_reg_addr;
    logic [15:0] mdio_wdata, eth_pkt_cnt;
    wire         mdio_done, eth_burst_done, qspi_probe_done;
    wire  [15:0] mdio_rdata, eth_tx_done_cnt, eth_rx_ok_cnt, eth_rx_fcs_err_cnt;
    wire  [31:0] eth_last_rx_fcs, adxl_ids, qspi_jedec_id, qspi_sfdp_sig;
    wire  [7:0]  adt7420_id;
    wire  [15:0] adt7420_temp_raw, adt7420_sample_cnt, adxl_sample_cnt, pdm_ones_4096, pdm_p2p_span;
    wire  signed [15:0] adxl_x, adxl_y, adxl_z, pdm_pcm_sample;

    logic [31:0] scratch_reg, board_ui_ctrl, seg_hex_manual;
    wire  [31:0] seg_display_val = board_ui_ctrl[31] ? seg_hex_manual
                                 : {xadc_temp_raw[15:4], 4'hC, xadc_vccint_raw[15:4], board_ui_ctrl[3:0]};
    wire  [6:0]  seg_cath_w;
    assign {CG, CF, CE, CD, CC, CB, CA} = seg_cath_w;

    onboard_multichip_slt u_multichip (
        .clk_100m             (clk_100m),
        .clk_50m_eth          (clk_50m_eth),
        .rst_n                (sys_rst_n),
        .eth_mdc_o            (ETH_MDC),
        .eth_mdio_io          (ETH_MDIO),
        .eth_rstn_o           (ETH_RSTN),
        .eth_crsdv_i          (ETH_CRSDV),
        .eth_rxerr_i          (ETH_RXERR),
        .eth_rxd_i            (ETH_RXD),
        .eth_txen_o           (ETH_TXEN),
        .eth_txd_o            (ETH_TXD),
        .eth_refclk_o         (ETH_REFCLK),
        .mdio_req_i           (mdio_req),
        .mdio_we_i            (mdio_we),
        .mdio_phy_addr_i      (mdio_phy_addr),
        .mdio_reg_addr_i      (mdio_reg_addr),
        .mdio_wdata_i         (mdio_wdata),
        .mdio_done_o          (mdio_done),
        .mdio_rdata_o         (mdio_rdata),
        .eth_burst_req_i      (eth_burst_req),
        .eth_pkt_cnt_i        (eth_pkt_cnt),
        .eth_inject_bad_fcs_i (eth_inject_bad_fcs),
        .eth_burst_done_o     (eth_burst_done),
        .eth_tx_done_cnt_o    (eth_tx_done_cnt),
        .eth_rx_ok_cnt_o      (eth_rx_ok_cnt),
        .eth_rx_fcs_err_cnt_o (eth_rx_fcs_err_cnt),
        .eth_last_rx_fcs_o    (eth_last_rx_fcs),
        .tmp_scl_io           (TMP_SCL),
        .tmp_sda_io           (TMP_SDA),
        .adt7420_id_o         (adt7420_id),
        .adt7420_temp_raw_o   (adt7420_temp_raw),
        .adt7420_sample_cnt_o (adt7420_sample_cnt),
        .acl_sclk_o           (ACL_SCLK),
        .acl_mosi_o           (ACL_MOSI),
        .acl_miso_i           (ACL_MISO),
        .acl_csn_o            (ACL_CSN),
        .acl_selftest_en_i    (acl_selftest_en),
        .adxl_ids_o           (adxl_ids),
        .adxl_x_o             (adxl_x),
        .adxl_y_o             (adxl_y),
        .adxl_z_o             (adxl_z),
        .adxl_sample_cnt_o    (adxl_sample_cnt),
        .m_clk_o              (M_CLK),
        .m_data_i             (M_DATA),
        .m_lrsel_o            (M_LRSEL),
        .pdm_pcm_sample_o     (pdm_pcm_sample),
        .pdm_ones_per_4096_o  (pdm_ones_4096),
        .pdm_p2p_span_o       (pdm_p2p_span),
        .qspi_csn_o           (QSPI_CSN),
        .qspi_dq_io           (QSPI_DQ),
        .qspi_probe_req_i     (qspi_probe_req),
        .qspi_probe_done_o    (qspi_probe_done),
        .qspi_jedec_id_o      (qspi_jedec_id),
        .qspi_sfdp_sig_o      (qspi_sfdp_sig),
        .seg_hex_data_i       (seg_display_val),
        .seg_an_no            (AN),
        .seg_cath_no          (seg_cath_w),
        .seg_dp_no            (DP)
    );

    /* --- 7. Dual-Master UART + JTAG MMIO Bridge --- */
    uart_crc16_mmio_bridge #(
        .CLK_HZ  (100_000_000),
        .BAUD_HZ (921_600)
    ) u_mmio_bridge (
        .clk              (clk_100m),
        .rst_n            (sys_rst_n),
        .uart_rx_i        (UART_TXD_IN),
        .uart_tx_o        (UART_RXD_OUT),
        .jtag_req_valid_i (jtag_req_valid),
        .jtag_req_we_i    (jtag_req_we),
        .jtag_req_addr_i  (jtag_req_addr),
        .jtag_req_wdata_i (jtag_req_wdata),
        .jtag_rsp_done_o  (jtag_rsp_done),
        .jtag_rsp_rdata_o (jtag_rsp_rdata),
        .bus_req_o        (bus_req),
        .bus_we_o         (bus_we),
        .bus_addr_o       (bus_addr),
        .bus_wdata_o      (bus_wdata),
        .bus_rdata_i      (bus_rdata),
        .bus_ack_i        (bus_ack),
        .uptime_cycles_o  (uptime_cycles),
        .rx_frames_ok_o   (rx_frames_ok),
        .rx_crc_err_o     (rx_crc_err)
    );

    /* Board LEDs: show live hardware lock/init health + Power-Virus banks + activity */
    assign LED     = (board_ui_ctrl[15:0] != 16'd0) ? board_ui_ctrl[15:0]
                   : {pv_bank_en, qspi_probe_done, ddr2_init_done, idelayctrl_rdy, dna_done,
                      mmcm_locked, pv_guard, rx_frames_ok[1:0]};
    assign LED16_G = mmcm_locked && ddr2_init_done && uptime_cycles[25];
    assign LED16_B = (pv_bank_en != 8'd0);
    assign LED17_G = tmr_golden_match && !fecc_ecc_err;
    assign LED17_R = ~tmr_golden_match;

    /* --- 8. Unified 32-Bit MMIO Register File Decoder (1-Cycle Synchronous ACK) --- */
    always_ff @(posedge clk_100m or negedge sys_rst_n) begin
        if (!sys_rst_n) begin
            bus_ack              <= 1'b0;
            bus_rdata            <= 32'd0;
            xadc_clear_peaks     <= 1'b0;
            scratch_reg          <= 32'hC0DE_2800;
            board_ui_ctrl        <= 32'd0;
            seg_hex_manual       <= 32'h2800_7100;
            ps_step_req          <= 1'b0;
            ps_inc_ndec          <= 1'b0;
            ps_goto_req          <= 1'b0;
            ps_target_step       <= 16'sd0;
            pv_bank_en           <= 8'h00;
            canary_run_req       <= 1'b0;
            canary_path_sel      <= 2'd3;
            canary_trials        <= 24'd65536;
            tdc_sample_req       <= 1'b0;
            ro_meas_req          <= 1'b0;
            ro_region_sel        <= 3'd0;
            meta_run_req         <= 1'b0;
            meta_window_cyc      <= 24'd500_000;
            ddr2_refresh_disable <= 1'b0;
            ddr2_idelay_tap      <= 5'd10;
            ddr2_idelay_load_req <= 1'b0;
            ddr2_read_ui_sel     <= 3'd3;
            ddr2_target_bank     <= 3'd0;
            ddr2_target_row      <= 13'd16;
            ddr2_pattern         <= 16'hA55A;
            ddr2_op_start_req    <= 1'b0;
            ddr2_op_mode         <= 2'd0;
            ddr2_burst_cnt       <= 16'd256;
            ddr2_hammer_cnt      <= 24'd100_000;
            icap_op_req          <= 1'b0;
            icap_op_mode         <= 2'd0;
            icap_wbstar_wdata    <= 32'h00A5_5A00;
            tmr_inject_req       <= 1'b0;
            tmr_lane_mask        <= 3'b000;
            tmr_flip_mask        <= 32'h0000_0001;
            tmr_clear_stats      <= 1'b0;
            mdio_req             <= 1'b0;
            mdio_we              <= 1'b0;
            mdio_phy_addr        <= 5'd1;
            mdio_reg_addr        <= 5'd2;
            mdio_wdata           <= 16'd0;
            eth_burst_req        <= 1'b0;
            eth_pkt_cnt          <= 16'd256;
            eth_inject_bad_fcs   <= 1'b0;
            acl_selftest_en      <= 1'b0;
            qspi_probe_req       <= 1'b0;
            trace_rd_idx         <= 8'd0;
        end else begin
            /* Auto-clear single-cycle command strobes */
            bus_ack              <= 1'b0;
            xadc_clear_peaks     <= 1'b0;
            ps_step_req          <= 1'b0;
            ps_goto_req          <= 1'b0;
            canary_run_req       <= 1'b0;
            tdc_sample_req       <= 1'b0;
            ro_meas_req          <= 1'b0;
            meta_run_req         <= 1'b0;
            ddr2_idelay_load_req <= 1'b0;
            ddr2_op_start_req    <= 1'b0;
            icap_op_req          <= 1'b0;
            tmr_inject_req       <= 1'b0;
            tmr_clear_stats      <= 1'b0;
            mdio_req             <= 1'b0;
            eth_burst_req        <= 1'b0;
            qspi_probe_req       <= 1'b0;

            if (bus_req && !bus_ack) begin
                bus_ack <= 1'b1;

                /* Write Decode */
                if (bus_we) begin
                    case (bus_addr)
                        16'h0020: xadc_clear_peaks <= bus_wdata[0];
                        16'h0028: scratch_reg      <= bus_wdata;
                        16'h002C: board_ui_ctrl    <= bus_wdata;
                        16'h0030: seg_hex_manual   <= bus_wdata;

                        16'h0100: begin
                            ps_target_step <= $signed(bus_wdata[15:0]);
                            ps_goto_req    <= bus_wdata[16];
                            ps_step_req    <= bus_wdata[17];
                            ps_inc_ndec    <= bus_wdata[18];
                        end
                        16'h0104: pv_bank_en <= bus_wdata[7:0];
                        16'h0108: begin
                            canary_trials   <= bus_wdata[23:0];
                            canary_path_sel <= bus_wdata[25:24];
                            canary_run_req  <= bus_wdata[31];
                        end

                        16'h0200: tdc_sample_req <= bus_wdata[31];
                        16'h0214: begin
                            ro_region_sel <= bus_wdata[2:0];
                            ro_meas_req   <= bus_wdata[31];
                        end
                        16'h021C: begin
                            meta_window_cyc <= bus_wdata[23:0];
                            meta_run_req    <= bus_wdata[31];
                        end

                        16'h0400: begin
                            ddr2_idelay_tap      <= bus_wdata[4:0];
                            ddr2_idelay_load_req <= bus_wdata[7];
                            ddr2_read_ui_sel     <= bus_wdata[10:8];
                            ddr2_refresh_disable <= bus_wdata[15];
                        end
                        16'h0404: begin
                            ddr2_target_row  <= bus_wdata[12:0];
                            ddr2_target_bank <= bus_wdata[15:13];
                            ddr2_pattern     <= bus_wdata[31:16];
                        end
                        16'h0408: begin
                            ddr2_burst_cnt    <= bus_wdata[15:0];
                            ddr2_hammer_cnt   <= bus_wdata[23:0];
                            ddr2_op_mode      <= bus_wdata[25:24];
                            ddr2_op_start_req <= bus_wdata[31];
                        end

                        16'h0500: begin
                            icap_op_mode <= bus_wdata[1:0];
                            icap_op_req  <= bus_wdata[31];
                        end
                        16'h0504: icap_wbstar_wdata <= bus_wdata;
                        16'h0520: begin
                            tmr_lane_mask   <= bus_wdata[2:0];
                            tmr_clear_stats <= bus_wdata[8];
                            tmr_inject_req  <= bus_wdata[31];
                        end
                        16'h0524: tmr_flip_mask <= bus_wdata;

                        16'h0600: begin
                            mdio_wdata    <= bus_wdata[15:0];
                            mdio_reg_addr <= bus_wdata[20:16];
                            mdio_phy_addr <= bus_wdata[25:21];
                            mdio_we       <= bus_wdata[30];
                            mdio_req      <= bus_wdata[31];
                        end
                        16'h0604: begin
                            eth_pkt_cnt        <= bus_wdata[15:0];
                            eth_inject_bad_fcs <= bus_wdata[24];
                            eth_burst_req      <= bus_wdata[31];
                        end
                        16'h0614: acl_selftest_en <= bus_wdata[0];
                        16'h0628: qspi_probe_req  <= bus_wdata[31];

                        16'h0800: trace_rd_idx <= bus_wdata[7:0];
                        default: ;
                    endcase
                end

                /* Read Mux */
                case (bus_addr)
                    16'h0000: bus_rdata <= 32'h4E58_3741;
                    16'h0004: bus_rdata <= 32'h0002_0001;
                    16'h0008: bus_rdata <= uptime_cycles;
                    16'h000C: bus_rdata <= {12'd0, qspi_probe_done, ddr2_init_done, idelayctrl_rdy, dna_done, mmcm_locked, pv_guard, 14'd0};
                    16'h0010: bus_rdata <= dna_value[31:0];
                    16'h0014: bus_rdata <= dna_value[63:32];
                    16'h0018: bus_rdata <= {xadc_vccint_raw, xadc_temp_raw};
                    16'h001C: bus_rdata <= {xadc_vccbram_raw, xadc_vccaux_raw};
                    16'h0020: bus_rdata <= {camp_vccint_max, camp_vccint_min};
                    16'h0024: bus_rdata <= {camp_temp_max, xadc_sample_cnt[15:0]};
                    16'h0028: bus_rdata <= scratch_reg;
                    16'h002C: bus_rdata <= board_ui_ctrl;
                    16'h0030: bus_rdata <= seg_hex_manual;

                    16'h0100: bus_rdata <= {15'd0, ps_busy, ps_cur_step[15:0]};
                    16'h0104: bus_rdata <= {24'd0, pv_bank_en};
                    16'h0108: bus_rdata <= {canary_done, 5'd0, canary_path_sel, canary_err_cnt};
                    16'h010C: bus_rdata <= canary_last_xor;

                    16'h0200: bus_rdata <= {tdc_done, 7'd0, tdc_last_edge_tap, tdc_ones_sum64};
                    16'h0204: bus_rdata <= tdc_raw_128b[31:0];
                    16'h0208: bus_rdata <= tdc_raw_128b[63:32];
                    16'h020C: bus_rdata <= tdc_raw_128b[95:64];
                    16'h0210: bus_rdata <= tdc_raw_128b[127:96];
                    16'h0214: bus_rdata <= {ro_done, 28'd0, ro_region_sel};
                    16'h0218: bus_rdata <= ro_edges_10ms;
                    16'h021C: bus_rdata <= {meta_done, 7'd0, meta_disagree_cnt};
                    16'h0220: bus_rdata <= {8'd0, meta_ones_cnt};

                    16'h0400: bus_rdata <= {ddr2_init_done, idelayctrl_rdy, 14'd0, ddr2_refresh_disable, 4'd0, ddr2_read_ui_sel, 3'd0, ddr2_idelay_tap};
                    16'h0404: bus_rdata <= {ddr2_pattern, ddr2_target_bank, ddr2_target_row};
                    16'h0408: bus_rdata <= {ddr2_op_done, 5'd0, ddr2_op_mode, ddr2_hammer_cnt};
                    16'h040C: bus_rdata <= ddr2_total_errs;
                    16'h0410: bus_rdata <= ddr2_last_rd_burst[31:0];
                    16'h0414: bus_rdata <= ddr2_last_rd_burst[63:32];
                    16'h0418: bus_rdata <= ddr2_refresh_cnt;
                    16'h0420: bus_rdata <= {ddr2_lane_err[1],  ddr2_lane_err[0]};
                    16'h0424: bus_rdata <= {ddr2_lane_err[3],  ddr2_lane_err[2]};
                    16'h0428: bus_rdata <= {ddr2_lane_err[5],  ddr2_lane_err[4]};
                    16'h042C: bus_rdata <= {ddr2_lane_err[7],  ddr2_lane_err[6]};
                    16'h0430: bus_rdata <= {ddr2_lane_err[9],  ddr2_lane_err[8]};
                    16'h0434: bus_rdata <= {ddr2_lane_err[11], ddr2_lane_err[10]};
                    16'h0438: bus_rdata <= {ddr2_lane_err[13], ddr2_lane_err[12]};
                    16'h043C: bus_rdata <= {ddr2_lane_err[15], ddr2_lane_err[14]};

                    16'h0500: bus_rdata <= {icap_done, 13'd0, icap_op_mode, jtag_access_cnt};
                    16'h0504: bus_rdata <= icap_wbstar_wdata;
                    16'h0508: bus_rdata <= icap_idcode;
                    16'h050C: bus_rdata <= icap_stat;
                    16'h0510: bus_rdata <= icap_wbstar_rb;
                    16'h0514: bus_rdata <= icap_frame_sample;
                    16'h0518: bus_rdata <= {fecc_crc_err, fecc_ecc_err, fecc_ecc_single, fecc_last_syn, fecc_syn_cnt};
                    16'h051C: bus_rdata <= {6'd0, fecc_last_far};
                    16'h0520: bus_rdata <= {tmr_golden_match, 15'd0, tmr_last_heal_cyc};
                    16'h0524: bus_rdata <= tmr_voted_state;
                    16'h0528: bus_rdata <= tmr_seu_healed_cnt;
                    16'h052C: bus_rdata <= tmr_mbu_alarm_cnt;

                    16'h0600: bus_rdata <= {mdio_done, 15'd0, mdio_rdata};
                    16'h0604: bus_rdata <= {eth_burst_done, 15'd0, eth_tx_done_cnt};
                    16'h0608: bus_rdata <= {eth_rx_fcs_err_cnt, eth_rx_ok_cnt};
                    16'h060C: bus_rdata <= eth_last_rx_fcs;
                    16'h0610: bus_rdata <= {adt7420_sample_cnt[7:0], adt7420_id, adt7420_temp_raw};
                    16'h0614: bus_rdata <= adxl_ids;
                    16'h0618: bus_rdata <= {adxl_y[15:0], adxl_x[15:0]};
                    16'h061C: bus_rdata <= {adxl_sample_cnt, adxl_z[15:0]};
                    16'h0620: bus_rdata <= {pdm_ones_4096, pdm_pcm_sample[15:0]};
                    16'h0624: bus_rdata <= {16'd0, pdm_p2p_span};
                    16'h0628: bus_rdata <= qspi_jedec_id;
                    16'h062C: bus_rdata <= qspi_sfdp_sig;

                    16'h0800: bus_rdata <= {trace_wr_total, 8'd0, trace_rd_idx};
                    16'h0804: bus_rdata <= trace_rd_word[31:0];
                    16'h0808: bus_rdata <= trace_rd_word[63:32];
                    default:  bus_rdata <= 32'hDEAD_BEEF;
                endcase
            end
        end
    end

endmodule
`default_nettype wire
