`timescale 1ps/1ps
// Standalone diagnostic for AMD support. No generated AMD code is included.
// Exercise only the generated formatter ports. No software, bus or physical card.
// The RQ stimuli are reconstructed inputs, not a recording of the RQ interface.
// The input is one isolated, synthetic TLP request per case. No AXI-Stream segmentation is modeled.
module byte_edges;
  reg clk=0, rst=1, src_v=0, src_last=0;
  reg [63:0] src=0;
  reg [1:0] src_k=0;
  reg [59:0] side=0;
  wire [3:0] accept;
  wire [63:0] tx;
  wire [7:0] valid_bytes;
  wire out_v, eop, seq_valid;
  wire [3:0] tx_side, sequence_number;
  always #4000 clk=~clk;  // 125 MHz

  design_1_xdma_0_0_dma_req #(.C_AXI_DATA_WIDTH(64), .TCQ(1)) dut (
    .clk(clk), .user_reset(rst), .cfg_bus_number(8'd1),
    .cfg_device_number(5'd0), .cfg_function_number(3'd0),
    .m_axis_rq_tdata(src), .m_axis_rq_tkeep(src_k),
    .m_axis_rq_tlast(src_last), .m_axis_rq_tvalid(src_v),
    .m_axis_rq_tuser(side), .m_axis_rq_tready(accept),
    .s_axis_tx_tdata(tx), .s_axis_tx_tkeep(valid_bytes),
    .pcie_rq_seq_num_vld(seq_valid), .pcie_rq_seq_num(sequence_number),
    .s_axis_tx_tuser(tx_side), .s_axis_tx_tlast(eop), .s_axis_tx_tready(1'b1), .s_axis_tx_tvalid(out_v));

  // Compare each accepted DWORD in order. A packet ends at the independently
  // computed length. Do not stop the monitor on the observed TLAST.
  reg [31:0] word_ref [0:5];
  integer nwords, sent, accepted, marked, bad, k, test_id, total_bad=0;
  reg checking=0;
  always @(posedge clk) if (checking) begin
    if (src_v && accept[0]) accepted=accepted+1;
    if (out_v === 1'b1) begin
      $display("TX id=%0d beat=%0d data=%016h keep=%02h last=%b",test_id,sent+1,tx,valid_bytes,eop);
      k=sent*2;
      if (k>=nwords || tx[31:0]!==word_ref[k]) bad=1;
      if (k+1<nwords && tx[63:32]!==word_ref[k+1]) bad=1;
      if (valid_bytes !== ((k+1==nwords)?8'h0f:8'hff)) bad=1;
      if (eop !== (k+2>=nwords)) bad=1;
      if (eop) marked=marked+1;
      sent=sent+1;
    end
  end
  task automatic put(input [63:0] value, input [1:0] mask, input final_in);
    begin
      @(negedge clk);
      src=value; src_k=mask; src_last=final_in; src_v=1;
      do @(posedge clk); while (accept[0]!==1'b1);
    end
  endtask

  task automatic exercise(input integer id, input [63:0] dest, input integer dw, input [7:0] enables);
    integer headers;
    reg [63:0] desc;
    begin
      @(negedge clk); rst=1; checking=0; src_v=0; side=0;
      repeat (6) @(negedge clk);
      rst=0; test_id=id; sent=0; bad=0; accepted=0; marked=0;
      headers=(dest>64'hffffffff)?4:3;
      nwords=headers+dw;
      word_ref[0]=((headers==4)?32'h60000000:32'h40000000) | dw;
      word_ref[1]={24'h010080,enables};
      if (headers==4) word_ref[2]=dest[63:32];
      word_ref[headers-1]=dest[31:0];
      // 20 24 fb ef and 16 14 7f 3f in increasing byte address order.
      word_ref[headers]=32'h2024fbef;
      if (dw==2) word_ref[headers+1]=32'h16147f3f;
      side[7:0]=enables;
      desc=0; desc[39:32]=8'h80; desc[14:11]=4'd1; desc[9:0]=dw;
      checking=1;
      put(dest,3,0);
      put(desc,3,0);
      put(64'h3f7f1416effb2420,(dw==1)?1:3,1);
      @(negedge clk); src_v=0; src_last=0; src=0; src_k=0;
      repeat(10) @(negedge clk);
      checking=0;
      if (accepted!=3 || sent!=(nwords+1)/2 || marked!=1) bad=1;
      total_bad=total_bad+bad;
      $display("RESULT id=%0d addr=%016h len_dw=%0d rq=%0d want=%0d got=%0d mismatch=%0d",id,dest,dw,accepted,(nwords+1)/2,sent,bad);
    end
  endtask

  initial begin
    exercise(12,64'h000000008efda07c,1,8'h08);
    exercise(13,64'h000000008efda07c,1,8'h0c);
    exercise(14,64'h000000008efda07c,1,8'h0e);
    exercise(15,64'h000000008efda07c,1,8'h0f);
    exercise(16,64'h000000008efda078,2,8'hff);
    exercise(18,64'h000000008efda100,1,8'h01);
    exercise(19,64'h000000008efda100,1,8'h03);
    exercise(20,64'h000000008efda100,1,8'h07);
    exercise(21,64'h000000008efda100,1,8'h0f);
    exercise(22,64'h000000008efda100,2,8'h1f);
    exercise(23,64'h000000008efda100,2,8'h3f);
    exercise(24,64'h000000008efda100,2,8'h7f);
    exercise(25,64'h000000008efda100,2,8'hff);
    exercise(112,64'h000000038efda07c,1,8'h08);
    exercise(113,64'h000000038efda07c,1,8'h0c);
    exercise(114,64'h000000038efda07c,1,8'h0e);
    exercise(115,64'h000000038efda07c,1,8'h0f);
    exercise(116,64'h000000038efda078,2,8'hff);
    exercise(118,64'h000000038efda100,1,8'h01);
    exercise(119,64'h000000038efda100,1,8'h03);
    exercise(120,64'h000000038efda100,1,8'h07);
    exercise(121,64'h000000038efda100,1,8'h0f);
    exercise(122,64'h000000038efda100,2,8'h1f);
    exercise(123,64'h000000038efda100,2,8'h3f);
    exercise(124,64'h000000038efda100,2,8'h7f);
    exercise(125,64'h000000038efda100,2,8'hff);

    $display("SCOPE_DONE cases=26 mismatches=%0d",total_bad);
    $finish;
  end
  initial begin #8000000; $fatal(1,"Timeout"); end
endmodule

// Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
