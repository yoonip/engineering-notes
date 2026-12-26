`timescale 1ns/1ps
`default_nettype none

// Aligned INCR reads. Every accepted command reserves all 16 beat locations.
// A protocol fault invalidates the epoch. Recovery requires a coordinated reset.
module axi_read_engine (
    input  wire         clk, rst_n,
    input  wire         cmd_valid,
    output wire         cmd_ready,
    input  wire [31:0]  cmd_addr,
    input  wire [7:0]   cmd_len,  // beats minus one
    output wire         arvalid,
    input  wire         arready,
    output wire [31:0]  araddr,
    output wire [1:0]   arid,
    output wire [7:0]   arlen,
    output wire [2:0]   arsize,
    output wire [1:0]   arburst,
    input  wire         rvalid,
    output wire         rready,
    input  wire [1:0]   rid,
    input  wire [127:0] rdata,
    input  wire [1:0]   rresp,
    input  wire         rlast,
    output wire         m_valid,
    input  wire         m_ready,
    output wire [127:0] m_data,
    output wire         m_last, m_err,
    output logic        protocol_fault
);
    logic [1:0] alloc_id, issue_id, head_id;
    logic [3:0] live, queued, receiving;
    logic [31:0] addr [0:3];
    logic [3:0]  len  [0:3];
    logic [4:0]  written [0:3];   // 0..16, unlike the 4-bit index
    logic [3:0]  index_out;
    logic [128:0] store [0:63];    // error bit and 128 data bits
    logic hold_ar, hold_m;

    // The first and last beat must be on the same page.
    wire [8:0] last_on_page = {1'b0,cmd_addr[11:4]} + {1'b0,cmd_len};
    wire legal = (cmd_addr[3:0] == 0) && (cmd_len < 16) && !last_on_page[8];
    assign cmd_ready = rst_n && !protocol_fault && !live[alloc_id];
    wire take_cmd = cmd_valid && cmd_ready;

    // The AR payload never depends on ARREADY.
    assign arvalid = protocol_fault ? hold_ar : queued[issue_id];
    assign arid = issue_id;
    assign araddr = addr[issue_id];
    assign arlen = {4'b0,len[issue_id]};
    assign arsize = 3'd4;
    assign arburst = 2'b01;
    wire issue = arvalid && arready;

    // RREADY does not depend on the arrival order or output stalls.
    assign rready = rst_n && !protocol_fault;
    wire take_r = rvalid && rready;
    wire expect_last = written[rid] == {1'b0,len[rid]};
    wire bad_r = !receiving[rid] || (rlast != expect_last) || (rresp == 2'b01);
    wire bad = (take_cmd && !legal) || (take_r && bad_r);

    wire available = live[head_id] && ({1'b0,index_out} < written[head_id]);
    assign m_valid = protocol_fault ? hold_m : available;
    assign {m_err,m_data} = store[{head_id,index_out}];
    assign m_last = (index_out == len[head_id]);
    wire pop = m_valid && m_ready;

    // No data RAM reset. Unwritten locations never assert m_valid.
    always_ff @(posedge clk) begin
        if (take_r && !bad)
            store[{rid,written[rid][3:0]}] <= {rresp[1],rdata};
    end

    integer j;
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            live <= 0; queued <= 0; receiving <= 0;
            alloc_id <= 0; issue_id <= 0; head_id <= 0; index_out <= 0;
            protocol_fault <= 0; hold_ar <= 0; hold_m <= 0;
            for (j=0; j<4; j=j+1) begin
                written[j] <= 0; len[j] <= 0; addr[j] <= 0;
            end
        end else if (protocol_fault) begin
            // An offer that was visible before the fault cannot be withdrawn.
            if (arready) hold_ar <= 0;
            if (m_ready) hold_m <= 0;
        end else if (bad) begin
            protocol_fault <= 1;
            hold_ar <= arvalid && !arready;
            hold_m <= m_valid && !m_ready;
        end else begin
            if (take_cmd) begin
                live[alloc_id] <= 1;
                queued[alloc_id] <= 1;
                addr[alloc_id] <= cmd_addr;
                len[alloc_id] <= cmd_len[3:0];
                written[alloc_id] <= 0;
                alloc_id <= alloc_id + 2'd1;
            end
            if (issue) begin
                queued[issue_id] <= 0;
                receiving[issue_id] <= 1;
                issue_id <= issue_id + 2'd1;
            end
            if (take_r) begin
                written[rid] <= written[rid] + 5'd1;
                if (rlast) receiving[rid] <= 0;
            end
            if (pop) begin
                if (m_last) begin
                    live[head_id] <= 0;
                    index_out <= 0;
                    head_id <= head_id + 2'd1;
                end else index_out <= index_out + 4'd1;
            end
        end
    end
endmodule

`default_nettype wire
