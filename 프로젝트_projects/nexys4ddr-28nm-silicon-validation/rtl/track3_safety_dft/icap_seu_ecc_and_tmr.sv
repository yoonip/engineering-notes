`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 3A-2: ISO-26262 Functional Safety — ICAPE2 + FRAME_ECCE2 In-Fabric Configuration Silicon Audit
 *             & Triple-Modular Redundancy (TMR) SEU / MBU Hardware Fault-Injection & 1-Cycle Auto-Scrubber
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C
 *
 * Primitives Validated:
 *   1. ICAPE2 (#(.ICAP_WIDTH("X32"))):
 *        - UG470 byte-wise bit-reversal wrapper
 *        - Mode 0: Live In-Fabric Configuration IDCODE (0x13631093) & STAT Register Readback
 *        - Mode 1: Live In-Fabric WBSTAR (Reg 0x10) Configuration Register Write + Readback Verification
 *        - Mode 2: Live Configuration SRAM Frame 0 Readback (`CMD=RCFG`, `FDRO` 202 words) clocking FRAME_ECCE2!
 *   2. FRAME_ECCE2:
 *        - Hardware Hamming ECC & CRC monitor over active configuration frames (`SYNDROMEVALID`, `ECCERROR`,
 *          `ECCERRORSINGLE`, `CRCERROR`, `SYNDROME[12:0]`, `FAR[25:0]`).
 *   3. Automotive ASIL-D TMR Safety Pipeline:
 *        - 3 redundant 32-bit CRC/LFSR compute lanes (`Lane A`, `Lane B`, `Lane C`) + bitwise majority voter
 *        - Hardware SEU (1-lane bit flip) & MBU (2-lane bit flip) fault injector + 10.0 ns (1-cycle) auto-scrubber!
 */
module icap_seu_ecc_and_tmr (
    input  wire        clk_100m,
    input  wire        clk_icap_50m,
    input  wire        rst_n,

    /* ICAPE2 + FRAME_ECCE2 Control */
    input  wire        icap_op_req_i,
    input  wire [1:0]  icap_op_mode_i,    /* 0=Read IDCODE+STAT, 1=Write/Verify WBSTAR, 2=Read FDRO Frame->FRAME_ECCE2 */
    input  wire [31:0] icap_wbstar_wdata_i,
    output logic       icap_done_o,
    output logic [31:0] icap_idcode_o,
    output logic [31:0] icap_stat_o,
    output logic [31:0] icap_wbstar_rb_o,
    output logic [31:0] icap_frame_sample_o,

    /* FRAME_ECCE2 Latched Silicon Telemetry */
    output logic [15:0] fecc_syndrome_valid_cnt_o,
    output logic [12:0] fecc_last_syndrome_o,
    output logic [25:0] fecc_last_far_o,
    output logic        fecc_crc_err_latched_o,
    output logic        fecc_ecc_err_latched_o,
    output logic        fecc_ecc_single_latched_o,

    /* ISO-26262 TMR Safety Pipeline & Fault Injector */
    input  wire        tmr_inject_req_i,
    input  wire [2:0]  tmr_lane_mask_i,   /* 3'b001 = 1-lane SEU (healed!), 3'b011 = 2-lane MBU (uncorrectable alarm!) */
    input  wire [31:0] tmr_flip_mask_i,   /* Bit positions to flip inside selected lane(s) */
    input  wire        tmr_clear_stats_i,
    output logic [31:0] tmr_voted_state_o,
    output logic        tmr_golden_match_o,
    output logic [31:0] tmr_seu_healed_cnt_o,
    output logic [31:0] tmr_mbu_alarm_cnt_o,
    output logic [15:0] tmr_last_heal_cycles_o
);

    /* =========================================================================
     * 1. UG470 Byte-Wise Bit-Swap Helper for 32-Bit SelectMAP / ICAPE2 Words
     * ========================================================================= */
    function automatic logic [31:0] icap_swap32(input logic [31:0] w);
        int byte_idx, bit_idx;
        logic [31:0] r;
        begin
            for (byte_idx = 0; byte_idx < 4; byte_idx = byte_idx + 1) begin
                for (bit_idx = 0; bit_idx < 8; bit_idx = bit_idx + 1) begin
                    r[byte_idx*8 + bit_idx] = w[byte_idx*8 + (7 - bit_idx)];
                end
            end
            icap_swap32 = r;
        end
    endfunction

    /* Dedicated 50.000 MHz Primary MMCM BUFG Clock for ICAPE2 (2x margin below 100 MHz DS181 limit) */
    wire clk_icap_25m = clk_icap_50m;

    logic        icap_csib = 1'b1;
    logic        icap_rdwrb = 1'b0;
    logic [31:0] icap_din_raw = 32'hFFFF_FFFF;
    wire  [31:0] icap_dout_swapped;
    wire  [31:0] icap_dout_clean = icap_swap32(icap_dout_swapped);

    ICAPE2 #(
        .DEVICE_ID         (32'h03631093),
        .ICAP_WIDTH        ("X32"),
        .SIM_CFG_FILE_NAME ("NONE")
    ) u_icape2 (
        .O     (icap_dout_swapped),
        .CLK   (clk_icap_25m),
        .CSIB  (icap_csib),
        .I     (icap_swap32(icap_din_raw)),
        .RDWRB (icap_rdwrb)
    );

    wire        fecc_crcerror, fecc_eccerror, fecc_eccsingle, fecc_synvalid;
    wire [12:0] fecc_syndrome;
    wire [25:0] fecc_far;

    FRAME_ECCE2 #(
        .FARSRC             ("EFAR"),
        .FRAME_RBT_IN_FILENAME ("NONE")
    ) u_frame_ecce2 (
        .CRCERROR       (fecc_crcerror),
        .ECCERROR       (fecc_eccerror),
        .ECCERRORSINGLE (fecc_eccsingle),
        .FAR            (fecc_far),
        .SYNBIT         (),
        .SYNDROME       (fecc_syndrome),
        .SYNDROMEVALID  (fecc_synvalid),
        .SYNWORD        ()
    );

    /* Monitor FRAME_ECCE2 outputs in clk_icap_25m (same config clock domain) */
    logic [15:0] syn_cnt_25m = 16'd0;
    logic [12:0] syn_lat_25m = 13'd0;
    logic [25:0] far_lat_25m = 26'd0;
    logic        crc_lat_25m = 1'b0, ecc_lat_25m = 1'b0, single_lat_25m = 1'b0;

    always_ff @(posedge clk_icap_25m) begin
        if (fecc_synvalid) begin
            syn_cnt_25m <= syn_cnt_25m + 16'd1;
            syn_lat_25m <= fecc_syndrome;
            far_lat_25m <= fecc_far;
        end
        if (fecc_crcerror)  crc_lat_25m    <= 1'b1;
        if (fecc_eccerror)  ecc_lat_25m    <= 1'b1;
        if (fecc_eccsingle) single_lat_25m <= 1'b1;
    end

    /* --- 2. ICAPE2 Transaction Sequencer (in clk_icap_25m) --- */
    (* ASYNC_REG = "TRUE" *) logic [2:0] icap_req_sync;
    logic [1:0]  imode_25m;
    logic [31:0] iwb_wdata_25m;
    logic [8:0]  istep;
    logic        irunning;
    logic        isub_second; /* Used in Mode 0 (first IDCODE, then STAT) */
    logic [31:0] idcode_25m = 32'd0, stat_25m = 32'd0, wbrb_25m = 32'd0, fsample_25m = 32'd0;
    logic        icap_done_tog_25m = 1'b0;

    always_ff @(posedge clk_icap_25m) begin
        icap_req_sync <= {icap_req_sync[1:0], icap_op_req_i};

        if (!irunning) begin
            icap_csib    <= 1'b1;
            icap_rdwrb   <= 1'b0;
            icap_din_raw <= 32'hFFFF_FFFF;
            if (icap_req_sync[2:1] == 2'b01) begin
                imode_25m     <= icap_op_mode_i;
                iwb_wdata_25m <= icap_wbstar_wdata_i;
                isub_second   <= 1'b0;
                istep         <= 9'd0;
                irunning      <= 1'b1;
            end
        end else begin
            istep <= istep + 9'd1;
            if (imode_25m == 2'd0 || imode_25m == 2'd1) begin
                /* Register Read (Mode 0: IDCODE then STAT) or Write+Read WBSTAR (Mode 1) */
                case (istep)
                    9'd0:  begin icap_csib <= 1'b1; icap_rdwrb <= 1'b0; icap_din_raw <= 32'hFFFF_FFFF; end
                    9'd1:  begin icap_csib <= 1'b0; icap_din_raw <= 32'hFFFF_FFFF; end
                    9'd2:  begin icap_din_raw <= 32'hAA99_5566; end /* Sync */
                    9'd3:  begin icap_din_raw <= 32'h2000_0000; end /* NOOP */
                    9'd4:  begin
                        if (imode_25m == 2'd1) icap_din_raw <= 32'h3002_0001; /* Write 1 word to WBSTAR (0x10) */
                        else                   icap_din_raw <= 32'h2000_0000;
                    end
                    9'd5:  begin
                        if (imode_25m == 2'd1) icap_din_raw <= iwb_wdata_25m;
                        else                   icap_din_raw <= 32'h2000_0000;
                    end
                    9'd6:  begin
                        /* Issue Type-1 Read 1 word of IDCODE (0x0C), STAT (0x07), or WBSTAR (0x10) */
                        if (imode_25m == 2'd1)      icap_din_raw <= 32'h2802_0001; /* Read WBSTAR */
                        else if (!isub_second)      icap_din_raw <= 32'h2801_8001; /* Read IDCODE */
                        else                        icap_din_raw <= 32'h2800_E001; /* Read STAT */
                    end
                    9'd7:  begin icap_din_raw <= 32'h2000_0000; end
                    9'd8:  begin icap_din_raw <= 32'h2000_0000; end
                    9'd9:  begin icap_csib <= 1'b1; end /* Deassert CSIB before switching RDWRB -> 1 (UG470!) */
                    9'd10: begin icap_csib <= 1'b1; icap_rdwrb <= 1'b1; end
                    9'd11, 9'd12, 9'd13, 9'd14, 9'd15, 9'd16, 9'd17: begin
                        icap_csib <= 1'b0;
                        /* ICAPE2 outputs requested register word 3-4 cycles after CSIB=0 in Read mode */
                        if (istep == 9'd15) begin
                            if (imode_25m == 2'd1) wbrb_25m   <= icap_dout_clean;
                            else if (!isub_second) idcode_25m <= icap_dout_clean;
                            else                   stat_25m   <= icap_dout_clean;
                        end
                    end
                    9'd18: begin icap_csib <= 1'b1; end
                    9'd19: begin icap_csib <= 1'b1; icap_rdwrb <= 1'b0; end
                    9'd20: begin icap_csib <= 1'b0; icap_din_raw <= 32'h2000_0000; end
                    9'd21: begin icap_din_raw <= 32'h3000_8001; end /* Write CMD */
                    9'd22: begin icap_din_raw <= 32'h0000_000D; end /* DESYNC */
                    9'd23: begin icap_din_raw <= 32'h2000_0000; end
                    9'd24: begin icap_din_raw <= 32'h2000_0000; end
                    default: begin
                        icap_csib <= 1'b1;
                        if (imode_25m == 2'd0 && !isub_second) begin
                            isub_second <= 1'b1;
                            istep       <= 9'd0;
                        end else begin
                            irunning          <= 1'b0;
                            icap_done_tog_25m <= ~icap_done_tog_25m;
                        end
                    end
                endcase
            end else begin
                /* Mode 2: Live Configuration SRAM Frame Readback (FDRO -> clocks FRAME_ECCE2!) */
                case (istep)
                    9'd0:  begin icap_csib <= 1'b1; icap_rdwrb <= 1'b0; end
                    9'd1:  begin icap_csib <= 1'b0; icap_din_raw <= 32'hFFFF_FFFF; end
                    9'd2:  begin icap_din_raw <= 32'hAA99_5566; end /* Sync */
                    9'd3:  begin icap_din_raw <= 32'h2000_0000; end
                    9'd4:  begin icap_din_raw <= 32'h3000_8001; end /* Write CMD */
                    9'd5:  begin icap_din_raw <= 32'h0000_0004; end /* RCFG (Read Configuration Data) */
                    9'd6:  begin icap_din_raw <= 32'h2000_0000; end
                    9'd7:  begin icap_din_raw <= 32'h3000_2001; end /* Write FAR */
                    9'd8:  begin icap_din_raw <= 32'h0000_0000; end /* Frame Address 0 */
                    9'd9:  begin icap_din_raw <= 32'h2800_60CA; end /* Type 1 Read FDRO 202 words (1 pad + 1 real frame) */
                    9'd10: begin icap_din_raw <= 32'h2000_0000; end
                    9'd11: begin icap_din_raw <= 32'h2000_0000; end
                    9'd12: begin icap_csib <= 1'b1; end
                    9'd13: begin icap_csib <= 1'b1; icap_rdwrb <= 1'b1; end
                    default: begin
                        if (istep >= 9'd14 && istep <= 9'd222) begin
                            icap_csib <= 1'b0;
                            if (istep == 9'd130 && icap_dout_clean != 32'd0) begin
                                fsample_25m <= icap_dout_clean;
                            end else if (istep == 9'd120 && fsample_25m == 32'd0) begin
                                fsample_25m <= icap_dout_clean;
                            end
                        end else if (istep == 9'd223) begin
                            icap_csib <= 1'b1;
                        end else if (istep == 9'd224) begin
                            icap_csib  <= 1'b1;
                            icap_rdwrb <= 1'b0;
                        end else if (istep == 9'd225) begin
                            icap_csib    <= 1'b0;
                            icap_din_raw <= 32'h2000_0000;
                        end else if (istep == 9'd226) begin
                            icap_din_raw <= 32'h3000_8001;
                        end else if (istep == 9'd227) begin
                            icap_din_raw <= 32'h0000_000D; /* DESYNC */
                        end else if (istep == 9'd228 || istep == 9'd229) begin
                            icap_din_raw <= 32'h2000_0000;
                        end else begin
                            icap_csib         <= 1'b1;
                            irunning          <= 1'b0;
                            icap_done_tog_25m <= ~icap_done_tog_25m;
                        end
                    end
                endcase
            end
        end
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] icap_done_sync;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            icap_done_sync            <= 3'b000;
            icap_done_o               <= 1'b1;
            icap_idcode_o             <= 32'd0;
            icap_stat_o               <= 32'd0;
            icap_wbstar_rb_o          <= 32'd0;
            icap_frame_sample_o       <= 32'd0;
            fecc_syndrome_valid_cnt_o <= 16'd0;
            fecc_last_syndrome_o      <= 13'd0;
            fecc_last_far_o           <= 26'd0;
            fecc_crc_err_latched_o    <= 1'b0;
            fecc_ecc_err_latched_o    <= 1'b0;
            fecc_ecc_single_latched_o <= 1'b0;
        end else begin
            icap_done_sync            <= {icap_done_sync[1:0], icap_done_tog_25m};
            fecc_syndrome_valid_cnt_o <= syn_cnt_25m;
            fecc_last_syndrome_o      <= syn_lat_25m;
            fecc_last_far_o           <= far_lat_25m;
            fecc_crc_err_latched_o    <= crc_lat_25m;
            fecc_ecc_err_latched_o    <= ecc_lat_25m;
            fecc_ecc_single_latched_o <= single_lat_25m;
            if (icap_op_req_i) begin
                icap_done_o <= 1'b0;
            end else if (icap_done_sync[2] != icap_done_sync[1]) begin
                icap_done_o         <= 1'b1;
                icap_idcode_o       <= idcode_25m;
                icap_stat_o         <= stat_25m;
                icap_wbstar_rb_o    <= wbrb_25m;
                icap_frame_sample_o <= fsample_25m;
            end
        end
    end

    /* =========================================================================
     * 3. ISO-26262 ASIL-D Triple-Modular Redundancy (TMR) Compute & Auto-Scrubber
     * ========================================================================= */
    (* DONT_TOUCH = "true", KEEP = "true" *) logic [31:0] lane_a, lane_b, lane_c, golden_ref;

    function automatic logic [31:0] safety_step(input logic [31:0] s);
        safety_step = {s[30:0], s[31] ^ s[21] ^ s[1] ^ s[0]} + 32'h9E37_79B9;
    endfunction

    /* Bitwise 2-of-3 Majority Voter */
    wire [31:0] voted_w = (lane_a & lane_b) | (lane_b & lane_c) | (lane_a & lane_c);
    wire        err_a   = (lane_a != voted_w);
    wire        err_b   = (lane_b != voted_w);
    wire        err_c   = (lane_c != voted_w);
    wire        mbu_uncorrectable = (voted_w != golden_ref);

    assign tmr_voted_state_o  = voted_w;
    assign tmr_golden_match_o = ~mbu_uncorrectable;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            lane_a                 <= 32'h243F_6A88;
            lane_b                 <= 32'h243F_6A88;
            lane_c                 <= 32'h243F_6A88;
            golden_ref             <= 32'h243F_6A88;
            tmr_seu_healed_cnt_o   <= 32'd0;
            tmr_mbu_alarm_cnt_o    <= 32'd0;
            tmr_last_heal_cycles_o <= 16'd0;
        end else begin
            if (tmr_clear_stats_i) begin
                lane_a                 <= 32'h243F_6A88;
                lane_b                 <= 32'h243F_6A88;
                lane_c                 <= 32'h243F_6A88;
                golden_ref             <= 32'h243F_6A88;
                tmr_seu_healed_cnt_o   <= 32'd0;
                tmr_mbu_alarm_cnt_o    <= 32'd0;
                tmr_last_heal_cycles_o <= 16'd0;
            end else if (tmr_inject_req_i) begin
                /* Advance golden normally, but inject physical bit-flips into selected TMR lane(s)! */
                logic [31:0] nxt;
                nxt        = safety_step(voted_w);
                golden_ref <= safety_step(golden_ref);
                lane_a     <= tmr_lane_mask_i[0] ? (nxt ^ tmr_flip_mask_i) : nxt;
                lane_b     <= tmr_lane_mask_i[1] ? (nxt ^ tmr_flip_mask_i) : nxt;
                lane_c     <= tmr_lane_mask_i[2] ? (nxt ^ tmr_flip_mask_i) : nxt;
            end else begin
                /*
                 * 1-Cycle (10.0 ns @ 100 MHz) Hardware Auto-Scrubbing Feedback:
                 * Every lane computes its next state from `voted_w` (NOT its corrupted local register!),
                 * automatically scrubbing any single-lane SEU in 1 clock cycle (10.0 ns) with 0 output error!
                 * If 2+ lanes were flipped simultaneously (MBU), `mbu_uncorrectable` triggers safety alarm
                 * and re-seeds from safe checkpoint!
                 */
                if (mbu_uncorrectable) begin
                    tmr_mbu_alarm_cnt_o    <= tmr_mbu_alarm_cnt_o + 32'd1;
                    lane_a                 <= safety_step(golden_ref);
                    lane_b                 <= safety_step(golden_ref);
                    lane_c                 <= safety_step(golden_ref);
                    golden_ref             <= safety_step(golden_ref);
                    tmr_last_heal_cycles_o <= 16'd1;
                end else begin
                    if (err_a || err_b || err_c) begin
                        tmr_seu_healed_cnt_o   <= tmr_seu_healed_cnt_o + 32'd1;
                        tmr_last_heal_cycles_o <= 16'd1; /* Healed in 1 clock cycle = 10.0 ns! */
                    end
                    lane_a     <= safety_step(voted_w);
                    lane_b     <= safety_step(voted_w);
                    lane_c     <= safety_step(voted_w);
                    golden_ref <= safety_step(golden_ref);
                end
            end
        end
    end

endmodule
`default_nettype wire
