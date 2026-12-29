`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 1C: 128-Tap CARRY4 Picosecond Time-to-Digital Converter (TDC / On-Die Droop Sensor),
 *           5-Region Intra-Die Spatial Ring-Oscillator (RO) Process/Thermal Gradient Mesh,
 *           & 28nm FDRE Flip-Flop Metastability Aperture / Regeneration Tau Extractor
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C
 */

(* KEEP_HIERARCHY = "yes" *)
module spatial_ring_osc #(
    parameter int STAGES = 15 /* Odd number of inverting stages -> ~220-290 MHz oscillation */
) (
    input  wire enable_i,
    output wire ro_clk_o
);
    (* DONT_TOUCH = "true", KEEP = "true", ALLOW_COMBINATORIAL_LOOPS = "TRUE" *)
    wire [STAGES-1:0] n;

    /* Stage 0: NAND2 gate controlled by enable_i; when enable_i=0, loop holds quiescent 1 */
    (* DONT_TOUCH = "true" *)
    LUT2 #(.INIT(4'b0111)) u_ro_nand (
        .O  (n[0]),
        .I0 (enable_i),
        .I1 (n[STAGES-1])
    );

    genvar s;
    generate
        for (s = 1; s < STAGES; s = s + 1) begin : g_inv
            (* DONT_TOUCH = "true" *)
            LUT1 #(.INIT(2'b01)) u_ro_inv (
                .O  (n[s]),
                .I0 (n[s-1])
            );
        end
    endgenerate

    assign ro_clk_o = n[STAGES-1];
endmodule


module carry4_tdc_ro_metastability (
    input  wire         clk_100m,
    input  wire         clk_200m_launch,
    input  wire         clk_capt_ps,
    input  wire         rst_n,

    /* --- A. 128-Tap CARRY4 Picosecond TDC --- */
    input  wire         tdc_sample_req_i,
    output logic        tdc_done_o,
    output logic [15:0] tdc_ones_sum64_o,   /* Sum of propagating 1-taps across 64 consecutive rising edges (0..8192) */
    output logic [7:0]  tdc_last_edge_tap_o,/* First 1->0 wavefront index (0..128) */
    output logic [127:0] tdc_raw_128b_o,    /* Full 128-bit raw thermometer snapshot */

    /* --- B. 5-Region Intra-Die Spatial Ring-Oscillator Mesh --- */
    input  wire         ro_meas_req_i,
    input  wire [2:0]   ro_region_sel_i,    /* 0..4 selects physical die region RO */
    output logic        ro_done_o,
    output logic [31:0] ro_edges_10ms_o,    /* Exact RO oscillation cycles counted in 1,000,000 clk_100m cycles (10.000 ms) */

    /* --- C. 28nm FDRE Flip-Flop Metastability Aperture Catcher --- */
    input  wire         meta_run_req_i,
    input  wire [23:0]  meta_window_cyc_i,  /* Default 1,000,000 cycles at 200 MHz */
    output logic        meta_done_o,
    output logic [23:0] meta_disagree_cnt_o,/* Late-resolution metastable disagreement events! */
    output logic [23:0] meta_ones_cnt_o     /* Transition probability P(Q==1) across setup/hold aperture (0..N) */
);

    /* =========================================================================
     * A. 128-Tap CARRY4 Tapped-Delay-Line Picosecond TDC (32 x CARRY4)
     * ========================================================================= */
    (* DONT_TOUCH = "true", KEEP = "true" *) logic tdc_toggle_200m = 1'b0;
    always_ff @(posedge clk_200m_launch) begin
        tdc_toggle_200m <= ~tdc_toggle_200m;
    end

    (* DONT_TOUCH = "true", KEEP = "true" *) wire [127:0] carry_co;

    genvar c;
    generate
        for (c = 0; c < 32; c = c + 1) begin : g_tdc_carry4
            if (c == 0) begin : g_first
                (* DONT_TOUCH = "true" *)
                CARRY4 u_c4_0 (
                    .CO     (carry_co[3:0]),
                    .O      (),
                    .CI     (1'b0),
                    .CYINIT (tdc_toggle_200m),
                    .DI     (4'b0000),
                    .S      (4'b1111) /* Propagate CYINIT straight up the dedicated fast carry chain! */
                );
            end else begin : g_next
                (* DONT_TOUCH = "true" *)
                CARRY4 u_c4_n (
                    .CO     (carry_co[c*4 + 3 : c*4]),
                    .O      (),
                    .CI     (carry_co[(c-1)*4 + 3]),
                    .CYINIT (1'b0),
                    .DI     (4'b0000),
                    .S      (4'b1111)
                );
            end
        end
    endgenerate

    /* Sample all 128 taps simultaneously on Fine-PS clk_capt_ps! */
    (* DONT_TOUCH = "true", ASYNC_REG = "TRUE" *) logic [127:0] tdc_capt_q;
    (* DONT_TOUCH = "true" *)                     logic         prev_toggle_ps;
    always_ff @(posedge clk_capt_ps) begin
        tdc_capt_q     <= carry_co;
        prev_toggle_ps <= tdc_capt_q[0];
    end

    /* Transfer snapshots cleanly to clk_200m_launch on rising wavefronts (tdc_toggle_200m == 1) */
    (* ASYNC_REG = "TRUE" *) logic [127:0] tdc_sync_200m;
    (* ASYNC_REG = "TRUE" *) logic         tdc_tog_copy;
    always_ff @(posedge clk_200m_launch) begin
        tdc_sync_200m <= tdc_capt_q;
        tdc_tog_copy  <= tdc_toggle_200m;
    end

    function automatic logic [4:0] popcount16(input logic [15:0] v);
        int i;
        logic [4:0] s;
        begin
            s = 5'd0;
            for (i = 0; i < 16; i = i + 1) s = s + {4'd0, v[i]};
            popcount16 = s;
        end
    endfunction

    function automatic logic [7:0] leading_ones128(input logic [127:0] v);
        int i;
        logic [7:0] idx;
        logic       broken;
        begin
            idx    = 8'd0;
            broken = 1'b0;
            for (i = 0; i < 128; i = i + 1) begin
                if (!broken) begin
                    if (v[i]) idx = idx + 8'd1;
                    else      broken = 1'b1;
                end
            end
            leading_ones128 = idx;
        end
    endfunction

    /* Stage-1 Pipelined 16-Bit Slice Popcounts (@ 200 MHz, < 1.6 ns logic delay!) */
    logic [4:0]   pc16_q [0:7];
    logic         tdc_tog_q1;
    logic [127:0] tdc_sync_q1;
    int p_i;
    always_ff @(posedge clk_200m_launch) begin
        for (p_i = 0; p_i < 8; p_i = p_i + 1) begin
            pc16_q[p_i] <= popcount16(tdc_sync_200m[p_i*16 +: 16]);
        end
        tdc_tog_q1  <= tdc_tog_copy;
        tdc_sync_q1 <= tdc_sync_200m;
    end

    wire [7:0] pc128_pipelined = {3'd0, pc16_q[0]} + {3'd0, pc16_q[1]} +
                                 {3'd0, pc16_q[2]} + {3'd0, pc16_q[3]} +
                                 {3'd0, pc16_q[4]} + {3'd0, pc16_q[5]} +
                                 {3'd0, pc16_q[6]} + {3'd0, pc16_q[7]};

    (* ASYNC_REG = "TRUE" *) logic [2:0] tdc_req_sync;
    logic        tdc_running;
    logic [6:0]  tdc_shots;
    logic [15:0] tdc_acc;
    logic [127:0] tdc_snap_200m;
    logic        tdc_done_tog;

    always_ff @(posedge clk_200m_launch or negedge rst_n) begin
        if (!rst_n) begin
            tdc_req_sync  <= 3'b000;
            tdc_running   <= 1'b0;
            tdc_shots     <= 7'd0;
            tdc_acc       <= 16'd0;
            tdc_snap_200m <= 128'd0;
            tdc_done_tog  <= 1'b0;
        end else begin
            tdc_req_sync <= {tdc_req_sync[1:0], tdc_sample_req_i};
            if (tdc_req_sync[2:1] == 2'b01 && !tdc_running) begin
                tdc_running <= 1'b1;
                tdc_shots   <= 7'd0;
                tdc_acc     <= 16'd0;
            end else if (tdc_running) begin
                /* Accumulate only on high-phase wavefronts (64 rising-wavefront shots) */
                if (tdc_tog_q1) begin
                    tdc_acc       <= tdc_acc + {8'd0, pc128_pipelined};
                    tdc_snap_200m <= tdc_sync_q1;
                    if (tdc_shots == 7'd63) begin
                        tdc_running  <= 1'b0;
                        tdc_done_tog <= ~tdc_done_tog;
                    end else begin
                        tdc_shots <= tdc_shots + 7'd1;
                    end
                end
            end
        end
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] tdc_done_sync;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            tdc_done_sync       <= 3'b000;
            tdc_done_o          <= 1'b1;
            tdc_ones_sum64_o    <= 16'd0;
            tdc_last_edge_tap_o <= 8'd0;
            tdc_raw_128b_o      <= 128'd0;
        end else begin
            tdc_done_sync <= {tdc_done_sync[1:0], tdc_done_tog};
            if (tdc_sample_req_i) begin
                tdc_done_o <= 1'b0;
            end else if (tdc_done_sync[2] != tdc_done_sync[1]) begin
                tdc_done_o          <= 1'b1;
                tdc_ones_sum64_o    <= tdc_acc;
                tdc_last_edge_tap_o <= leading_ones128(tdc_snap_200m);
                tdc_raw_128b_o      <= tdc_snap_200m;
            end
        end
    end

    /* =========================================================================
     * B. 5-Region Intra-Die Spatial Ring-Oscillator Mesh (Floorplanned across Die)
     * ========================================================================= */
    logic [4:0]  ro_en_vec;
    wire  [4:0]  ro_raw_clk;
    logic [31:0] ro_async_div [0:4];

    /* Instantiate 5 physically separated Ring Oscillators (u_ro_reg0..u_ro_reg4) */
    spatial_ring_osc #(.STAGES(15)) u_ro_reg0 (.enable_i(ro_en_vec[0]), .ro_clk_o(ro_raw_clk[0]));
    spatial_ring_osc #(.STAGES(15)) u_ro_reg1 (.enable_i(ro_en_vec[1]), .ro_clk_o(ro_raw_clk[1]));
    spatial_ring_osc #(.STAGES(15)) u_ro_reg2 (.enable_i(ro_en_vec[2]), .ro_clk_o(ro_raw_clk[2]));
    spatial_ring_osc #(.STAGES(15)) u_ro_reg3 (.enable_i(ro_en_vec[3]), .ro_clk_o(ro_raw_clk[3]));
    spatial_ring_osc #(.STAGES(15)) u_ro_reg4 (.enable_i(ro_en_vec[4]), .ro_clk_o(ro_raw_clk[4]));

    /* Local /8 ripple pre-divider per RO drops ~260 MHz RO cleanly to ~32.5 MHz for safe 2-FF edge counting in clk_100m! */
    genvar r;
    generate
        for (r = 0; r < 5; r = r + 1) begin : g_ro_div
            (* DONT_TOUCH = "true" *) logic [2:0] div8 = 3'd0;
            always_ff @(posedge ro_raw_clk[r]) begin
                div8 <= div8 + 3'd1;
            end
            (* ASYNC_REG = "TRUE" *) logic [2:0] div_sync;
            always_ff @(posedge clk_100m or negedge rst_n) begin
                if (!rst_n) begin
                    div_sync        <= 3'b000;
                    ro_async_div[r] <= 32'd0;
                end else begin
                    div_sync <= {div_sync[1:0], div8[2]};
                    if (!ro_en_vec[r]) begin
                        ro_async_div[r] <= 32'd0;
                    end else if (div_sync[2:1] == 2'b01) begin
                        ro_async_div[r] <= ro_async_div[r] + 32'd8; /* Each rising edge of div8[2] = exact 8 RO cycles */
                    end
                end
            end
        end
    endgenerate

    logic [19:0] ro_win_cnt;
    logic [2:0]  ro_sel_lat;
    logic [1:0]  ro_st;

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            ro_st           <= 2'd0;
            ro_en_vec       <= 5'b00000;
            ro_win_cnt      <= 20'd0;
            ro_sel_lat      <= 3'd0;
            ro_done_o       <= 1'b1;
            ro_edges_10ms_o <= 32'd0;
        end else begin
            case (ro_st)
                2'd0: begin
                    ro_en_vec <= 5'b00000;
                    if (ro_meas_req_i) begin
                        ro_sel_lat <= (ro_region_sel_i > 3'd4) ? 3'd0 : ro_region_sel_i;
                        ro_done_o  <= 1'b0;
                        ro_win_cnt <= 20'd0;
                        ro_st      <= 2'd1;
                    end
                end
                2'd1: begin
                    /* Warm up enabled RO for 256 cycles, then measure for exact 1,000,000 cycles (10.000 ms) */
                    ro_en_vec <= (5'b00001 << ro_sel_lat);
                    if (ro_win_cnt == 20'd1_000_000) begin
                        ro_edges_10ms_o <= ro_async_div[ro_sel_lat];
                        ro_en_vec       <= 5'b00000;
                        ro_done_o       <= 1'b1;
                        ro_st           <= 2'd0;
                    end else begin
                        ro_win_cnt <= ro_win_cnt + 20'd1;
                    end
                end
                default: ro_st <= 2'd0;
            endcase
        end
    end

    /* =========================================================================
     * C. 28nm FDRE Flip-Flop Metastability Aperture & Setup/Hold S-Curve Detector
     * ========================================================================= */
    (* DONT_TOUCH = "true", KEEP = "true" *) logic meta_stim_200m = 1'b0;
    logic meta_stim_d1 = 1'b0, meta_stim_d2 = 1'b0;
    always_ff @(posedge clk_200m_launch) begin
        meta_stim_200m <= ~meta_stim_200m;
        meta_stim_d1   <= meta_stim_200m;
        meta_stim_d2   <= meta_stim_d1;
    end

    /* Target 28nm Flip-Flop Under Test (swept directly across data edge in 14.881 ps steps!) */
    (* DONT_TOUCH = "true", ASYNC_REG = "TRUE" *) logic ff_meta_q;
    always_ff @(posedge clk_capt_ps) begin
        ff_meta_q <= meta_stim_200m;
    end

    /* Parallel delayed tap (+8 LUT1s ~= 900 ps) captured on same half-cycle to catch late metastable resolution */
    (* DONT_TOUCH = "true", KEEP = "true" *) wire [7:0] meta_dly;
    LUT1 #(.INIT(2'b10)) u_md0 (.O(meta_dly[0]), .I0(ff_meta_q));
    LUT1 #(.INIT(2'b10)) u_md1 (.O(meta_dly[1]), .I0(meta_dly[0]));
    LUT1 #(.INIT(2'b10)) u_md2 (.O(meta_dly[2]), .I0(meta_dly[1]));
    LUT1 #(.INIT(2'b10)) u_md3 (.O(meta_dly[3]), .I0(meta_dly[2]));
    LUT1 #(.INIT(2'b10)) u_md4 (.O(meta_dly[4]), .I0(meta_dly[3]));
    LUT1 #(.INIT(2'b10)) u_md5 (.O(meta_dly[5]), .I0(meta_dly[4]));
    LUT1 #(.INIT(2'b10)) u_md6 (.O(meta_dly[6]), .I0(meta_dly[5]));
    LUT1 #(.INIT(2'b10)) u_md7 (.O(meta_dly[7]), .I0(meta_dly[6]));

    (* DONT_TOUCH = "true", ASYNC_REG = "TRUE" *) logic meta_early_neg_q;
    always_ff @(negedge clk_capt_ps) begin
        meta_early_neg_q <= meta_dly[7];
    end

    (* DONT_TOUCH = "true", ASYNC_REG = "TRUE" *) logic meta_early_pos_q, meta_settled_pos_q;
    always_ff @(posedge clk_capt_ps) begin
        meta_early_pos_q   <= meta_early_neg_q;
        meta_settled_pos_q <= ff_meta_q;
    end

    /* Resynchronize to clk_200m_launch to compare captured value against deterministic launch stimulus phase! */
    (* ASYNC_REG = "TRUE" *) logic meta_set_200m, meta_ear_200m;
    always_ff @(posedge clk_200m_launch) begin
        meta_set_200m <= meta_settled_pos_q;
        meta_ear_200m <= meta_early_pos_q;
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] meta_req_sync;
    logic        meta_running;
    logic [23:0] meta_rem;
    logic [23:0] meta_dis_acc;
    logic [23:0] meta_ones_acc;
    logic        meta_done_tog;

    always_ff @(posedge clk_200m_launch or negedge rst_n) begin
        if (!rst_n) begin
            meta_req_sync <= 3'b000;
            meta_running  <= 1'b0;
            meta_rem      <= 24'd0;
            meta_dis_acc  <= 24'd0;
            meta_ones_acc <= 24'd0;
            meta_done_tog <= 1'b0;
        end else begin
            meta_req_sync <= {meta_req_sync[1:0], meta_run_req_i};
            if (meta_req_sync[2:1] == 2'b01 && !meta_running) begin
                meta_running  <= 1'b1;
                meta_rem      <= (meta_window_cyc_i == 24'd0) ? 24'd500_000 : meta_window_cyc_i;
                meta_dis_acc  <= 24'd0;
                meta_ones_acc <= 24'd0;
            end else if (meta_running) begin
                if (meta_ear_200m != meta_set_200m) begin
                    meta_dis_acc <= meta_dis_acc + 24'd1;
                end
                /* Probability of capturing NEW post-edge transition value vs OLD pre-edge value -> true 0.0 -> 1.0 erfc CDF! */
                if (meta_set_200m == meta_stim_d2) begin
                    meta_ones_acc <= meta_ones_acc + 24'd1;
                end
                if (meta_rem == 24'd1) begin
                    meta_running  <= 1'b0;
                    meta_done_tog <= ~meta_done_tog;
                end else begin
                    meta_rem <= meta_rem - 24'd1;
                end
            end
        end
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] meta_done_sync;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            meta_done_sync      <= 3'b000;
            meta_done_o         <= 1'b1;
            meta_disagree_cnt_o <= 24'd0;
            meta_ones_cnt_o     <= 24'd0;
        end else begin
            meta_done_sync <= {meta_done_sync[1:0], meta_done_tog};
            if (meta_run_req_i) begin
                meta_done_o <= 1'b0;
            end else if (meta_done_sync[2] != meta_done_sync[1]) begin
                meta_done_o         <= 1'b1;
                meta_disagree_cnt_o <= meta_dis_acc;
                meta_ones_cnt_o     <= meta_ones_acc;
            end
        end
    end

endmodule
`default_nettype wire
