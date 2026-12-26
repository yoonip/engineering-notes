`timescale 1ns/1ps
`default_nettype none
// One outstanding write and one outstanding read. No privilege filtering.
// If AR is accepted on the write commit edge, the read returns the old word.
module axi_lite_regs (
    input  wire        aclk, aresetn,
    input  wire [31:0] awaddr,
    input  wire [2:0]  awprot,
    input  wire        awvalid,
    output wire        awready,
    input  wire [31:0] wdata,
    input  wire [3:0]  wstrb,
    input  wire        wvalid,
    output wire        wready,
    output logic [1:0] bresp,
    output logic       bvalid,
    input  wire        bready,
    input  wire [31:0] araddr,
    input  wire [2:0]  arprot,
    input  wire        arvalid,
    output wire        arready,
    output logic [31:0] rdata,
    output logic [1:0] rresp,
    output logic       rvalid,
    input  wire        rready
);
    localparam [1:0] OKAY = 2'b00, SLVERR = 2'b10;
    localparam [31:0] ID = 32'h5349_5001;
    logic [31:0] control, scratch;
    logic [31:0] addr_q, data_q;
    logic [3:0] strb_q;
    logic have_addr, have_data;

    // These outputs only depend on stored state. PROT is ignored by design.
    assign awready = !have_addr && !bvalid;
    assign wready  = !have_data && !bvalid;
    assign arready = !rvalid;
    wire commit = have_addr && have_data && !bvalid;

    function automatic [31:0] merge_bytes(
        input logic [31:0] old_word, new_word,
        input logic [3:0] mask
    );
        integer lane;
        begin
            merge_bytes = old_word;
            for (lane = 0; lane < 4; lane = lane + 1)
                if (mask[lane])
                    merge_bytes[8*lane +: 8] = new_word[8*lane +: 8];
        end
    endfunction

    always_ff @(posedge aclk or negedge aresetn) begin
        if (!aresetn) begin
            control <= 0; scratch <= 0;
            have_addr <= 0; have_data <= 0;
            addr_q <= 0; data_q <= 0; strb_q <= 0;
            bvalid <= 0; bresp <= OKAY;
        end else begin
            if (awvalid && awready) begin
                addr_q <= awaddr;
                have_addr <= 1;
            end
            if (wvalid && wready) begin
                data_q <= wdata;
                strb_q <= wstrb;
                have_data <= 1;
            end
            if (bvalid && bready)
                bvalid <= 0;
            if (commit) begin
                have_addr <= 0;
                have_data <= 0;
                bvalid <= 1;
                bresp <= OKAY;
                case (addr_q)
                    0: control <= merge_bytes(control, data_q, strb_q);
                    4: scratch <= merge_bytes(scratch, data_q, strb_q);
                    default: bresp <= SLVERR;
                endcase
            end
        end
    end

    // A stalled read holds a snapshot even if another channel writes the word.
    always_ff @(posedge aclk or negedge aresetn) begin
        if (!aresetn) begin
            rvalid <= 0; rdata <= 0; rresp <= OKAY;
        end else if (arvalid && arready) begin
            rvalid <= 1;
            rresp <= OKAY;
            case (araddr)
                0: rdata <= control;
                4: rdata <= scratch;
                8: rdata <= ID;
                default: begin rdata <= 0; rresp <= SLVERR; end
            endcase
        end else if (rvalid && rready) begin
            rvalid <= 0;
        end
    end
endmodule
`default_nettype wire
