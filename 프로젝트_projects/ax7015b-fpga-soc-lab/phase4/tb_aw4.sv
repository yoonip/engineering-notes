`timescale 1ns/1ps
// Dual checks: handshake scoreboard and all 16 externally visible pages.
// Command tags change without resetting the hardware, including wrap from 255 to 1.
module tb_aw4;
 bit clk=0;always #10 clk=!clk;
 reg reset=1;
 reg [31:0] cmd=0;
 wire [31:0] result,araddr,awaddr;
 wire [3:0] arlen,awlen;
 wire arvalid,rready,awvalid,wvalid,wlast,bready;
 reg arready=0,rlast=0,rvalid=0,awready=0,wready=0,bvalid=0;
 reg [63:0] rdata=0;
 reg [1:0] rresp=0,bresp=0;
 wire [63:0] wdata;
 scatter dut(.*);
 integer n,a,d,m,fd,total=0,clocked=0, oldmiss=0,fail=0;
 reg [31:0] obs[0:15];
 always @(posedge clk)clocked<=clocked+1;
 task automatic tick;
   begin @(posedge clk);#1;end
 endtask
 task automatic trial(input integer profile,len,ad,wd);
  integer i,t,tag,sent,got_a,waits,span,ov,only,extra,k,start_tick,stop_tick,tail_hold;
  reg [31:0] request;
  begin
    tag=total%255+1;
    request=32'hd5000001|(tag<<16);
    cmd=request;
    start_tick=clocked;
    tick();
    extra=0;
    if(profile>=2)begin
      repeat(2)begin
        if(!arvalid || araddr!==32'h08000000 || arlen!==0)$fatal(1,"desc hold");
        tick();extra=extra+1;
      end
    end
    arready=1;
    if(arvalid!==1 || araddr!==32'h08000000 || arlen!==0)$fatal(1,"descriptor address");
    tick();arready=0;
    if(profile>=2)begin tick();extra=extra+1;end
    rvalid=1;rlast=1;rdata={32'd0,8'ha6,len[7:0],8'h03,8'h02};
    if(rready!==1)$fatal(1,"descriptor request");
    tick();rvalid=0;rlast=0;
    arready=1;
    if(arvalid!==1 || araddr!==32'h08100200 || arlen!==len-1)$fatal(1,"source");
    tick();arready=0;
    for(i=0;i<len;i=i+1)begin
      if(profile>=2 && i%3==1)begin rvalid=0;tick();extra=extra+1;end
      rvalid=1;rdata=i+1;rlast=(i==len-1);
      if(rready!==1)$fatal(1,"read");
      tick();
    end
    rvalid=0;rlast=0;sent=0;got_a=0;waits=0;ov=0;only=0;tail_hold=0;
    for(t=0;!got_a || sent<len;t=t+1)begin
      if(t>80)$fatal(1,"timeout");
      awready=(t>=ad);wready=(t>=wd);
      if(profile==1 && t%4==2)wready=0;
      if(profile==2 && t%5<2)wready=0;
      if(profile==3 && wready && sent==len-1 && tail_hold<4)begin
          wready=0;tail_hold=tail_hold+1;
      end
      #1;
      if(awvalid!==(!got_a) || wvalid!==(sent<len))$fatal(1,"valid");
      if(awvalid && (awaddr!==32'h08200300 || awlen!==len-1))$fatal(1,"AW");
      if(wvalid && (wdata!==((sent+1)*64'd32) || wlast!==(sent==len-1)))$fatal(1,"W");
      if((awvalid && !awready)||(wvalid && !wready))waits=waits+1;
      if(awvalid && !awready && wvalid && wready)ov=ov+1;
      if(awvalid && awready && sent==len)only=only+1;
      if(awvalid && awready)got_a=1;
      if(wvalid && wready)sent=sent+1;
      tick();
    end
    span=t;awready=0;wready=0;
    if(bready!==1)$fatal(1,"B");
    if(profile>=2)repeat(7)begin
      if(!bready)$fatal(1,"B hold");
      tick();extra=extra+1;
    end
    stop_tick=clocked;
    bvalid=1;tick();bvalid=0;
    for(k=1;k<=8;k=k+1)begin
      tick();
      if(result!==(32'h5d000000|(tag<<16)))$fatal(1,"early status %d %d %08x",total,k,result);
    end
    for(i=0;i<16;i=i+1)begin
      cmd=request|(i<<8);tick();obs[i]=result;
    end
    if(obs[0]!==(32'h5d000100|(tag<<16)) || obs[1]!==4+len+span+extra ||obs[2]!==2 ||obs[3]!==1 ||
      obs[4]!==len || obs[5]!==span-len+extra || obs[6]!==32'h01010203 || obs[7]!==32'h53473231 ||
      obs[8]!==start_tick || obs[9]!==stop_tick || obs[10]!==ov || obs[11]!==only ||
      obs[12]!==waits+extra || obs[13]!==total+1 || obs[14]!==total+1 || obs[15]!==32'h54523431)
        $fatal(1,"status %d",total);
    if(obs[9]-obs[8]!=obs[1] || obs[5]!=obs[12]-obs[10]+obs[11])$fatal(1,"identity");
    $fwrite(fd,"%0d,%0d,%0d,%0d,%0d,%0d",total,profile,len,ad,wd,tag);
    for(i=0;i<16;i=i+1)$fwrite(fd,",%08x",obs[i]);
    $fwrite(fd,"\n");
    total=total+1;
    if(obs[1]-obs[5]!=4+2*len)fail=fail+1;
    if(profile==0 && obs[1]-obs[12]!=4+2*len)oldmiss=oldmiss+1;
  end
 endtask
 task automatic rejection(input integer count);
   integer i,tag,t0;
   reg [31:0] request;
   begin
     tag=total%255+1;
     request=32'hd5000000 | (tag<<16) | count;
     cmd=request;t0=clocked;tick();
     for(i=0;i<16;i=i+1)begin
       cmd=request|(i<<8);tick();obs[i]=result;
       if(arvalid||rready||awvalid||wvalid||bready)$fatal(1,"reject issued a transaction");
     end
     if(obs[0]!==(32'h5d000101|(tag<<16)) || obs[1]!==0 || obs[2]!==0 ||obs[3]!==0 ||
        obs[4]!==0 || obs[5]!==0 || obs[6]!==(count<<16) || obs[7]!==32'h53473231 ||
        obs[8]!==t0 || obs[9]!==t0 || obs[10]!==0 ||obs[11]!==0 ||obs[12]!==0 ||
        obs[13]!==total+1 ||obs[14]!==total+1 ||obs[15]!==32'h54523431)$fatal(1,"rejection %d",count);
     $fwrite(fd,"%0d,4,%0d,0,0,%0d",total,count,tag);
     for(i=0;i<16;i=i+1)$fwrite(fd,",%08x",obs[i]);
     $fwrite(fd,"\n");
     total=total+1;
   end
 endtask
 initial begin
   fd=$fopen("aw4.csv","w");
   $fwrite(fd,"index,profile,length_or_rejected_count,aw_delay,w_delay,tag");
   for(m=0;m<16;m=m+1)$fwrite(fd,",p%0d",m);
   $fwrite(fd,"\n");
   repeat(2)tick();reset=0;
   for(m=0;m<4;m=m+1)for(n=1;n<=16;n=n+1)for(a=0;a<=n+1;a=a+1)for(d=0;d<=2;d=d+1)
     trial(m,n,a,d);
   rejection(0);rejection(129);
   $fclose(fd);
   if(total!=2018 || oldmiss!=405 || fail!=0)$fatal(1,"coverage");
   $display("AW4_DONE total=%0d old_reference_misses=%0d revised_misses=%0d",total,oldmiss,fail);
   $finish;
 end
endmodule
