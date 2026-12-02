`timescale 1ns/1ps

// Educational subset: one 32-bit register, write channels only.
module axi_lite_write (
    input  logic        aclk,
    input  logic        aresetn,
    input  logic        awvalid,
    output logic        awready,
    input  logic [7:0]  awaddr,
    input  logic        wvalid,
    output logic        wready,
    input  logic [31:0] wdata,
    input  logic [3:0]  wstrb,
    output logic        bvalid,
    input  logic        bready,
    output logic [1:0]  bresp,
    output logic [31:0] reg_value,
    output logic        write_commit
);
    localparam logic [1:0] OKAY = 2'b00;
    localparam logic [1:0] SLVERR = 2'b10;

    logic        aw_full, w_full;
    logic [7:0]  address_hold;
    logic [31:0] data_hold;
    logic [3:0]  strobe_hold;

    assign awready = !aw_full && !bvalid;
    assign wready  = !w_full && !bvalid;

    always_ff @(posedge aclk or negedge aresetn) begin
        if (!aresetn) begin
            aw_full      <= 1'b0;
            w_full       <= 1'b0;
            address_hold <= 8'h00;
            data_hold    <= 32'h0;
            strobe_hold  <= 4'h0;
            bvalid       <= 1'b0;
            bresp        <= OKAY;
            reg_value    <= 32'h11223344;
            write_commit <= 1'b0;
        end else begin
            write_commit <= 1'b0;

            if (awvalid && awready) begin
                address_hold <= awaddr;
                aw_full      <= 1'b1;
            end
            if (wvalid && wready) begin
                data_hold   <= wdata;
                strobe_hold <= wstrb;
                w_full      <= 1'b1;
            end
            if (bvalid && bready)
                bvalid <= 1'b0;

            // Both halves come from the holding registers, not today's bus values.
            if (aw_full && w_full && !bvalid) begin
                aw_full <= 1'b0;
                w_full  <= 1'b0;
                bvalid  <= 1'b1;
                bresp   <= OKAY;

                if (address_hold != 8'h00) begin
                    bresp <= SLVERR;
                end else if (strobe_hold != 4'h0) begin
                    write_commit <= 1'b1;
                    for (int lane = 0; lane < 4; lane++) begin
                        if (strobe_hold[lane])
                            reg_value[lane*8 +: 8] <= data_hold[lane*8 +: 8];
                    end
                end
            end
        end
    end
endmodule
