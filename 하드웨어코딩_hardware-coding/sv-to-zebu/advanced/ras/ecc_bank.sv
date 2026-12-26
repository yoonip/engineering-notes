`timescale 1ns/1ps
`default_nettype none

// Four-word, single-port store. One owner holds the bank across read + commit.
// req_strb=0 reads, 0xff replaces the whole word, other masks require RMW.
// Each request returns exactly one response. Background repairs emit a pulse.
module ecc_bank (
    input  wire        clk, rst_n,
    input  wire        req_valid,
    output wire        req_ready,
    input  wire [1:0]  req_addr,
    input  wire [7:0]  req_strb,
    input  wire [63:0] req_data,
    output logic       rsp_valid,
    input  wire        rsp_ready,
    output logic [63:0] rsp_data,
    output logic       rsp_ce, rsp_poison,
    output logic       scrub_evt, scrub_repair, scrub_poison,
    output logic [1:0] scrub_addr
);
    logic [71:0] ram [0:3];
    logic [71:0] captured;
    logic [3:0] initialized, poisoned, pending;
    logic busy, background, deferred;
    logic [1:0] addr, rr;
    logic [7:0] strb;
    logic [63:0] new_data;

    // Remember only a repair address. Re-read under lock before any writeback.
    function automatic [1:0] choose(input logic [3:0] mask, input logic [1:0] start);
        begin
            if (mask[start])             choose = start;
            else if (mask[start+2'd1])   choose = start+2'd1;
            else if (mask[start+2'd2])   choose = start+2'd2;
            else                         choose = start+2'd3;
        end
    endfunction
    wire [1:0] next_scrub = choose(pending,rr);
    wire free_port = rst_n && !busy && !rsp_valid;
    wire must_scrub = deferred && (|pending);
    assign req_ready = free_port && !must_scrub;
    wire take = req_ready && req_valid;
    wire scrub = free_port && (|pending) && (!req_valid || must_scrub);
    wire [1:0] target = scrub ? next_scrub : req_addr;

    wire [63:0] old_data;
    wire ce, ue;
    wire [71:0] corrected;
    wire [6:0] syndrome;
    ecc64_decode dec(.word(captured), .syndrome(syndrome), .ce(ce), .ue(ue),
                     .corrected(corrected), .data(old_data));

    wire whole = !background && (&strb);
    wire invalid_old = !initialized[addr] || poisoned[addr] || ue;
    wire reject = !whole && invalid_old;
    wire repair = background && !invalid_old && ce;
    wire commit = !reject && (background ? repair : (|strb));

    wire [63:0] merged;
    genvar lane;
    generate
        for (lane=0; lane<8; lane=lane+1) begin: bytes
            assign merged[8*lane+:8] = strb[lane] ? new_data[8*lane+:8]
                                                   : old_data[8*lane+:8];
        end
    endgenerate
    wire [71:0] encoded;
    ecc64_encode enc(.data(merged),.word(encoded));

    // Exclusive address owner. No reset port on the data array.
    always @(posedge clk) begin
        if (take || scrub) captured <= ram[target];
        else if (rst_n && busy && commit) ram[addr] <= background ? corrected : encoded;
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            initialized <= 0; poisoned <= 0; pending <= 0;
            busy <= 0; background <= 0; deferred <= 0;
            addr <= 0; rr <= 0; strb <= 0; new_data <= 0;
            rsp_valid <= 0; rsp_data <= 0; rsp_ce <= 0; rsp_poison <= 0;
            scrub_evt <= 0; scrub_repair <= 0; scrub_poison <= 0; scrub_addr <= 0;
        end else begin
            scrub_evt <= 0; scrub_repair <= 0; scrub_poison <= 0;
            if (rsp_valid && rsp_ready) rsp_valid <= 0;
            if (take || scrub) begin
                busy <= 1;
                addr <= target;
                strb <= scrub ? 8'b0 : req_strb;
                new_data <= req_data;
                background <= scrub;
                // Allow at most one foreground grant while a repair is pending.
                deferred <= take && (|pending);
                if (scrub) rr <= next_scrub + 2'd1;
            end else if (busy) begin
                busy <= 0;
                if (reject) begin
                    poisoned[addr] <= 1;
                    pending[addr] <= 0;
                end else if (commit) begin
                    initialized[addr] <= 1;
                    poisoned[addr] <= 0;
                    pending[addr] <= 0;
                end else begin
                    pending[addr] <= !background && ce;
                end
                if (background) begin
                    scrub_evt <= 1;
                    scrub_addr <= addr;
                    scrub_repair <= repair;
                    scrub_poison <= reject;
                end else begin
                    rsp_valid <= 1;
                    rsp_data <= reject ? 64'b0 : merged;
                    rsp_ce <= !whole && !invalid_old && ce;
                    rsp_poison <= reject;
                end
            end
        end
    end
endmodule

`default_nettype wire
