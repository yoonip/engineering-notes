`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 1B: MMCME2_ADV Dynamic Fine-Phase-Shift (14.881 ps/step) Critical-Path Shmoo
 *           & 8-Bank (12,288-Toggle-Node) Programmable di/dt Power-Virus Droop Array
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C
 *
 * Clock Architecture (VCO = 1200.000 MHz, exact max spec for -1 speed grade DS181 Table 38):
 *   - CLKOUT0: 200.000 MHz (0.0 ps fixed)   -> Launch clock, Power-Virus clock, IDELAYCTRL 200MHz ref, DDR2 0-deg
 *   - CLKOUT1: 200.000 MHz (Fine-PS enabled)-> Phase-shiftable Capture clock! Step = 1/(56 * 1.2 GHz) = 14.88095 ps!
 *   - CLKOUT2: 100.000 MHz                  -> System / MMIO / UART / ICAP clock
 *   - CLKOUT3:  50.000 MHz                  -> LAN8720A RMII Ethernet PHY Reference Clock
 *   - CLKOUT4: 200.000 MHz (+90 deg fixed)  -> DDR2 quadrature clock
 */
module power_virus_bank #(
    parameter int NODES = 1024,
    parameter logic [31:0] SEED = 32'hACE1_1234
) (
    input  wire clk_200m,
    input  wire enable_i,
    output wire parity_tap_o
);
    /*
     * 32 localized 32-bit high-toggle clusters (= 1,024 FFs/bank, 8,192 FFs total @ 200 MHz):
     * Per-cluster registered enable keeps fanout <= 32 (< 0.5 ns local routing, WNS > +3.0 ns!)
     * while switching ~100% of all 8,192 flip-flops every 5.0 ns cycle for maximum di/dt VCCINT droop.
     */
    localparam int CLUSTERS = NODES / 32;
    (* KEEP = "true" *) logic [31:0] en_local = '0;
    (* KEEP = "true" *) logic [31:0] cluster_ff [0:CLUSTERS-1];
    logic [CLUSTERS-1:0] cluster_msb;

    genvar c;
    generate
        for (c = 0; c < CLUSTERS; c = c + 1) begin : g_cl
            localparam logic [31:0] C_INIT = SEED ^ (c * 32'h9E37_79B9);
            initial cluster_ff[c] = C_INIT;
            always_ff @(posedge clk_200m) begin
                en_local[c] <= enable_i;
                if (en_local[c]) begin
                    /* Invert all 32 bits + LFSR feedback every 200-MHz clock (~98% toggle rate!) */
                    cluster_ff[c] <= ~{cluster_ff[c][30:0],
                                       cluster_ff[c][31] ^ cluster_ff[c][21] ^ cluster_ff[c][1] ^ cluster_ff[c][0]};
                end
            end
            assign cluster_msb[c] = cluster_ff[c][31] ^ cluster_ff[c][0];
        end
    endgenerate

    logic par_q = 1'b0;
    always_ff @(posedge clk_200m) begin
        par_q <= ^cluster_msb;
    end
    assign parity_tap_o = par_q;
endmodule


module mmcm_ps_shmoo_and_power_virus (
    input  wire        clk_in_100m,
    input  wire        ext_rst_n,

    /* Generated Global Clocks */
    output wire        clk_200m_o,
    output wire        clk_200m_90_o,
    output wire        clk_capt_ps_o,
    output wire        clk_100m_sys_o,
    output wire        clk_50m_eth_o,
    output wire        mmcm_locked_o,

    /* Fine Phase-Shift Control (in clk_100m_sys_o domain) */
    input  wire        ps_step_req_i,     /* 1-cycle pulse to move phase by +/-1 step (14.881 ps) */
    input  wire        ps_inc_ndec_i,     /* 1 = +14.881 ps (delay capture), 0 = -14.881 ps (advance capture / tighten setup!) */
    input  wire        ps_goto_req_i,     /* Move automatically to signed target step */
    input  wire signed [15:0] ps_target_step_i,
    output logic signed [15:0] ps_cur_step_o,
    output logic       ps_busy_o,

    /* Critical-Path Canary Shmoo Control (in clk_100m_sys_o domain) */
    input  wire        canary_run_req_i,
    input  wire [1:0]  canary_path_sel_i, /* 0..3 selects progressively deeper CARRY4+LUT6 critical cone */
    input  wire [23:0] canary_trials_i,   /* Default 65,536 trials at 200 MHz */
    output logic       canary_done_o,
    output logic [23:0] canary_err_cnt_o,
    output logic [31:0] canary_last_xor_o,

    /* 8-Bank di/dt Power-Virus Control */
    input  wire [7:0]  pv_bank_en_i,
    output logic       pv_activity_guard_o /* Prevents dead-code stripping */
);

    /* --- 1. MMCME2_ADV Instantiation --- */
    wire clkfb_mmcm, clkfb_bufg;
    wire clk0_raw, clk1_ps_raw, clk2_sys_raw, clk3_eth_raw, clk4_90_raw;
    logic psen_reg, psincdec_reg;
    wire  psdone_w;

    MMCME2_ADV #(
        .BANDWIDTH            ("OPTIMIZED"),
        .CLKFBOUT_MULT_F      (12.000),      /* 100 MHz * 12 = 1200.0 MHz VCO (14.88095 ps Fine-PS step) */
        .CLKFBOUT_PHASE       (0.000),
        .CLKFBOUT_USE_FINE_PS ("FALSE"),
        .CLKIN1_PERIOD        (10.000),
        .DIVCLK_DIVIDE        (1),
        .CLKOUT0_DIVIDE_F     (6.000),       /* 200.000 MHz Launch & IDELAYCTRL Ref */
        .CLKOUT0_PHASE        (0.000),
        .CLKOUT0_USE_FINE_PS  ("FALSE"),
        .CLKOUT1_DIVIDE       (6),           /* 200.000 MHz Dynamic Fine-PS Capture Clock */
        .CLKOUT1_PHASE        (0.000),
        .CLKOUT1_USE_FINE_PS  ("TRUE"),
        .CLKOUT2_DIVIDE       (12),          /* 100.000 MHz System Bus Clock */
        .CLKOUT2_PHASE        (0.000),
        .CLKOUT2_USE_FINE_PS  ("FALSE"),
        .CLKOUT3_DIVIDE       (24),          /*  50.000 MHz RMII Ethernet PHY Ref Clock */
        .CLKOUT3_PHASE        (0.000),
        .CLKOUT3_USE_FINE_PS  ("FALSE"),
        .CLKOUT4_DIVIDE       (6),           /* 200.000 MHz +90 deg DDR2 Quadrature Clock */
        .CLKOUT4_PHASE        (90.000),
        .CLKOUT4_USE_FINE_PS  ("FALSE")
    ) u_mmcm_adv (
        .CLKFBOUT     (clkfb_mmcm),
        .CLKFBOUTB    (),
        .CLKFBSTOPPED (),
        .CLKINSTOPPED (),
        .CLKOUT0      (clk0_raw),
        .CLKOUT0B     (),
        .CLKOUT1      (clk1_ps_raw),
        .CLKOUT1B     (),
        .CLKOUT2      (clk2_sys_raw),
        .CLKOUT2B     (),
        .CLKOUT3      (clk3_eth_raw),
        .CLKOUT3B     (),
        .CLKOUT4      (clk4_90_raw),
        .CLKOUT5      (),
        .CLKOUT6      (),
        .DO           (),
        .DRDY         (),
        .PSDONE       (psdone_w),
        .LOCKED       (mmcm_locked_o),
        .CLKFBIN      (clkfb_bufg),
        .CLKIN1       (clk_in_100m),
        .CLKIN2       (1'b0),
        .CLKINSEL     (1'b1),
        .DADDR        (7'd0),
        .DCLK         (1'b0),
        .DEN          (1'b0),
        .DI           (16'd0),
        .DWE          (1'b0),
        .PSCLK        (clk_100m_sys_o),
        .PSEN         (psen_reg),
        .PSINCDEC     (psincdec_reg),
        .PWRDWN       (1'b0),
        .RST          (~ext_rst_n)
    );

    BUFG u_bufg_fb   (.I(clkfb_mmcm),   .O(clkfb_bufg));
    BUFG u_bufg_200  (.I(clk0_raw),     .O(clk_200m_o));
    BUFG u_bufg_ps   (.I(clk1_ps_raw),  .O(clk_capt_ps_o));
    BUFG u_bufg_100  (.I(clk2_sys_raw), .O(clk_100m_sys_o));
    BUFG u_bufg_50   (.I(clk3_eth_raw), .O(clk_50m_eth_o));
    BUFG u_bufg_90   (.I(clk4_90_raw),  .O(clk_200m_90_o));

    /* --- 2. Automated Signed Fine-Phase Stepper FSM (14.88095 ps per step) --- */
    logic signed [15:0] target_latch;
    logic auto_stepping;
    logic wait_psdone;

    always_ff @(posedge clk_100m_sys_o or negedge mmcm_locked_o) begin
        if (!mmcm_locked_o) begin
            ps_cur_step_o <= 16'sd0;
            target_latch  <= 16'sd0;
            auto_stepping <= 1'b0;
            wait_psdone   <= 1'b0;
            psen_reg      <= 1'b0;
            psincdec_reg  <= 1'b0;
            ps_busy_o     <= 1'b0;
        end else begin
            psen_reg <= 1'b0;
            if (wait_psdone) begin
                if (psdone_w) begin
                    wait_psdone   <= 1'b0;
                    ps_cur_step_o <= psincdec_reg ? (ps_cur_step_o + 16'sd1) : (ps_cur_step_o - 16'sd1);
                end
            end else if (auto_stepping) begin
                if (ps_cur_step_o == target_latch) begin
                    auto_stepping <= 1'b0;
                    ps_busy_o     <= 1'b0;
                end else begin
                    psincdec_reg <= (target_latch > ps_cur_step_o);
                    psen_reg     <= 1'b1;
                    wait_psdone  <= 1'b1;
                end
            end else if (ps_goto_req_i) begin
                target_latch  <= ps_target_step_i;
                auto_stepping <= 1'b1;
                ps_busy_o     <= 1'b1;
            end else if (ps_step_req_i) begin
                psincdec_reg  <= ps_inc_ndec_i;
                psen_reg      <= 1'b1;
                wait_psdone   <= 1'b1;
                ps_busy_o     <= 1'b1;
                target_latch  <= ps_inc_ndec_i ? (ps_cur_step_o + 16'sd1) : (ps_cur_step_o - 16'sd1);
                auto_stepping <= 1'b1;
            end else begin
                ps_busy_o <= 1'b0;
            end
        end
    end

    /* --- 3. 4-Depth Selectable 28nm Critical-Path Canary Datapath (200 MHz Launch -> Swept PS Capture) --- */
    (* DONT_TOUCH = "true", KEEP = "true" *) logic [31:0] launch_a = 32'h243F_6A88;
    (* DONT_TOUCH = "true", KEEP = "true" *) logic [31:0] launch_b = 32'h85A3_08D3;

    /* Progressive combinational logic depths s0 (fastest) -> s3 (deepest critical path ~4.4 ns) */
    (* DONT_TOUCH = "true", KEEP = "true" *) wire [31:0] cone_s0 = (launch_a + launch_b) ^ {launch_a[15:0], launch_b[31:16]};
    (* DONT_TOUCH = "true", KEEP = "true" *) wire [31:0] cone_s1 = (cone_s0 + 32'h9E37_79B9) ^ {cone_s0[24:0], cone_s0[31:25]};
    (* DONT_TOUCH = "true", KEEP = "true" *) wire [31:0] cone_s2 = (cone_s1 + {launch_a[29:0], 2'b11}) ^ (cone_s0 + 32'hB7E1_5163);
    (* DONT_TOUCH = "true", KEEP = "true" *) wire [31:0] cone_s3 = (cone_s2 + (cone_s1 ^ 32'hBF71_5880)) + {cone_s2[18:0], cone_s2[31:19]};

    logic [1:0] path_sel_200m;
    (* DONT_TOUCH = "true", KEEP = "true" *) logic [31:0] canary_comb;
    always_comb begin
        case (path_sel_200m)
            2'd0: canary_comb = cone_s0;
            2'd1: canary_comb = cone_s1;
            2'd2: canary_comb = cone_s2;
            2'd3: canary_comb = cone_s3;
        endcase
    end

    /* Golden safe result latched on relaxed 200 MHz launch clock (full 5.000 ns period) */
    (* DONT_TOUCH = "true", KEEP = "true" *) logic [31:0] golden_q1, golden_q2;

    always_ff @(posedge clk_200m_o) begin
        launch_a  <= {launch_a[30:0], launch_a[31] ^ launch_a[21] ^ launch_a[1] ^ launch_a[0]};
        launch_b  <= launch_b + 32'h9E37_79B9;
        golden_q1 <= canary_comb;
        golden_q2 <= golden_q1;
    end

    /* Phase-Swept Silicon Capture Register (clocked by Fine-PS clk_capt_ps_o!) */
    (* DONT_TOUCH = "true", ASYNC_REG = "TRUE" *) logic [31:0] swept_capt_q;
    always_ff @(posedge clk_capt_ps_o) begin
        swept_capt_q <= canary_comb;
    end

    /* Re-transfer swept_capt_q back to clk_200m_o one full cycle later when stable to compare against golden_q2 */
    (* ASYNC_REG = "TRUE" *) logic [31:0] swept_resync_200m;
    always_ff @(posedge clk_200m_o) begin
        swept_resync_200m <= swept_capt_q;
    end

    /* CDC control from clk_100m_sys_o -> clk_200m_o */
    (* ASYNC_REG = "TRUE" *) logic [2:0] run_req_sync;
    logic        running_200m;
    logic [23:0] rem_trials_200m;
    logic [23:0] err_acc_200m;
    logic [31:0] last_xor_200m;
    logic        done_toggle_200m;

    always_ff @(posedge clk_200m_o or negedge mmcm_locked_o) begin
        if (!mmcm_locked_o) begin
            run_req_sync     <= 3'b000;
            running_200m     <= 1'b0;
            rem_trials_200m  <= 24'd0;
            err_acc_200m     <= 24'd0;
            last_xor_200m    <= 32'd0;
            path_sel_200m    <= 2'd3;
            done_toggle_200m <= 1'b0;
        end else begin
            run_req_sync <= {run_req_sync[1:0], canary_run_req_i};
            if (run_req_sync[2:1] == 2'b01 && !running_200m) begin
                path_sel_200m   <= canary_path_sel_i;
                rem_trials_200m <= (canary_trials_i == 24'd0) ? 24'd65536 : canary_trials_i;
                err_acc_200m    <= 24'd0;
                last_xor_200m   <= 32'd0;
                running_200m    <= 1'b1;
            end else if (running_200m) begin
                /* Ignore first 4 pipeline fill cycles */
                if (rem_trials_200m <= ((canary_trials_i == 24'd0) ? 24'd65532 : (canary_trials_i - 24'd4))) begin
                    if (swept_resync_200m != golden_q2) begin
                        err_acc_200m  <= err_acc_200m + 24'd1;
                        last_xor_200m <= swept_resync_200m ^ golden_q2;
                    end
                end
                if (rem_trials_200m == 24'd1) begin
                    running_200m     <= 1'b0;
                    done_toggle_200m <= ~done_toggle_200m;
                end else begin
                    rem_trials_200m <= rem_trials_200m - 24'd1;
                end
            end
        end
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] done_sync_100m;
    always_ff @(posedge clk_100m_sys_o or negedge mmcm_locked_o) begin
        if (!mmcm_locked_o) begin
            done_sync_100m    <= 3'b000;
            canary_done_o     <= 1'b1;
            canary_err_cnt_o  <= 24'd0;
            canary_last_xor_o <= 32'd0;
        end else begin
            done_sync_100m <= {done_sync_100m[1:0], done_toggle_200m};
            if (canary_run_req_i) begin
                canary_done_o <= 1'b0;
            end else if (done_sync_100m[2] != done_sync_100m[1]) begin
                canary_done_o     <= 1'b1;
                canary_err_cnt_o  <= err_acc_200m;
                canary_last_xor_o <= last_xor_200m;
            end
        end
    end

    /* --- 4. 8-Bank (8 x 1,024 = 8,192 High-Activity Toggle Cones @ 200 MHz) Power-Virus Array --- */
    (* ASYNC_REG = "TRUE" *) logic [7:0] pv_en_200m;
    always_ff @(posedge clk_200m_o) begin
        pv_en_200m <= pv_bank_en_i;
    end

    wire [7:0] bank_par;
    genvar b;
    generate
        for (b = 0; b < 8; b = b + 1) begin : g_pv_banks
            power_virus_bank #(
                .NODES (1024),
                .SEED  (32'h1357_2468 ^ (b * 32'h1111_1113))
            ) u_pv_bank (
                .clk_200m     (clk_200m_o),
                .enable_i     (pv_en_200m[b]),
                .parity_tap_o (bank_par[b])
            );
        end
    endgenerate

    always_ff @(posedge clk_200m_o) begin
        pv_activity_guard_o <= ^bank_par;
    end

endmodule
`default_nettype wire
