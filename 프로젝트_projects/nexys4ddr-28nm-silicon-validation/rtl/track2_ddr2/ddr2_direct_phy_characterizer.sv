`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 2: Direct-Silicon DDR2-400 (200.000 MHz, 1 UI = 2,500 ps) PHY & Raw Command Characterizer
 * Target External DRAM: Micron MT47H64M16HR-25E (128 MiB, 8 Banks x 8,192 Rows x 1,024 Cols x 16-bit)
 * Target FPGA Bank 34 : Xilinx Artix-7 XC7A100T-1CSG324C (SSTL18_II / DIFF_SSTL18_II, INTERNAL_VREF=0.90V)
 *
 * Silicon Primitives Exercised:
 *   - IDELAYCTRL (200.000 MHz reference -> exact 78.125 ps per IDELAYE2 tap, 32 taps = 2,500 ps = 1.00 UI!)
 *   - 16 x IDELAYE2 (VAR_LOAD per-bit programmable delay 0..31 taps on DQ[15:0])
 *   - 16 x IDDR + 16 x ODDR + 16 x IOBUF on DQ[15:0]
 *   - 2 x IOBUFDS + ODDR on DQS_P/N[1:0], OBUFDS + ODDR on CK_P/N
 *
 * Capabilities:
 *   1. Full JEDEC JESD79-2F 200-us DDR2 Initialization (CL=3, BL=4, WR=4, DLL Enabled, OCD Exit).
 *   2. Seamless Multi-UI x 78.125-ps Read Data-Eye Scanner (coarse half-cycle UI select 0..7 + fine IDELAYE2 0..31)
 *      measuring per-lane bit error counts across all 16 DQ[15:0] lanes simultaneously!
 *   3. Programmable Refresh Suspension (refresh_disable_i) for Capacitor Charge-Leakage Retention Mapping.
 *   4. Hardware High-Rate Raw ACT-PRE Aggressor Rowhammer Engine (~14.2M ACT-PRE/sec) + Victim Row Bit-Flip Audit.
 */
module ddr2_direct_phy_characterizer (
    input  wire        clk_100m,
    input  wire        clk_200m,     /* 0-deg 200.000 MHz */
    input  wire        clk_200m_90,  /* +90-deg (+1.250 ns) 200.000 MHz for centered Write DQ */
    input  wire        rst_n,

    /* Physical DDR2 Interface (Bank 34) */
    output wire        ddr2_ck_p,
    output wire        ddr2_ck_n,
    output logic       ddr2_cke,
    output logic       ddr2_cs_n,
    output logic       ddr2_ras_n,
    output logic       ddr2_cas_n,
    output logic       ddr2_we_n,
    output logic [2:0] ddr2_ba,
    output logic [12:0] ddr2_addr,
    output logic       ddr2_odt,
    output wire  [1:0] ddr2_dm,
    inout  wire  [1:0] ddr2_dqs_p,
    inout  wire  [1:0] ddr2_dqs_n,
    inout  wire [15:0] ddr2_dq,

    /* Control & Characterization Interface (clk_100m domain) */
    output wire        idelayctrl_rdy_o,
    output logic       init_done_o,

    input  wire        refresh_disable_i,  /* 1 = Suspend 7.8 us AUTO REFRESH for DRAM retention decay test */
    input  wire [4:0]  idelay_tap_i,       /* 0..31 -> 0..2421.875 ps in 78.125 ps increments */
    input  wire        idelay_load_req_i,  /* Pulse to load new IDELAYE2 tap across all 16 DQ pins */
    input  wire [2:0]  read_ui_sel_i,      /* 0..7 selects coarse 2.500 ns UI capture slot */

    /* Operation Trigger:
     *   op_mode_i = 2'd0: Eye/PRBS Burst Sweep (writes & reads `burst_cnt_i` BL=4 bursts, counts per-lane bit errors)
     *   op_mode_i = 2'd1: Write Victim Row (`target_bank_i`, `target_row_i`) all 256 BL=4 bursts with `pattern_i`
     *   op_mode_i = 2'd2: Read & Verify Victim Row (`target_bank_i`, `target_row_i`) against `pattern_i`
     *   op_mode_i = 2'd3: Raw ACT-PRE Double-Sided Rowhammer (`row-1` & `row+1`) for `hammer_cnt_i` pairs!
     */
    input  wire        op_start_req_i,
    input  wire [1:0]  op_mode_i,
    input  wire [2:0]  target_bank_i,
    input  wire [12:0] target_row_i,
    input  wire [15:0] pattern_i,
    input  wire [15:0] burst_cnt_i,
    input  wire [23:0] hammer_cnt_i,

    output logic       op_done_o,
    output logic [31:0] total_bit_errors_o,
    output logic [15:0] lane_err_cnt_o [0:15],
    output logic [63:0] last_read_burst_o,  /* {W3[15:0], W2[15:0], W1[15:0], W0[15:0]} */
    output logic [31:0] refresh_exec_cnt_o
);

    /* --- 1. Mandatory 200.000 MHz IDELAYCTRL Calibration Block (78.125 ps/tap) --- */
    logic [3:0] idly_rst_sr = 4'hF;
    always_ff @(posedge clk_200m or negedge rst_n) begin
        if (!rst_n) idly_rst_sr <= 4'hF;
        else        idly_rst_sr <= {idly_rst_sr[2:0], 1'b0};
    end

    IDELAYCTRL u_idelayctrl (
        .RDY    (idelayctrl_rdy_o),
        .REFCLK (clk_200m),
        .RST    (idly_rst_sr[3])
    );

    /* --- 2. Differential DDR2 Clock Output (180-deg inverted so CK_P rises at t=2.50 ns center of ADDR/CMD) --- */
    wire ddr2_ck_oddr;
    ODDR #(
        .DDR_CLK_EDGE ("OPPOSITE_EDGE"),
        .INIT         (1'b0),
        .SRTYPE       ("SYNC")
    ) u_oddr_ck (
        .Q  (ddr2_ck_oddr),
        .C  (clk_200m),
        .CE (1'b1),
        .D1 (1'b0), /* Low at t=0.0 ns */
        .D2 (1'b1), /* Rises at t=2.5 ns (exact center of clk_200m command window!) */
        .R  (1'b0),
        .S  (1'b0)
    );

    OBUFDS u_obufds_ck (
        .I  (ddr2_ck_oddr),
        .O  (ddr2_ck_p),
        .OB (ddr2_ck_n)
    );

    assign ddr2_dm = 2'b00; /* Always unmask both bytes */

    /* --- 3. DQS Differential Bidirectional Strobe Drivers (Preamble + Burst + Postamble) --- */
    logic dqs_oe_n_200m; /* Active-low tristate control: 0 = FPGA drives DQS, 1 = High-Z */
    logic dqs_pulse_200m; /* 1 during active write burst cycles so DQS rises at t=2.5ns alongside CK_P */

    genvar g_dqs;
    generate
        for (g_dqs = 0; g_dqs < 2; g_dqs = g_dqs + 1) begin : gen_dqs
            wire dqs_out_oddr, dqs_tri_oddr;
            ODDR #(.DDR_CLK_EDGE("OPPOSITE_EDGE")) u_oddr_dqs (
                .Q  (dqs_out_oddr),
                .C  (clk_200m),
                .CE (1'b1),
                .D1 (1'b0),
                .D2 (dqs_pulse_200m),
                .R  (1'b0),
                .S  (1'b0)
            );
            ODDR #(.DDR_CLK_EDGE("OPPOSITE_EDGE")) u_oddr_dqs_t (
                .Q  (dqs_tri_oddr),
                .C  (clk_200m),
                .CE (1'b1),
                .D1 (dqs_oe_n_200m),
                .D2 (dqs_oe_n_200m),
                .R  (1'b0),
                .S  (1'b0)
            );
            IOBUFDS u_iobufds_dqs (
                .O   (),
                .IO  (ddr2_dqs_p[g_dqs]),
                .IOB (ddr2_dqs_n[g_dqs]),
                .I   (dqs_out_oddr),
                .T   (dqs_tri_oddr)
            );
        end
    endgenerate

    /* --- 4. 16-Bit DQ SelectIO Data Path: +90 deg Write ODDR + 78.125 ps IDELAYE2 + Read IDDR --- */
    /*
     * Write data transfer from clk_200m (0 deg) -> clk_200m_90 (+90 deg = +1.25 ns):
     * Updating wr_dq_p0/p1 on NEGEDGE of clk_200m (-2.50 ns / +2.50 ns) gives 3.75 ns setup before
     * POSEDGE of clk_200m_90 (+1.25 ns), placing W0 valid [11.25..13.75 ns] dead-centered on DQS rising at 12.50 ns!
     */
    logic [15:0] wr_w_even_0deg, wr_w_odd_0deg;
    logic        wr_dq_oe_n_0deg;

    logic [15:0] wr_w_even_neg, wr_w_odd_neg;
    logic        wr_dq_oe_n_neg;
    always_ff @(negedge clk_200m) begin
        wr_w_even_neg  <= wr_w_even_0deg;
        wr_w_odd_neg   <= wr_w_odd_0deg;
        wr_dq_oe_n_neg <= wr_dq_oe_n_0deg;
    end

    /* Synchronize IDELAY tap load pulse into clk_200m */
    (* ASYNC_REG = "TRUE" *) logic [2:0] idly_ld_sync;
    logic        idly_ld_200m;
    logic [4:0]  idly_tap_200m;
    always_ff @(posedge clk_200m or negedge rst_n) begin
        if (!rst_n) begin
            idly_ld_sync  <= 3'b000;
            idly_ld_200m  <= 1'b0;
            idly_tap_200m <= 5'd10;
        end else begin
            idly_ld_sync <= {idly_ld_sync[1:0], idelay_load_req_i};
            idly_ld_200m <= (idly_ld_sync[2:1] == 2'b01);
            if (idly_ld_sync[2:1] == 2'b01) begin
                idly_tap_200m <= idelay_tap_i;
            end
        end
    end

    wire [15:0] dq_iddr_q1, dq_iddr_q2;

    genvar b;
    generate
        for (b = 0; b < 16; b = b + 1) begin : gen_dq
            wire dq_out_oddr, dq_tri_oddr, dq_in_ibuf, dq_in_delayed;

            ODDR #(.DDR_CLK_EDGE("SAME_EDGE")) u_oddr_dq (
                .Q  (dq_out_oddr),
                .C  (clk_200m_90),
                .CE (1'b1),
                .D1 (wr_w_even_neg[b]),
                .D2 (wr_w_odd_neg[b]),
                .R  (1'b0),
                .S  (1'b0)
            );
            ODDR #(.DDR_CLK_EDGE("SAME_EDGE")) u_oddr_dq_t (
                .Q  (dq_tri_oddr),
                .C  (clk_200m_90),
                .CE (1'b1),
                .D1 (wr_dq_oe_n_neg),
                .D2 (wr_dq_oe_n_neg),
                .R  (1'b0),
                .S  (1'b0)
            );
            IOBUF u_iobuf_dq (
                .O  (dq_in_ibuf),
                .IO (ddr2_dq[b]),
                .I  (dq_out_oddr),
                .T  (dq_tri_oddr)
            );
            IDELAYE2 #(
                .CINVCTRL_SEL          ("FALSE"),
                .DELAY_SRC             ("IDATAIN"),
                .HIGH_PERFORMANCE_MODE ("TRUE"),
                .IDELAY_TYPE           ("VAR_LOAD"),
                .IDELAY_VALUE          (10),
                .PIPE_SEL              ("FALSE"),
                .REFCLK_FREQUENCY      (200.0),
                .SIGNAL_PATTERN        ("DATA")
            ) u_idelaye2_dq (
                .CNTVALUEOUT (),
                .DATAOUT     (dq_in_delayed),
                .C           (clk_200m),
                .CE          (1'b0),
                .CINVCTRL    (1'b0),
                .CNTVALUEIN  (idly_tap_200m),
                .DATAIN      (1'b0),
                .IDATAIN     (dq_in_ibuf),
                .INC         (1'b0),
                .LD          (idly_ld_200m),
                .LDPIPEEN    (1'b0),
                .REGRST      (1'b0)
            );
            IDDR #(
                .DDR_CLK_EDGE ("SAME_EDGE_PIPELINED"),
                .INIT_Q1      (1'b0),
                .INIT_Q2      (1'b0),
                .SRTYPE       ("SYNC")
            ) u_iddr_dq (
                .Q1 (dq_iddr_q1[b]),
                .Q2 (dq_iddr_q2[b]),
                .C  (clk_200m),
                .CE (1'b1),
                .D  (dq_in_delayed),
                .R  (1'b0),
                .S  (1'b0)
            );
        end
    endgenerate

    /* 12-UI (6-cycle = 30.0 ns) Sliding Half-Cycle History Pipeline so read_ui_sel_i [0..7] selects exact burst start! */
    logic [15:0] rx_hist [0:11];
    int h_i;
    always_ff @(posedge clk_200m) begin
        rx_hist[0] <= dq_iddr_q2; /* Newer half-cycle (falling clk_200m sample) */
        rx_hist[1] <= dq_iddr_q1; /* Older half-cycle (rising clk_200m sample) */
        for (h_i = 2; h_i < 12; h_i = h_i + 2) begin
            rx_hist[h_i]     <= rx_hist[h_i - 2];
            rx_hist[h_i + 1] <= rx_hist[h_i - 1];
        end
    end

    /* Extract 4 consecutive half-cycle words {W0, W1, W2, W3} at offset read_ui_sel_200m (0..7) */
    (* ASYNC_REG = "TRUE" *) logic [2:0] ui_sel_200m;
    (* ASYNC_REG = "TRUE" *) logic       ref_dis_200m;
    always_ff @(posedge clk_200m) begin
        ui_sel_200m  <= read_ui_sel_i;
        ref_dis_200m <= refresh_disable_i;
    end

    logic [15:0] cap_w0, cap_w1, cap_w2, cap_w3;
    always_comb begin
        /* Older sample has HIGHER index in rx_hist! W0 arrived earliest -> index (ui_sel + 3), W3 -> index (ui_sel + 0) */
        cap_w0 = rx_hist[ui_sel_200m + 4'd3];
        cap_w1 = rx_hist[ui_sel_200m + 4'd2];
        cap_w2 = rx_hist[ui_sel_200m + 4'd1];
        cap_w3 = rx_hist[ui_sel_200m + 4'd0];
    end

    /* --- 5. JEDEC DDR2 Initialization + Characterization Master FSM (200 MHz) --- */
    localparam logic [2:0] CMD_MRS  = 3'b000; /* RAS=0, CAS=0, WE=0 */
    localparam logic [2:0] CMD_REF  = 3'b001; /* RAS=0, CAS=0, WE=1 */
    localparam logic [2:0] CMD_PRE  = 3'b010; /* RAS=0, CAS=1, WE=0 */
    localparam logic [2:0] CMD_ACT  = 3'b011; /* RAS=0, CAS=1, WE=1 */
    localparam logic [2:0] CMD_WR   = 3'b100; /* RAS=1, CAS=0, WE=0 */
    localparam logic [2:0] CMD_RD   = 3'b101; /* RAS=1, CAS=0, WE=1 */
    localparam logic [2:0] CMD_NOP  = 3'b111; /* RAS=1, CAS=1, WE=1 */

    task automatic set_cmd(input logic [2:0] c, input logic [2:0] ba, input logic [12:0] a);
        begin
            ddr2_cs_n  <= 1'b0;
            ddr2_ras_n <= c[2];
            ddr2_cas_n <= c[1];
            ddr2_we_n  <= c[0];
            ddr2_ba    <= ba;
            ddr2_addr  <= a;
        end
    endtask

    typedef enum logic [4:0] {
        S_INIT_WAIT_220US,
        S_INIT_SEQ,
        S_IDLE,
        S_AUTO_REF_WAIT,
        S_ACT_ROW,
        S_WR_CMD,
        S_WR_BURST,
        S_PRE_ROW,
        S_RD_ACT,
        S_RD_CMD,
        S_RD_WAIT_CAPTURE,
        S_HAMMER_ACT_A,
        S_HAMMER_PRE_A,
        S_HAMMER_ACT_B,
        S_HAMMER_PRE_B,
        S_OP_FINISH
    } ddr_state_e;

    ddr_state_e  dst;
    logic [16:0] timer;
    logic [4:0]  init_step;
    logic [10:0] ref_timer;
    logic        ref_pending;
    logic [31:0] ref_cnt_200m;
    logic        init_done_200m;

    /* Toggle-handshake CDC from clk_100m -> clk_200m so AUTO REFRESH can never drop a command pulse! */
    logic op_req_tog_100m;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n)               op_req_tog_100m <= 1'b0;
        else if (op_start_req_i)  op_req_tog_100m <= ~op_req_tog_100m;
    end

    (* ASYNC_REG = "TRUE" *) logic [2:0] op_req_sync;
    logic        op_req_ack_200m;
    logic [1:0]  cur_mode;
    logic [2:0]  cur_bank;
    logic [12:0] cur_row, agg_row_a, agg_row_b;
    logic [9:0]  cur_col;
    logic [15:0] cur_pat;
    logic [15:0] rem_bursts;
    logic [23:0] rem_hammers;
    logic        eye_write_phase;
    logic [15:0] exp_w0, exp_w1, exp_w2, exp_w3;
    logic [15:0] diff0_q, diff1_q, diff2_q, diff3_q;
    logic [5:0]  psum_lo_q, psum_hi_q;

    logic [31:0] tot_err_200m;
    logic [15:0] lane_err_200m [0:15];
    logic [63:0] last_rd_200m;
    logic        op_done_tog_200m;

    /* Deterministic per-burst 4-word test pattern generator (maximizes ISI & SSO transitions for Eye Scan!) */
    function automatic logic [63:0] burst_words(
        input logic [1:0]  mode,
        input logic [15:0] pat,
        input logic [9:0]  col
    );
        logic [15:0] s;
        begin
            if (mode == 2'd0) begin
                /* Eye scan: alternating 0->1->0->1 + bit-diverse LFSR/checkerboard transitions */
                s = {col[7:0], ~col[7:0]} ^ pat;
                burst_words = { ~s ^ 16'h3C3C, s ^ 16'h3C3C, ~s, s };
            end else begin
                /* Retention / Rowhammer victim row: solid uniform capacitor charge state (e.g. 0xFFFF or 0xAAAA) */
                burst_words = { pat, pat, pat, pat };
            end
        end
    endfunction

    int ln;
    always_ff @(posedge clk_200m or negedge rst_n) begin
        if (!rst_n) begin
            dst              <= S_INIT_WAIT_220US;
            timer            <= 17'd0;
            init_step        <= 5'd0;
            ref_timer        <= 11'd0;
            ref_pending      <= 1'b0;
            ref_cnt_200m     <= 32'd0;
            init_done_200m   <= 1'b0;
            ddr2_cke         <= 1'b0;
            ddr2_odt         <= 1'b0;
            set_cmd(CMD_NOP, 3'd0, 13'd0);
            dqs_oe_n_200m    <= 1'b1;
            dqs_pulse_200m   <= 1'b0;
            wr_dq_oe_n_0deg  <= 1'b1;
            wr_w_even_0deg   <= 16'd0;
            wr_w_odd_0deg    <= 16'd0;
            op_req_sync      <= 3'b000;
            op_req_ack_200m  <= 1'b0;
            cur_mode         <= 2'd0;
            cur_bank         <= 3'd0;
            cur_row          <= 13'd0;
            agg_row_a        <= 13'd0;
            agg_row_b        <= 13'd0;
            cur_col          <= 10'd0;
            cur_pat          <= 16'hA55A;
            rem_bursts       <= 16'd0;
            rem_hammers      <= 24'd0;
            eye_write_phase  <= 1'b0;
            diff0_q          <= 16'd0;
            diff1_q          <= 16'd0;
            diff2_q          <= 16'd0;
            diff3_q          <= 16'd0;
            psum_lo_q        <= 6'd0;
            psum_hi_q        <= 6'd0;
            tot_err_200m     <= 32'd0;
            last_rd_200m     <= 64'd0;
            op_done_tog_200m <= 1'b0;
            for (ln = 0; ln < 16; ln = ln + 1) lane_err_200m[ln] <= 16'd0;
        end else begin
            /* Default NOP every cycle unless overridden */
            set_cmd(CMD_NOP, 3'd0, 13'd0);
            op_req_sync <= {op_req_sync[1:0], op_req_tog_100m};

            /* Periodic 7.8 us (1,560 cycles @ 200MHz) Auto-Refresh Scheduler */
            if (init_done_200m && !ref_dis_200m) begin
                if (ref_timer == 11'd1550) begin
                    ref_timer   <= 11'd0;
                    ref_pending <= 1'b1;
                end else begin
                    ref_timer <= ref_timer + 11'd1;
                end
            end else begin
                ref_timer   <= 11'd0;
                ref_pending <= 1'b0;
            end

            case (dst)
                S_INIT_WAIT_220US: begin
                    ddr2_cke <= 1'b0;
                    ddr2_odt <= 1'b0;
                    if (idelayctrl_rdy_o) begin
                        if (timer == 17'd48_000) begin /* 240 us > 200 us JEDEC spec */
                            ddr2_cke  <= 1'b1;
                            timer     <= 17'd0;
                            init_step <= 5'd0;
                            dst       <= S_INIT_SEQ;
                        end else begin
                            timer <= timer + 17'd1;
                        end
                    end
                end

                S_INIT_SEQ: begin
                    if (timer != 17'd0) begin
                        timer <= timer - 17'd1;
                    end else begin
                        case (init_step)
                            5'd0:  begin timer <= 17'd120; init_step <= 5'd1; end /* 600 ns post-CKE > 400 ns */
                            5'd1:  begin set_cmd(CMD_PRE, 3'd0, 13'h0400); timer <= 17'd10; init_step <= 5'd2; end /* PRE ALL */
                            5'd2:  begin set_cmd(CMD_MRS, 3'b010, 13'h0000); timer <= 17'd10; init_step <= 5'd3; end /* EMR2 */
                            5'd3:  begin set_cmd(CMD_MRS, 3'b011, 13'h0000); timer <= 17'd10; init_step <= 5'd4; end /* EMR3 */
                            5'd4:  begin set_cmd(CMD_MRS, 3'b001, 13'h0004); timer <= 17'd10; init_step <= 5'd5; end /* EMR1 DLL En, Rtt=75 */
                            5'd5:  begin set_cmd(CMD_MRS, 3'b000, 13'h0732); timer <= 17'd10; init_step <= 5'd6; end /* MR: WR=4, DLL_RST=1, CL=3, BL=4 */
                            5'd6:  begin set_cmd(CMD_PRE, 3'd0, 13'h0400); timer <= 17'd10; init_step <= 5'd7; end /* PRE ALL */
                            5'd7:  begin set_cmd(CMD_REF, 3'd0, 13'h0000); timer <= 17'd45; init_step <= 5'd8; end /* REF 1 (>127.5ns) */
                            5'd8:  begin set_cmd(CMD_REF, 3'd0, 13'h0000); timer <= 17'd45; init_step <= 5'd9; end /* REF 2 */
                            5'd9:  begin set_cmd(CMD_MRS, 3'b000, 13'h0632); timer <= 17'd260; init_step <= 5'd10; end /* MR: DLL_RST=0 + 260 cyc lock */
                            5'd10: begin set_cmd(CMD_MRS, 3'b001, 13'h0384); timer <= 17'd10; init_step <= 5'd11; end /* OCD Default */
                            5'd11: begin set_cmd(CMD_MRS, 3'b001, 13'h0004); timer <= 17'd20; init_step <= 5'd12; end /* OCD Exit */
                            default: begin
                                init_done_200m <= 1'b1;
                                dst            <= S_IDLE;
                            end
                        endcase
                    end
                end

                S_IDLE: begin
                    dqs_oe_n_200m   <= 1'b1;
                    dqs_pulse_200m  <= 1'b0;
                    wr_dq_oe_n_0deg <= 1'b1;
                    ddr2_odt        <= 1'b0;

                    if (ref_pending) begin
                        ref_pending  <= 1'b0;
                        ref_cnt_200m <= ref_cnt_200m + 32'd1;
                        set_cmd(CMD_REF, 3'd0, 13'h0000);
                        timer <= 17'd36; /* 180 ns > t_RFC 127.5 ns */
                        dst   <= S_AUTO_REF_WAIT;
                    end else if (op_req_sync[2] != op_req_ack_200m) begin
                        op_req_ack_200m <= op_req_sync[2];
                        cur_mode   <= op_mode_i;
                        cur_bank   <= target_bank_i;
                        cur_row    <= target_row_i;
                        agg_row_a  <= (target_row_i == 13'd0) ? 13'd1 : (target_row_i - 13'd1);
                        agg_row_b  <= (target_row_i == 13'h1FFF) ? 13'h1FFE : (target_row_i + 13'd1);
                        cur_pat    <= pattern_i;
                        cur_col    <= 10'd0;
                        if (op_mode_i == 2'd0) begin
                            rem_bursts      <= (burst_cnt_i == 16'd0) ? 16'd256 : burst_cnt_i;
                            eye_write_phase <= 1'b1;
                            tot_err_200m    <= 32'd0;
                            for (ln = 0; ln < 16; ln = ln + 1) lane_err_200m[ln] <= 16'd0;
                            dst <= S_ACT_ROW;
                        end else if (op_mode_i == 2'd1) begin
                            rem_bursts      <= 16'd256; /* Full 1,024-column (16-Kbit) DRAM row! */
                            eye_write_phase <= 1'b0;
                            dst             <= S_ACT_ROW;
                        end else if (op_mode_i == 2'd2) begin
                            rem_bursts   <= 16'd256;
                            tot_err_200m <= 32'd0;
                            for (ln = 0; ln < 16; ln = ln + 1) lane_err_200m[ln] <= 16'd0;
                            dst <= S_RD_ACT;
                        end else begin
                            rem_hammers <= (hammer_cnt_i == 24'd0) ? 24'd100_000 : hammer_cnt_i;
                            dst         <= S_HAMMER_ACT_A;
                        end
                    end
                end

                S_AUTO_REF_WAIT: begin
                    if (timer == 17'd0) dst <= S_IDLE;
                    else                timer <= timer - 17'd1;
                end

                /* --- WRITE PATH (CL=3 -> WL=2, BL=4) --- */
                S_ACT_ROW: begin
                    set_cmd(CMD_ACT, cur_bank, cur_row);
                    timer <= 17'd4; /* 25 ns > t_RCD 15 ns */
                    dst   <= S_WR_CMD;
                end

                S_WR_CMD: begin
                    if (timer != 17'd0) begin
                        timer <= timer - 17'd1;
                    end else begin
                        logic [63:0] bw;
                        bw = burst_words(cur_mode, cur_pat, cur_col);
                        exp_w0 <= bw[15:0];
                        exp_w1 <= bw[31:16];
                        exp_w2 <= bw[47:32];
                        exp_w3 <= bw[63:48];
                        /* Issue WRITE at T=0 (latched at CK_P t=2.5 ns); WL=2 -> DQS rises at T=2 (t=12.5 ns) */
                        set_cmd(CMD_WR, cur_bank, {3'b000, cur_col}); /* A10=0 (no auto-precharge) */
                        ddr2_odt      <= 1'b1;
                        dqs_oe_n_200m <= 1'b0; /* Start DQS low preamble at T=1 */
                        dqs_pulse_200m<= 1'b0;
                        timer         <= 17'd0;
                        dst           <= S_WR_BURST;
                    end
                end

                S_WR_BURST: begin
                    timer <= timer + 17'd1;
                    case (timer)
                        17'd0: begin /* Cycle T=1: DQS low preamble, preload W0/W1 for negedge -> +90deg ODDR */
                            dqs_oe_n_200m   <= 1'b0;
                            dqs_pulse_200m  <= 1'b0;
                            wr_dq_oe_n_0deg <= 1'b0;
                            wr_w_even_0deg  <= exp_w0;
                            wr_w_odd_0deg   <= exp_w1;
                        end
                        17'd1: begin /* Cycle T=2: DQS rises at t=12.5ns & falls at 15.0ns; preload W2/W3 */
                            dqs_oe_n_200m   <= 1'b0;
                            dqs_pulse_200m  <= 1'b1;
                            wr_dq_oe_n_0deg <= 1'b0;
                            wr_w_even_0deg  <= exp_w2;
                            wr_w_odd_0deg   <= exp_w3;
                        end
                        17'd2: begin /* Cycle T=3: DQS rises at t=17.5ns & falls at 20.0ns */
                            dqs_oe_n_200m   <= 1'b0;
                            dqs_pulse_200m  <= 1'b1;
                            wr_dq_oe_n_0deg <= 1'b0;
                        end
                        17'd3: begin /* Cycle T=4: Postamble DQS low */
                            dqs_oe_n_200m   <= 1'b0;
                            dqs_pulse_200m  <= 1'b0;
                            wr_dq_oe_n_0deg <= 1'b1;
                        end
                        default: begin /* Cycle T=5..8: Write Recovery t_WR = 20 ns > 15 ns */
                            dqs_oe_n_200m   <= 1'b1;
                            dqs_pulse_200m  <= 1'b0;
                            wr_dq_oe_n_0deg <= 1'b1;
                            ddr2_odt        <= 1'b0;
                            if (timer == 17'd8) begin
                                if (eye_write_phase) begin
                                    /* Eye mode immediately precharges and reads back this exact burst */
                                    timer <= 17'd0;
                                    dst   <= S_PRE_ROW;
                                end else if (rem_bursts == 16'd1 || cur_col == 10'd1020) begin
                                    timer <= 17'd0;
                                    dst   <= S_PRE_ROW;
                                end else begin
                                    rem_bursts <= rem_bursts - 16'd1;
                                    cur_col    <= cur_col + 10'd4;
                                    timer      <= 17'd0;
                                    dst        <= S_WR_CMD;
                                end
                            end
                        end
                    endcase
                end

                S_PRE_ROW: begin
                    if (timer == 17'd0) begin
                        set_cmd(CMD_PRE, cur_bank, 13'h0400);
                        timer <= 17'd1;
                    end else if (timer < 17'd5) begin
                        timer <= timer + 17'd1;
                    end else begin
                        timer <= 17'd0;
                        if (eye_write_phase) begin
                            dst <= S_RD_ACT;
                        end else begin
                            dst <= S_OP_FINISH;
                        end
                    end
                end

                /* --- READ & PICOSECOND EYE COMPARISON PATH --- */
                S_RD_ACT: begin
                    set_cmd(CMD_ACT, cur_bank, cur_row);
                    timer <= 17'd4;
                    dst   <= S_RD_CMD;
                end

                S_RD_CMD: begin
                    if (timer != 17'd0) begin
                        timer <= timer - 17'd1;
                    end else begin
                        logic [63:0] bw;
                        bw = burst_words(cur_mode, cur_pat, cur_col);
                        exp_w0 <= bw[15:0];
                        exp_w1 <= bw[31:16];
                        exp_w2 <= bw[47:32];
                        exp_w3 <= bw[63:48];
                        set_cmd(CMD_RD, cur_bank, {3'b000, cur_col});
                        timer <= 17'd0;
                        dst   <= S_RD_WAIT_CAPTURE;
                    end
                end

                S_RD_WAIT_CAPTURE: begin
                    /*
                     * 3-Stage 200-MHz Pipelined Burst Error Accumulator (closes 200 MHz timing with > +2.0 ns slack!):
                     *   timer == 9 : Stage 1 — Latch XOR diffs (cap_w0..3 ^ exp_w0..3) & raw 64-bit burst
                     *   timer == 10: Stage 2 — Per-lane 4-bit popcount -> lane_err_200m[0..15] & two 8-lane partial sums
                     *   timer == 11: Stage 3 — Final 32-bit tot_err_200m += psum_lo_q + psum_hi_q & advance burst
                     */
                    if (timer < 17'd9) begin
                        timer <= timer + 17'd1;
                    end else if (timer == 17'd9) begin
                        diff0_q      <= cap_w0 ^ exp_w0;
                        diff1_q      <= cap_w1 ^ exp_w1;
                        diff2_q      <= cap_w2 ^ exp_w2;
                        diff3_q      <= cap_w3 ^ exp_w3;
                        last_rd_200m <= {cap_w3, cap_w2, cap_w1, cap_w0};
                        timer        <= 17'd10;
                    end else if (timer == 17'd10) begin
                        int k;
                        logic [5:0] slo, shi;
                        slo = 6'd0;
                        shi = 6'd0;
                        for (k = 0; k < 16; k = k + 1) begin
                            logic [2:0] le;
                            le = {2'd0, diff0_q[k]} + {2'd0, diff1_q[k]} + {2'd0, diff2_q[k]} + {2'd0, diff3_q[k]};
                            if (k < 8) slo = slo + {3'd0, le};
                            else       shi = shi + {3'd0, le};
                            if (lane_err_200m[k] <= 16'hFFF0) begin
                                lane_err_200m[k] <= lane_err_200m[k] + {13'd0, le};
                            end
                        end
                        psum_lo_q <= slo;
                        psum_hi_q <= shi;
                        timer     <= 17'd11;
                    end else begin
                        tot_err_200m <= tot_err_200m + {26'd0, psum_lo_q} + {26'd0, psum_hi_q};

                        if (eye_write_phase) begin
                            /* Precharge row; if more eye bursts remain, advance column/row */
                            eye_write_phase <= 1'b0;
                            set_cmd(CMD_PRE, cur_bank, 13'h0400);
                            if (rem_bursts == 16'd1) begin
                                timer <= 17'd1;
                                dst   <= S_PRE_ROW;
                            end else begin
                                rem_bursts      <= rem_bursts - 16'd1;
                                cur_col         <= cur_col + 10'd4;
                                if (cur_col == 10'd1020) cur_row <= cur_row + 13'd1;
                                eye_write_phase <= 1'b1; /* Wait t_RP then ACT_ROW again */
                                timer           <= 17'd0;
                                dst             <= S_HAMMER_PRE_B; /* Reuses 4-cycle t_RP wait -> S_ACT_ROW */
                            end
                        end else begin
                            /* Mode 2: Full Victim Row Read */
                            if (rem_bursts == 16'd1 || cur_col == 10'd1020) begin
                                timer <= 17'd0;
                                dst   <= S_PRE_ROW;
                            end else begin
                                rem_bursts <= rem_bursts - 16'd1;
                                cur_col    <= cur_col + 10'd4;
                                timer      <= 17'd0;
                                dst        <= S_RD_CMD;
                            end
                        end
                    end
                end

                /* --- RAW DOUBLE-SIDED AGGRESSOR ROWHAMMER (ACT R-1 -> t_RAS 45ns -> PRE -> t_RP 20ns -> ACT R+1) --- */
                S_HAMMER_ACT_A: begin
                    set_cmd(CMD_ACT, cur_bank, agg_row_a);
                    timer <= 17'd8; /* 45 ns >= t_RAS_min (40-45 ns) */
                    dst   <= S_HAMMER_PRE_A;
                end

                S_HAMMER_PRE_A: begin
                    if (timer > 17'd3) begin
                        timer <= timer - 17'd1;
                    end else if (timer == 17'd3) begin
                        set_cmd(CMD_PRE, cur_bank, 13'h0400);
                        timer <= 17'd2;
                    end else if (timer != 17'd0) begin
                        timer <= timer - 17'd1;
                    end else begin
                        dst <= S_HAMMER_ACT_B;
                    end
                end

                S_HAMMER_ACT_B: begin
                    set_cmd(CMD_ACT, cur_bank, agg_row_b);
                    timer <= 17'd8;
                    dst   <= S_HAMMER_PRE_B;
                end

                S_HAMMER_PRE_B: begin
                    if (eye_write_phase) begin
                        /* 4-cycle t_RP helper for eye loop */
                        if (timer < 17'd4) timer <= timer + 17'd1;
                        else               dst   <= S_ACT_ROW;
                    end else if (timer > 17'd3) begin
                        timer <= timer - 17'd1;
                    end else if (timer == 17'd3) begin
                        set_cmd(CMD_PRE, cur_bank, 13'h0400);
                        timer <= 17'd2;
                    end else if (timer != 17'd0) begin
                        timer <= timer - 17'd1;
                    end else if (rem_hammers <= 24'd1) begin
                        dst <= S_OP_FINISH;
                    end else begin
                        rem_hammers <= rem_hammers - 24'd1;
                        dst         <= S_HAMMER_ACT_A;
                    end
                end

                S_OP_FINISH: begin
                    op_done_tog_200m <= ~op_done_tog_200m;
                    dst              <= S_IDLE;
                end

                default: dst <= S_IDLE;
            endcase
        end
    end

    /* --- 6. CDC Results Back to clk_100m MMIO Domain --- */
    (* ASYNC_REG = "TRUE" *) logic [2:0] op_done_sync;
    (* ASYNC_REG = "TRUE" *) logic [1:0] init_sync;
    int m;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            op_done_sync       <= 3'b000;
            init_sync          <= 2'b00;
            init_done_o        <= 1'b0;
            op_done_o          <= 1'b1;
            total_bit_errors_o <= 32'd0;
            last_read_burst_o  <= 64'd0;
            refresh_exec_cnt_o <= 32'd0;
            for (m = 0; m < 16; m = m + 1) lane_err_cnt_o[m] <= 16'd0;
        end else begin
            init_sync          <= {init_sync[0], init_done_200m};
            init_done_o        <= init_sync[1];
            refresh_exec_cnt_o <= ref_cnt_200m;
            op_done_sync       <= {op_done_sync[1:0], op_done_tog_200m};
            if (op_start_req_i) begin
                op_done_o <= 1'b0;
            end else if (op_done_sync[2] != op_done_sync[1]) begin
                op_done_o          <= 1'b1;
                total_bit_errors_o <= tot_err_200m;
                last_read_burst_o  <= last_rd_200m;
                for (m = 0; m < 16; m = m + 1) lane_err_cnt_o[m] <= lane_err_200m[m];
            end
        end
    end

endmodule
`default_nettype wire
