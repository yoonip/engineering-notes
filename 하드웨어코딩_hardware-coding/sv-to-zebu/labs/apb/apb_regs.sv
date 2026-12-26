`timescale 1ns/1ps
`default_nettype none
// Single APB3 register bank, byte addresses. WAIT_CYCLES must be >= 0.
module apb_regs #(
    parameter integer WAIT_CYCLES = 1
) (
    input  wire        pclk, presetn,
    input  wire        psel, penable, pwrite,
    input  wire [31:0] paddr, pwdata,
    output wire        pready, pslverr,
    output logic [31:0] prdata
);
    localparam integer CW = WAIT_CYCLES > 0 ? $clog2(WAIT_CYCLES + 1) : 1;
    localparam [31:0] ID = 32'h5349_5001;
    logic [CW-1:0] left;
    logic [31:0] control, scratch;

    wire setup    = psel && !penable;
    wire access   = psel && penable;
    wire writable = (paddr == 0) || (paddr == 4);
    wire legal    = writable || (!pwrite && (paddr == 8));

    assign pready  = presetn && access && (left == 0);
    wire complete  = access && pready;
    assign pslverr = complete && !legal;

    // Read data is sampled on the rising edge that completes the transfer.
    always_comb begin
        prdata = 0;
        if (complete && !pwrite) begin
            case (paddr)
                0: prdata = control;
                4: prdata = scratch;
                8: prdata = ID;
                default: prdata = 0;
            endcase
        end
    end

    always_ff @(posedge pclk or negedge presetn) begin
        if (!presetn) begin
            left    <= 0;
            control <= 0;
            scratch <= 0;
        end else begin
            if (setup)
                left <= WAIT_CYCLES[CW-1:0];
            else if (access && left != 0)
                left <= left - 1'b1;

            if (complete && pwrite && writable) begin
                if (paddr == 0) control <= pwdata;
                else            scratch <= pwdata;
            end
        end
    end
endmodule
`default_nettype wire
