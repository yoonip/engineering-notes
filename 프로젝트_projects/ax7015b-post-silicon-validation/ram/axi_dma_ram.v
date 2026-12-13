`timescale 1ns/1ps
// Restricted AXI4 RAM for one-descriptor H2C/C2H validation, not a general DDR.
// 4096 bytes at AXI address zero. INCR, SIZE=3, 8-byte alignment, no LOCK.
// One global transaction. Registered idle grant defaults to AW; a waiting AR
// gets its grant on the next cycle. No VALID-to-READY combinational paths.
// W can be presented before AW: WREADY stays low until the address is latched.
// Invalid metadata drains exactly LEN+1 beats (write) or emits LEN+1 zero/error
// beats (read). WLAST is checked against AWLEN, never used as the beat counter.
// WLAST violations may leave an earlier valid prefix written: NOT atomic.
// Initial bitstream RAM contents are zero. Reset RETAINS RAM contents.
// All RAM address/control registers reset SYNCHRONOUSLY (REQP-1839 fix).
// External VALID/READY are immediately gated low while aresetn is low.
// Internal BRAM control uses raw synchronous state, never gated external VALID.
// Reset must remain low across clock edges (integration/TB use at least two).
// A pulse asserted/deasserted wholly between clock edges is not an abort.
module axi_dma_ram (
 input wire aclk, input wire aresetn,
 input wire [3:0] s_axi_awid, input wire [63:0] s_axi_awaddr,
 input wire [7:0] s_axi_awlen, input wire [2:0] s_axi_awsize,
 input wire [1:0] s_axi_awburst, input wire s_axi_awlock,
 input wire s_axi_awvalid, output wire s_axi_awready,
 input wire [63:0] s_axi_wdata, input wire [7:0] s_axi_wstrb,
 input wire s_axi_wlast, input wire s_axi_wvalid, output wire s_axi_wready,
 output reg [3:0] s_axi_bid, output reg [1:0] s_axi_bresp,
 output wire s_axi_bvalid, input wire s_axi_bready,
 input wire [3:0] s_axi_arid, input wire [63:0] s_axi_araddr,
 input wire [7:0] s_axi_arlen, input wire [2:0] s_axi_arsize,
 input wire [1:0] s_axi_arburst, input wire s_axi_arlock,
 input wire s_axi_arvalid, output wire s_axi_arready,
 output reg [3:0] s_axi_rid, output wire [63:0] s_axi_rdata,
 output reg [1:0] s_axi_rresp, output reg s_axi_rlast,
 output wire s_axi_rvalid, input wire s_axi_rready,
 output reg [31:0] write_beats, output reg [31:0] read_beats,
 output reg [31:0] write_responses, output reg [31:0] read_responses,
 output reg [31:0] error_count, output wire [1:0] state_debug
);
 localparam IDLE=2'd0, WRITE=2'd1, BRESP=2'd2, READ=2'd3;
 reg [1:0] state;
 reg read_grant;
 reg rvalid_q;
 (* ram_style="block" *) reg [63:0] mem [0:511];
 reg [8:0] wr_index,rd_index;
 reg [7:0] wr_remaining,rd_remaining;
 reg [3:0] wr_id;
 reg wr_bad,wr_last_error,rd_bad;
 reg [63:0] ram_read_data;
 reg wr_commit_q;
 reg [8:0] wr_commit_addr;
 reg [63:0] wr_commit_data;
 reg [7:0] wr_commit_strb;
 integer init_index,byte_index;
 initial begin
  for (init_index=0;init_index<512;init_index=init_index+1) mem[init_index]=64'd0;
 end
 function legal;
  input [63:0] addr;
  input [7:0] len;
  input [2:0] size;
  input [1:0] burst;
  input lock;
  reg [12:0] span;
  begin
   span=({5'd0,len}+13'd1)<<3;
   legal=(addr[63:12]==52'd0 && addr[2:0]==3'd0 &&
          size==3'd3 && burst==2'b01 && !lock &&
          ({1'b0,addr[11:0]}+span)<=13'd4096);
  end
 endfunction
 assign s_axi_awready=aresetn && state==IDLE && !read_grant;
 assign s_axi_arready=aresetn && state==IDLE && read_grant;
 assign s_axi_wready=aresetn && state==WRITE;
 assign s_axi_bvalid=aresetn && state==BRESP && !wr_commit_q;
 assign state_debug=state;
 assign s_axi_rvalid=aresetn && rvalid_q;
 assign s_axi_rdata=rd_bad?64'd0:ram_read_data;

 // Synchronous RAM write port, deliberately no reset on the array.
 // No read and write can be active together, so no RAM collision semantics
 // are required by the implementation or by the host validation contract.
 always @(posedge aclk) begin
  // RAM 입력은 이전 상승 edge에서 수락한 W의 동기 stage만 사용한다.
  // 직접 aresetn/WVALID 경로를 없애 ENBWREN의 비동기 reset 경고를 해소한다.
  // reset 첫 edge에서도 이미 수락한 이전 beat의 commit은 완료할 수 있다.
  if (wr_commit_q) begin
   for (byte_index=0;byte_index<8;byte_index=byte_index+1)
    if (wr_commit_strb[byte_index]) mem[wr_commit_addr][byte_index*8+:8]<=wr_commit_data[byte_index*8+:8];
  end
  if (state==READ && (!rvalid_q || s_axi_rready) && !(rvalid_q && s_axi_rlast) && !rd_bad)
   ram_read_data<=mem[rd_index];
 end

 always @(posedge aclk) begin
  if (!aresetn) begin
   state<=IDLE;read_grant<=0;wr_index<=0;rd_index<=0;wr_remaining<=0;rd_remaining<=0;
   wr_id<=0;wr_bad<=0;wr_last_error<=0;rd_bad<=0;
   wr_commit_q<=0;wr_commit_addr<=0;wr_commit_data<=0;wr_commit_strb<=0;
   s_axi_bid<=0;s_axi_bresp<=0;s_axi_rid<=0;
   s_axi_rresp<=0;s_axi_rlast<=0;rvalid_q<=0;
   write_beats<=0;read_beats<=0;write_responses<=0;read_responses<=0;error_count<=0;
  end else begin
   wr_commit_q<=0;
   if (state==IDLE) begin
    if (s_axi_awvalid && s_axi_awready) begin
     read_grant<=0;
     state<=WRITE;wr_id<=s_axi_awid;wr_index<=s_axi_awaddr[11:3];
     wr_remaining<=s_axi_awlen;wr_bad<=!legal(s_axi_awaddr,s_axi_awlen,s_axi_awsize,s_axi_awburst,s_axi_awlock);
     wr_last_error<=0;
    end else if (s_axi_arvalid && s_axi_arready) begin
     read_grant<=0;
     state<=READ;s_axi_rid<=s_axi_arid;rd_index<=s_axi_araddr[11:3];rd_remaining<=s_axi_arlen;
     rd_bad<=!legal(s_axi_araddr,s_axi_arlen,s_axi_arsize,s_axi_arburst,s_axi_arlock);
    end else if (!read_grant && !s_axi_awvalid && s_axi_arvalid) read_grant<=1;
    else if (read_grant && !s_axi_arvalid) read_grant<=0;
   end
   if (state==WRITE && s_axi_wvalid) begin
    if (!wr_bad && !wr_last_error && (s_axi_wlast==(wr_remaining==0))) begin
     wr_commit_q<=1;wr_commit_addr<=wr_index;wr_commit_data<=s_axi_wdata;wr_commit_strb<=s_axi_wstrb;
    end
    write_beats<=write_beats+1;
    if (s_axi_wlast!=(wr_remaining==0)) wr_last_error<=1;
    if (wr_remaining==0) begin
     state<=BRESP;s_axi_bid<=wr_id;
     if (wr_bad) begin s_axi_bresp<=2'b11;error_count<=error_count+1;end
     else if (wr_last_error || !s_axi_wlast) begin s_axi_bresp<=2'b10;error_count<=error_count+1;end
     else s_axi_bresp<=2'b00;
    end else begin wr_remaining<=wr_remaining-1;wr_index<=wr_index+1;end
   end
   // 마지막 staged write의 commit edge가 지난 뒤에만 B 응답을 수락한다.
   if (state==BRESP && s_axi_bvalid && s_axi_bready) begin
    state<=IDLE;write_responses<=write_responses+1;
   end
   if (rvalid_q && s_axi_rready) begin
    read_beats<=read_beats+1;rvalid_q<=0;
    if (s_axi_rlast) begin
     state<=IDLE;read_responses<=read_responses+1;
     if (rd_bad) error_count<=error_count+1;
    end
   end
   // A single registered output stage: stable while RVALID && !RREADY.
   // Once the last beat is loaded, do not fetch it a second time.
   if (state==READ && (!rvalid_q || s_axi_rready) && !(rvalid_q && s_axi_rlast)) begin
    rvalid_q<=1;
    s_axi_rresp<=rd_bad?2'b11:2'b00;s_axi_rlast<=rd_remaining==0;
    if (rd_remaining!=0) begin rd_remaining<=rd_remaining-1;rd_index<=rd_index+1;end
   end
  end
 end
endmodule
