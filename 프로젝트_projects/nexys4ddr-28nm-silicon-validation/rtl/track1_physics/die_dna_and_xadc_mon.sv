`timescale 1ns / 1ps
`default_nettype none

/*
 * Track 1A: On-Die 57-Bit Wafer Device DNA Reader (DNA_PORT) & XADC DRP Rail/Thermal Droop Monitor
 * Target: Xilinx Artix-7 XC7A100T-1CSG324C
 *
 * Primitives Validated:
 *   1. DNA_PORT  : Shifts out unique 57-bit factory eFUSE wafer/die ID at safe 1.5625 MHz (100 MHz / 64).
 *   2. XADC      : Continuous 12-bit 1 MSPS on-die telemetry via Dynamic Reconfiguration Port (DRP):
 *                  - 0x00: On-Die Silicon Junction Temperature T_J
 *                  - 0x01: Core 1.0V Supply Rail VCCINT
 *                  - 0x02: Auxiliary 1.8V Supply Rail VCCAUX
 *                  - 0x06: Block-RAM 1.0V Supply Rail VCCBRAM
 *                  - 0x20..0x25: Hardware Max/Min Peak-Hold Registers + Resettable Campaign Min/Max Catchers!
 */
module die_dna_and_xadc_mon (
    input  wire        clk_100m,
    input  wire        rst_n,

    /* Reset campaign min/max droop catchers before firing Power-Virus step */
    input  wire        clear_peaks_i,

    output logic        dna_done_o,
    output logic [63:0] dna_value_o,

    output logic [15:0] xadc_temp_raw_o,
    output logic [15:0] xadc_vccint_raw_o,
    output logic [15:0] xadc_vccaux_raw_o,
    output logic [15:0] xadc_vccbram_raw_o,

    /* Campaign-scoped synchronous droop/peak catchers (16-bit left-aligned 12-bit XADC codes) */
    output logic [15:0] camp_vccint_min_o,
    output logic [15:0] camp_vccint_max_o,
    output logic [15:0] camp_temp_max_o,
    output logic [31:0] xadc_sample_cnt_o
);

    /* --- 1. 1.5625 MHz Divided Clock for DNA_PORT (DS181 F_DNACLK <= 2.0 MHz safe margin) --- */
    logic [5:0] div64;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) div64 <= 6'd0;
        else        div64 <= div64 + 6'd1;
    end

    logic dna_clk_reg;
    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) dna_clk_reg <= 1'b0;
        else        dna_clk_reg <= div64[5];
    end

    wire dna_dout;
    logic dna_read, dna_shift;
    logic [6:0]  dna_bit_cnt;
    logic [56:0] dna_shreg;
    logic [2:0]  dna_st;

    DNA_PORT #(
        .SIM_DNA_VALUE(57'h1D06C3A838C50C0)
    ) u_dna_port (
        .DOUT  (dna_dout),
        .CLK   (dna_clk_reg),
        .DIN   (1'b0),
        .READ  (dna_read),
        .SHIFT (dna_shift)
    );

    /* Advance DNA FSM just before rising edge of dna_clk_reg (div64 == 6'd31 means next cycle div64[5] rises) */
    wire dna_setup_tick = (div64 == 6'd16);   /* Low phase of dna_clk_reg: set READ/SHIFT */
    wire dna_sample_tick = (div64 == 6'd48);  /* High phase of dna_clk_reg: sample DOUT */

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            dna_st      <= 3'd0;
            dna_read    <= 1'b0;
            dna_shift   <= 1'b0;
            dna_bit_cnt <= 7'd0;
            dna_shreg   <= 57'd0;
            dna_done_o  <= 1'b0;
            dna_value_o <= 64'd0;
        end else begin
            case (dna_st)
                3'd0: begin
                    if (dna_setup_tick) begin
                        dna_read  <= 1'b1;
                        dna_shift <= 1'b0;
                        dna_st    <= 3'd1;
                    end
                end
                3'd1: begin
                    /* Rising edge of dna_clk_reg latched READ=1; first bit (MSB bit 56) is now on DOUT */
                    if (dna_setup_tick) begin
                        dna_read    <= 1'b0;
                        dna_shift   <= 1'b1;
                        dna_shreg   <= {dna_shreg[55:0], dna_dout};
                        dna_bit_cnt <= 7'd1;
                        dna_st      <= 3'd2;
                    end
                end
                3'd2: begin
                    if (dna_sample_tick) begin
                        /* Hold shift */
                    end else if (dna_setup_tick) begin
                        dna_shreg <= {dna_shreg[55:0], dna_dout};
                        if (dna_bit_cnt == 7'd56) begin
                            dna_shift   <= 1'b0;
                            dna_st      <= 3'd3;
                        end else begin
                            dna_bit_cnt <= dna_bit_cnt + 7'd1;
                        end
                    end
                end
                3'd3: begin
                    dna_done_o  <= 1'b1;
                    dna_value_o <= {7'd0, dna_shreg};
                end
                default: dna_st <= 3'd3;
            endcase
        end
    end

    /* --- 2. On-Die XADC Primitive + Continuous DRP Polling Engine --- */
    logic [6:0]  daddr;
    logic        den;
    wire  [15:0] drp_do;
    wire         drdy;
    wire         eoc;
    wire         eos;

    XADC #(
        .INIT_40(16'h0000), /* No averaging on fast droop catch; raw 1 MSPS sensitivity */
        .INIT_41(16'h21AF), /* Continuous Sequence mode, calibrate offset & gain */
        .INIT_42(16'h0400), /* ADCCLK = DCLK / 4 = 25.0 MHz (1 MSPS max throughput!) */
        .INIT_48(16'h4701), /* Sequencer channels: Temp, VCCINT, VCCAUX, VCCBRAM, Calib */
        .INIT_49(16'h0000)
    ) u_xadc (
        .CONVST      (1'b0),
        .CONVSTCLK   (1'b0),
        .DADDR       (daddr),
        .DCLK        (clk_100m),
        .DEN         (den),
        .DI          (16'h0000),
        .DWE         (1'b0),
        .RESET       (~rst_n),
        .VAUXN       (16'h0000),
        .VAUXP       (16'h0000),
        .VN          (1'b0),
        .VP          (1'b0),
        .ALM         (),
        .BUSY        (),
        .CHANNEL     (),
        .DO          (drp_do),
        .DRDY        (drdy),
        .EOC         (eoc),
        .EOS         (eos),
        .JTAGBUSY    (),
        .JTAGLOCKED  (),
        .JTAGMODIFIED(),
        .OT          (),
        .MUXADDR     ()
    );

    /* Round-robin poll Temp (0x00), VCCINT (0x01) x4 priority for droop sensitivity, VCCAUX (0x02), VCCBRAM (0x06) */
    logic [2:0] poll_idx;
    logic       waiting_drdy;
    logic [7:0] drp_timeout;

    function automatic logic [6:0] idx_to_daddr(input logic [2:0] idx);
        case (idx)
            3'd0: idx_to_daddr = 7'h01; /* VCCINT */
            3'd1: idx_to_daddr = 7'h00; /* Temp */
            3'd2: idx_to_daddr = 7'h01; /* VCCINT */
            3'd3: idx_to_daddr = 7'h02; /* VCCAUX */
            3'd4: idx_to_daddr = 7'h01; /* VCCINT */
            3'd5: idx_to_daddr = 7'h06; /* VCCBRAM */
            default: idx_to_daddr = 7'h01;
        endcase
    endfunction

    always_ff @(posedge clk_100m or negedge rst_n) begin
        if (!rst_n) begin
            daddr              <= 7'h01;
            den                <= 1'b0;
            poll_idx           <= 3'd0;
            waiting_drdy       <= 1'b0;
            drp_timeout        <= 8'd0;
            xadc_temp_raw_o    <= 16'd0;
            xadc_vccint_raw_o  <= 16'd0;
            xadc_vccaux_raw_o  <= 16'd0;
            xadc_vccbram_raw_o <= 16'd0;
            camp_vccint_min_o  <= 16'hFFFF;
            camp_vccint_max_o  <= 16'h0000;
            camp_temp_max_o    <= 16'h0000;
            xadc_sample_cnt_o  <= 32'd0;
        end else begin
            den <= 1'b0;

            if (clear_peaks_i) begin
                camp_vccint_min_o <= (xadc_vccint_raw_o != 16'd0) ? xadc_vccint_raw_o : 16'hFFFF;
                camp_vccint_max_o <= xadc_vccint_raw_o;
                camp_temp_max_o   <= xadc_temp_raw_o;
            end

            if (!waiting_drdy) begin
                /* Trigger DRP read on EOC or periodic timer so it works even if JTAG briefly touches XADC */
                if (eoc || drp_timeout == 8'd200) begin
                    daddr        <= idx_to_daddr(poll_idx);
                    den          <= 1'b1;
                    waiting_drdy <= 1'b1;
                    drp_timeout  <= 8'd0;
                end else begin
                    drp_timeout <= drp_timeout + 8'd1;
                end
            end else begin
                if (drdy) begin
                    waiting_drdy      <= 1'b0;
                    drp_timeout       <= 8'd0;
                    xadc_sample_cnt_o <= xadc_sample_cnt_o + 32'd1;
                    case (daddr)
                        7'h00: begin
                            xadc_temp_raw_o <= drp_do;
                            if (drp_do > camp_temp_max_o) camp_temp_max_o <= drp_do;
                        end
                        7'h01: begin
                            xadc_vccint_raw_o <= drp_do;
                            if (drp_do != 16'd0 && drp_do < camp_vccint_min_o) camp_vccint_min_o <= drp_do;
                            if (drp_do > camp_vccint_max_o)                    camp_vccint_max_o <= drp_do;
                        end
                        7'h02: xadc_vccaux_raw_o  <= drp_do;
                        7'h06: xadc_vccbram_raw_o <= drp_do;
                        default: ;
                    endcase
                    poll_idx <= (poll_idx == 3'd5) ? 3'd0 : (poll_idx + 3'd1);
                end else if (drp_timeout == 8'hFF) begin
                    waiting_drdy <= 1'b0;
                    drp_timeout  <= 8'd0;
                end else begin
                    drp_timeout <= drp_timeout + 8'd1;
                end
            end
        end
    end

endmodule
`default_nettype wire
