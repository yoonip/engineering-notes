`timescale 1ns/1ps
`default_nettype none
// One transfer per reset. A small synthesizable memory model accepts one AR
// at a time. Status signals belong to the domains named below, not a bus.
module probe #(parameter integer INJECT=0) (
    input wire clk, out_clk, arst_n, start,
    output wire protocol_fault,
    output logic [6:0] bursts,          // clk
    output logic done, failed,          // out_clk, sticky
    output logic [10:0] seen, first_bad,
    output logic [31:0] signature
);
    wire req_ready, rejected, arvalid, rready, out_valid, out_last, out_err;
    wire [31:0] araddr;
    wire [1:0] arid, arburst;
    wire [2:0] arsize;
    wire [7:0] arlen;
    wire [127:0] out_data;
    logic requested, active;
    logic [31:0] cursor;
    logic [1:0] rid;
    logic [7:0] remaining;
    wire crst_n;
    wire arready=!active;
    wire req_valid=start && !requested && crst_n;
    wire [31:0] req_addr=32'h0001_0ff0;
    wire [15:0] req_beats=16'd1024;
    wire rvalid=active, rlast=(remaining==0);
    wire [1:0] rresp=2'b00;
    wire flip=(INJECT!=0) && (cursor==32'h0001_1260);
    wire [127:0] rdata={cursor, ~cursor, cursor+32'd7, cursor^32'ha51c0def}
                         ^ {127'b0,flip};
    wire out_ready=1'b1;
    read_path dut(.*);
    (* ASYNC_REG = "TRUE" *) logic [1:0] en, oe;
    always_ff @(posedge clk or negedge arst_n)
        if (!arst_n) en<=0; else en<={en[0],1'b1};
    always_ff @(posedge out_clk or negedge arst_n)
        if (!arst_n) oe<=0; else oe<={oe[0],1'b1};
    assign crst_n=en[1];
    wire orst_n=oe[1];
    always_ff @(posedge clk or negedge crst_n)
        if (!crst_n) begin
            requested<=0; active<=0; cursor<=0; remaining<=0; rid<=0; bursts<=0;
        end else begin
            if (req_valid && req_ready) requested<=1;
            if (arvalid && arready) begin
                active<=1; cursor<=araddr; remaining<=arlen; rid<=arid;
                bursts<=bursts+1'b1;
            end else if (rvalid && rready) begin
                active<=!rlast; cursor<=cursor+16;
                if (!rlast) remaining<=remaining-1'b1;
            end
        end

    wire [31:0] expect_addr=32'h0001_0ff0+{17'b0,seen,4'b0};
    wire mismatch=(out_data[127:96]!=expect_addr ||
                   out_data[95:64]!=~expect_addr ||
                   out_data[63:32]!=expect_addr+32'd7 ||
                   out_data[31:0]!=(expect_addr^32'ha51c0def) ||
                   out_last!=(seen[3:0]==0 || seen==1023) || out_err || done);
    always_ff @(posedge out_clk or negedge orst_n)
        if (!orst_n) begin
            done<=0; failed<=0; seen<=0; first_bad<=11'h7ff; signature<=0;
        end else if (out_valid && out_ready) begin
            if (mismatch && !failed) begin
                failed<=1; first_bad<=seen;
            end
            seen<=seen+1'b1;
            signature<={signature[30:0],signature[31]}+out_data[31:0];
            if (seen==1023) done<=1;
        end
endmodule
`default_nettype wire
