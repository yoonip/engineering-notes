`timescale 1ns/1ps
`default_nettype none

// Fixed-width, aligned INCR bursts. Count and chunk are in beats, not bytes.
module burst_size(
    input wire [31:0] addr, input wire [15:0] beats,
    output wire legal, output wire [4:0] chunk
);
    // Inclusive last beat index. Overflow above bit 27 means a 32-bit wrap.
    wire [28:0] last_index = {1'b0,addr[31:4]} + {13'd0,beats} - 29'd1;
    assign legal = (addr[3:0]==0) && (beats!=0) && !last_index[28];
    wire [8:0] room = 9'd256 - {1'b0,addr[11:4]};
    wire [4:0] limit = (beats > 16) ? 5'd16 : beats[4:0];
`ifdef INJECT_CROSSING
    assign chunk = limit;
`else
    assign chunk = (room < {4'd0,limit}) ? room[4:0] : limit;
`endif
endmodule

module burst_plan(
    input wire clk, rst_n,
    input wire req_valid, output wire req_ready,
    input wire [31:0] req_addr, input wire [15:0] req_beats,
    output reg rejected,
    output wire cmd_valid, input wire cmd_ready,
    output wire [31:0] cmd_addr, output wire [7:0] cmd_len
);
    reg [31:0] base;
    reg [15:0] left;
    wire ok;
    wire [4:0] step;
`ifdef PROVE_PLAN
    // Induction invariant. Idle base may wrap and is deliberately unconstrained.
    wire [32:0] bound = {1'b0,base} + {13'b0,left,4'b0};
    wire [32:0] advance = {1'b0,base} + {24'b0,step,4'b0};
    always @* if (rst_n && left!=0) begin
        assert(base[3:0]==0 && bound<=33'h1_0000_0000);
        assert(step>0 && step<=16 && {11'b0,step}<=left);
        assert(advance<=bound);
        assert({1'b0,base[11:0]}+{4'b0,step,4'b0}<=13'd4096);
    end
`endif

    burst_size request_check(.addr(req_addr),.beats(req_beats),.legal(ok),.chunk());
    burst_size split(.addr(base),.beats(left),.legal(),.chunk(step));
    assign req_ready = rst_n && left==0;
    assign cmd_valid = rst_n && left!=0;
    assign cmd_addr = base;
    assign cmd_len = {3'b0,step} - 8'd1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            base<=0; left<=0; rejected<=0;
        end else begin
            rejected<=0;
            if (req_valid && req_ready) begin
                if (ok) begin
                    base<=req_addr; left<=req_beats;
                end else rejected<=1;
            end else if (cmd_valid && cmd_ready) begin
                base<=base+{23'b0,step,4'b0};
                left<=left-{11'b0,step};
            end
        end
    end
endmodule
`default_nettype wire
