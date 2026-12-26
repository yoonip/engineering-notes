`timescale 1ns/1ps
`default_nettype none
// Dual-clock FIFO, registered pointer crossing, asynchronous read memory.
// DEPTH is a power of two >= 4. Common reset flushes both sides.
// The packet interpretation belongs to the caller. Bit values travel together.
module async_fifo #(
    parameter integer WIDTH = 130,
    parameter integer DEPTH = 8
) (
    input  wire wclk, rclk, arst_n,
    input  wire [WIDTH-1:0] s_data,
    input  wire s_valid,
    output wire s_ready,
    output wire [WIDTH-1:0] m_data,
    output wire m_valid,
    input  wire m_ready
);
    localparam integer A = $clog2(DEPTH);
    localparam [A:0] FLIP = {2'b11, {(A-1){1'b0}}};
    generate
        if (WIDTH < 1 || DEPTH < 4 || (DEPTH & (DEPTH - 1)) != 0) begin : bad_config
            initial $fatal(1, "async_fifo needs WIDTH >= 1 and power-of-two DEPTH >= 4");
        end
    endgenerate

    // Only the final stage of each release chain drives local state.
    (* ASYNC_REG = "TRUE" *) logic [1:0] w_release, r_release;
    always_ff @(posedge wclk or negedge arst_n)
        if (!arst_n) w_release <= 2'b00;
        else         w_release <= {w_release[0], 1'b1};
    always_ff @(posedge rclk or negedge arst_n)
        if (!arst_n) r_release <= 2'b00;
        else         r_release <= {r_release[0], 1'b1};
    wire wrst_n = w_release[1];
    wire rrst_n = r_release[1];

    logic [A:0] wbin, rbin, wgray, rgray;
    (* ASYNC_REG = "TRUE" *) logic [A:0] rgray_w1, rgray_w2;
    (* ASYNC_REG = "TRUE" *) logic [A:0] wgray_r1, wgray_r2;
    always_ff @(posedge wclk or negedge wrst_n) begin
        if (!wrst_n) begin rgray_w1 <= '0; rgray_w2 <= '0; end
        else begin rgray_w1 <= rgray; rgray_w2 <= rgray_w1; end
    end
    always_ff @(posedge rclk or negedge rrst_n) begin
        if (!rrst_n) begin wgray_r1 <= '0; wgray_r2 <= '0; end
        else begin wgray_r1 <= wgray; wgray_r2 <= wgray_r1; end
    end

    logic wfull, rempty;
    assign s_ready = wrst_n && !wfull;
    assign m_valid = rrst_n && !rempty;
    wire push = s_valid && s_ready;
    wire pop  = m_valid && m_ready;
    wire [A:0] wnext = wbin + {{A{1'b0}}, push};
    wire [A:0] rnext = rbin + {{A{1'b0}}, pop};
    wire [A:0] wg_next = wnext ^ (wnext >> 1);
    wire [A:0] rg_next = rnext ^ (rnext >> 1);

    always_ff @(posedge wclk or negedge wrst_n) begin
        if (!wrst_n) begin wbin <= '0; wgray <= '0; wfull <= 1'b0; end
        else begin
            wbin <= wnext;
            wgray <= wg_next;
            wfull <= (wg_next == (rgray_w2 ^ FLIP));
        end
    end
    always_ff @(posedge rclk or negedge rrst_n) begin
        if (!rrst_n) begin rbin <= '0; rgray <= '0; rempty <= 1'b1; end
        else begin
            rbin <= rnext;
            rgray <= rg_next;
            rempty <= (rg_next == wgray_r2);
        end
    end

    // No mass clear. No same-address read is consumed while a slot is being written.
    // This is not a drop-in wrapper for a synchronous-output SRAM.
    logic [WIDTH-1:0] mem [0:DEPTH-1];
    always_ff @(posedge wclk)
        if (push) mem[wbin[A-1:0]] <= s_data;
    assign m_data = m_valid ? mem[rbin[A-1:0]] : {WIDTH{1'b0}};
endmodule
`default_nettype wire
