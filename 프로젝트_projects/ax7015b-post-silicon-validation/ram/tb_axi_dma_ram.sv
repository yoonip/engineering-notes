`timescale 1ns/1ps
module tb_axi_dma_ram;
 reg clk=0;reg clock_run=1;always #4 if(clock_run)clk=~clk;
 reg resetn=0;
 reg [3:0] awid=0,arid=0;
 reg [63:0] awaddr=0,araddr=0,wdata=0;
 reg [7:0] awlen=0,arlen=0,wstrb=0;
 reg [2:0] awsize=3,arsize=3;
 reg [1:0] awburst=1,arburst=1;
 reg awlock=0,arlock=0,awvalid=0,wvalid=0,wlast=0,bready=0,arvalid=0,rready=0;
 wire awready,wready,bvalid,arready,rvalid,rlast;
 wire [3:0] bid,rid;
 wire [1:0] bresp,rresp,state_debug;
 wire [63:0] rdata;
 wire [31:0] write_beats,read_beats,write_responses,read_responses,error_count;
 axi_dma_ram dut(.aclk(clk),.aresetn(resetn),
  .s_axi_awid(awid),.s_axi_awaddr(awaddr),.s_axi_awlen(awlen),.s_axi_awsize(awsize),.s_axi_awburst(awburst),.s_axi_awlock(awlock),.s_axi_awvalid(awvalid),.s_axi_awready(awready),
  .s_axi_wdata(wdata),.s_axi_wstrb(wstrb),.s_axi_wlast(wlast),.s_axi_wvalid(wvalid),.s_axi_wready(wready),
  .s_axi_bid(bid),.s_axi_bresp(bresp),.s_axi_bvalid(bvalid),.s_axi_bready(bready),
  .s_axi_arid(arid),.s_axi_araddr(araddr),.s_axi_arlen(arlen),.s_axi_arsize(arsize),.s_axi_arburst(arburst),.s_axi_arlock(arlock),.s_axi_arvalid(arvalid),.s_axi_arready(arready),
  .s_axi_rid(rid),.s_axi_rdata(rdata),.s_axi_rresp(rresp),.s_axi_rlast(rlast),.s_axi_rvalid(rvalid),.s_axi_rready(rready),
  .write_beats(write_beats),.read_beats(read_beats),.write_responses(write_responses),.read_responses(read_responses),.error_count(error_count),.state_debug(state_debug));
 byte unsigned oracle[0:4095];
 integer checks=0,transactions=0,k;
 reg prev_bstall=0,prev_rstall=0;
 reg [5:0] prev_b;
 reg [70:0] prev_r;
 task check(input bit ok,input string why);
  begin checks=checks+1;if(!ok)begin $display("DMA_RAM_TEST_FAIL %s time=%0t",why,$time);$fatal(1);end end
 endtask
 function automatic [63:0] pattern(input integer seed,input integer beat);
  pattern=64'h8021_43a5_c769_eb0d ^ (64'h0102_0304_0506_0708*seed) ^ (64'hfedc_ba98_7654_3211*beat);
 endfunction
 function automatic [63:0] word_at(input integer addr);
  integer j;begin for(j=0;j<8;j=j+1)word_at[j*8+:8]=oracle[addr+j];end
 endfunction
 // Literal TB metadata oracle independent of DUT's implementation function.
 function automatic bit allowed(input reg [63:0] addr,input integer beats,input integer size,input integer burst,input bit lock);
  allowed=(addr<4096 && (addr%8)==0 && size==3 && burst==1 && !lock && (addr+8*beats)<=4096);
 endfunction
 always @(posedge clk) begin
  if(resetn)begin
   if(prev_bstall)check(bvalid && {bid,bresp}===prev_b,"BVALID/BID/BRESP changed under backpressure");
   if(prev_rstall)check(rvalid && {rid,rdata,rresp,rlast}===prev_r,"RVALID/RID/RDATA/RRESP/RLAST changed under backpressure");
   check(!(awvalid&&awready&&arvalid&&arready),"AW and AR accepted together");
   check(!(wready&&arready),"read accepted during write");
   prev_bstall<=bvalid&&!bready;prev_rstall<=rvalid&&!rready;
   prev_b<={bid,bresp};prev_r<={rid,rdata,rresp,rlast};
  end else begin prev_bstall<=0;prev_rstall<=0;end
 end
 initial begin #2000000;$display("DMA_RAM_TEST_FAIL global timeout");$fatal(1);end
 task send_aw(input reg[63:0] addr,input integer beats,input reg[3:0] id,input integer size,input integer burst,input bit lock);
  begin
   @(negedge clk);awaddr=addr;awlen=beats-1;awid=id;awsize=size;awburst=burst;awlock=lock;awvalid=1;
   @(posedge clk);while(!awready)@(posedge clk);
   @(negedge clk);awvalid=0;
  end
 endtask
 task send_ar(input reg[63:0] addr,input integer beats,input reg[3:0] id,input integer size,input integer burst,input bit lock);
  begin
   @(negedge clk);araddr=addr;arlen=beats-1;arid=id;arsize=size;arburst=burst;arlock=lock;arvalid=1;
   @(posedge clk);while(!arready)@(posedge clk);
   @(negedge clk);arvalid=0;
  end
 endtask
 task read_data(input reg[63:0] addr,input integer beats,input reg[3:0] id,input bit good);
  integer i,j;reg[63:0] expected;
  begin
   for(i=0;i<beats;i=i+1)begin
    @(posedge clk);while(!rvalid)@(posedge clk);
    for(j=0;j<(i%4);j=j+1)begin @(posedge clk);check(rvalid,"RVALID lost while stalled");end
    @(negedge clk);rready=1;
    @(posedge clk);
    expected=good?word_at(addr+i*8):64'd0;
    check(rvalid,"missing read beat");check(rid===id,"RID mismatch");
    check(rdata===expected,"read bytes differ from independent byte oracle");
    check(rresp===(good?2'b00:2'b11),"RRESP mismatch");check(rlast===(i==beats-1),"RLAST/ARLEN mismatch");
    @(negedge clk);rready=0;
   end
   transactions=transactions+1;
  end
 endtask
 task read_burst(input reg[63:0] addr,input integer beats,input reg[3:0] id,input integer size,input integer burst,input bit lock);
  begin send_ar(addr,beats,id,size,burst,lock);read_data(addr,beats,id,allowed(addr,beats,size,burst,lock));end
 endtask
 task write_burst(input reg[63:0] addr,input integer beats,input reg[3:0] id,input integer seed,input reg[7:0] mask,input integer size,input integer burst,input bit lock,input integer lastmode,input bit data_first);
  integer i,j;bit good,last_error,this_last;reg[63:0] data_word;reg[1:0] expected_resp;
  begin
   good=allowed(addr,beats,size,burst,lock);last_error=0;
   if(data_first)begin
    @(negedge clk);wdata=pattern(seed,0);wstrb=mask;wlast=(beats==1)||(lastmode==1);wvalid=1;
    repeat(3)begin @(posedge clk);check(!wready,"WREADY accepted data before AW");end
   end
   send_aw(addr,beats,id,size,burst,lock);
   for(i=0;i<beats;i=i+1)begin
    this_last=(i==beats-1);
    if(lastmode==1&&i==0)this_last=1;
    if(lastmode==2&&i==beats-1)this_last=0;
    if(!(data_first&&i==0))begin
     repeat(i%3)@(negedge clk);
     @(negedge clk);wdata=pattern(seed,i);wstrb=mask;wlast=this_last;wvalid=1;
    end
    @(posedge clk);while(!wready)@(posedge clk);
    data_word=pattern(seed,i);
    if(good&&!last_error&&(this_last==(i==beats-1)))
     for(j=0;j<8;j=j+1)if(mask[j])oracle[addr+i*8+j]=data_word[j*8+:8];
    if(this_last!=(i==beats-1))last_error=1;
    @(negedge clk);wvalid=0;
   end
   expected_resp=!good?2'b11:(last_error?2'b10:2'b00);
   // 정상 마지막 W는 아직 stage 안에 있다. RAM commit 전 BVALID 금지.
   if(good&&!last_error)begin
    check(!bvalid && dut.wr_commit_q,"BVALID preceded final staged RAM commit");
    @(posedge clk);#1;
    check(bvalid && !dut.wr_commit_q,"BVALID missing after final staged RAM commit");
   end
   repeat(4)begin @(posedge clk);check(bvalid,"BVALID missing while BREADY low");check(bid===id&&bresp===expected_resp,"BID/BRESP mismatch");end
   @(negedge clk);bready=1;
   @(posedge clk);check(bvalid,"missing B handshake");
   @(negedge clk);bready=0;
   transactions=transactions+1;
  end
 endtask
 task protocol_reset;
  begin
   @(negedge clk);resetn=0;awvalid=0;wvalid=0;bready=0;arvalid=0;rready=0;
   #1;check(!awready&&!wready&&!arready&&!bvalid&&!rvalid,"asynchronous reset did not gate protocol outputs");
   repeat(2)@(posedge clk);@(negedge clk);resetn=1;
   @(posedge clk);#1;check(write_beats==0&&read_beats==0&&error_count==0,"reset did not clear counters");
  end
 endtask
 // 연속 WVALID로 매 cycle 수락/이전 beat commit을 겹친다.
 // BREADY를 미리1로 둬도 마지막 commit 전에 응답이 사라지면 안 된다.
 task write_stream32;
  integer i,j;reg[63:0] word_value;reg[31:0] response_base;
  begin
   response_base=write_responses;bready=1;
   send_aw(0,32,4'hc,3,1,0);
   for(i=0;i<32;i=i+1)begin
    @(negedge clk);word_value=pattern(117,i);wdata=word_value;wstrb=255;wlast=(i==31);wvalid=1;
    @(posedge clk);check(wready,"continuous write beat not accepted");
    for(j=0;j<8;j=j+1)oracle[i*8+j]=word_value[j*8+:8];
   end
   @(negedge clk);wvalid=0;
   check(!bvalid && dut.wr_commit_q,"continuous write B before final commit");
   @(posedge clk);#1;
   check(bvalid && !dut.wr_commit_q,"continuous final commit lost its B response");
   check(write_responses==response_base,"B response consumed before final commit");
   @(posedge clk);check(bvalid&&bready,"continuous write missing final B handshake");
   @(negedge clk);bready=0;check(write_responses==response_base+1,"continuous write B count mismatch");
   transactions=transactions+1;
  end
 endtask
 initial begin
  for(k=0;k<4096;k=k+1)oracle[k]=0;
  protocol_reset();read_burst(0,1,4'hf,3,1,0);
  // READY may react only on a clock edge, never combinationally to VALID.
  @(negedge clk);check(awready&&!arready,"default registered AW grant missing");
  #1;arvalid=1;#1;check(awready&&!arready,"ARVALID combinationally changed READY");
  @(posedge clk);#1;check(!awready&&arready,"waiting AR did not receive registered grant");
  @(negedge clk);awvalid=1;#1;check(!awready&&arready,"AWVALID combinationally stole AR grant");
  // Reset before an acceptance edge, then withdraw the cancelled VALIDs.
  resetn=0;#1;arvalid=0;awvalid=0;protocol_reset();
  write_burst(0,32,4'hb,7,8'hff,3,1,0,0,1);read_burst(0,32,4'hd,3,1,0);
  write_stream32();read_burst(0,32,4'he,3,1,0);
  $display("CASE 256-byte H2C/C2H payload and W-before-AW PASS");
  for(k=0;k<256;k=k+1)begin write_burst(512,1,k%16,k,k[7:0],3,1,0,0,0);read_burst(512,1,(15-k)%16,3,1,0);end
  $display("CASE all 256 WSTRB masks and all AXI IDs PASS");
  write_burst(0,256,4'h1,99,8'hff,3,1,0,0,0);write_burst(2048,256,4'h2,101,8'hff,3,1,0,0,0);
  read_burst(0,256,4'h3,3,1,0);read_burst(2048,256,4'h4,3,1,0);read_burst(4088,1,4'h5,3,1,0);
  $display("CASE 256-beat bursts and final legal RAM word PASS");
  write_burst(4096,2,1,33,255,3,1,0,0,0);read_burst(4096,2,2,3,1,0);
  write_burst(4088,2,3,33,255,3,1,0,0,0);read_burst(4088,2,4,3,1,0);
  write_burst(64'h1_0000_0000,1,5,33,255,3,1,0,0,0);read_burst(64'h1_0000_0000,1,6,3,1,0);
  write_burst(1,2,7,33,255,3,1,0,0,0);read_burst(1,2,8,3,1,0);
  for(k=0;k<8;k=k+1)if(k!=3)begin write_burst(768,2,9,33,255,k,1,0,0,0);read_burst(768,2,10,k,1,0);end
  for(k=0;k<4;k=k+1)if(k!=1)begin write_burst(768,2,11,33,255,3,k,0,0,0);read_burst(768,2,12,3,k,0);end
  write_burst(768,2,13,33,255,3,1,1,0,0);read_burst(768,2,14,3,1,1);
  read_burst(0,256,15,3,1,0);read_burst(2048,256,0,3,1,0);
  $display("CASE invalid address boundary upper bits alignment size burst lock no RAM writes PASS");
  write_burst(1024,4,1,44,255,3,1,0,1,0);read_burst(1024,4,2,3,1,0);
  write_burst(1024,4,3,45,255,3,1,0,2,0);read_burst(1024,4,4,3,1,0);
  write_burst(1024,4,5,46,255,3,1,0,0,0);read_burst(1024,4,6,3,1,0);
  $display("CASE early/missing WLAST bounded response partial-write contract and recovery PASS");
  fork
   write_burst(3072,8,7,55,255,3,1,0,0,0);
   read_burst(3072,8,8,3,1,0);
  join
  $display("CASE simultaneous AW AR serialized write priority PASS");
  send_aw(1536,4,9,3,1,0);protocol_reset();read_burst(1536,4,10,3,1,0);
  // Abort a partial write: accepted first beat persists; unsent suffix is old.
  send_aw(1536,4,9,3,1,0);
  @(negedge clk);wdata=64'h0123456789abcdef;wstrb=255;wlast=0;wvalid=1;
  @(posedge clk);check(wready,"partial-write first beat blocked");
  for(k=0;k<8;k=k+1)oracle[1536+k]=(64'h0123456789abcdef>>(8*k));
  protocol_reset();read_burst(1536,4,10,3,1,0);
  // Stop the clock with a pending write address. Async reset must gate bus
  // outputs immediately while the RAM address/control registers stay put.
  // On resumed clock edges synchronous reset aborts without a stray RAM write.
  send_aw(1792,2,9,3,1,0);
  @(negedge clk);clock_run=0;wvalid=1;wlast=0;wstrb=255;wdata=64'hbad0bad0bad0bad0;
  #1;resetn=0;#1;
  check(!awready&&!wready&&!arready&&!bvalid&&!rvalid,"reset gate with stopped clock");
  check(dut.wr_index==9'd224 && dut.state_debug==1,"RAM address/control changed asynchronously");
  #16;check(dut.wr_index==9'd224,"stopped-clock address was not retained");
  // WVALID를 reset 첫 clock edge까지 유지한다. WREADY=0이므로 미수락이다.
  // aresetn만 RAM enable에서 제거한 잘못된 수정이면 여기서 stray write가 난다.
  check(!dut.wr_commit_q,"unaccepted W unexpectedly queued a RAM write");
  clock_run=1;
  repeat(2)begin @(posedge clk);check(!wready,"reset-low W was accepted");end
  @(negedge clk);wvalid=0;resetn=1;
  read_burst(1792,2,10,3,1,0);
  send_ar(1536,4,11,3,1,0);@(posedge clk);while(!rvalid)@(posedge clk);
  protocol_reset();read_burst(1536,4,12,3,1,0);
  $display("CASE reset pending AW partial-write read-stall and retained RAM PASS");
  check(write_responses==0&&read_responses==1,"post-reset response counters mismatch");
  check(read_beats==4,"post-reset read beat counter mismatch");
  $display("DMA_RAM_TEST_PASS checks=%0d transactions=%0d",checks,transactions);$finish;
 end
endmodule
