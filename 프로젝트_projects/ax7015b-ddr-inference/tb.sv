`timescale 1ns/1ps
module tb;
 reg clk=0;always #10 clk=!clk;
 reg armed=0;
 reg [31:0] cmd=0;
 wire [31:0] st,addr;
 wire av,ready;
 reg grant=0;
 reg [63:0] data=0;
 reg last=0,valid=0;
 reg [1:0] resp=0;
 reg [5:0] rid=0;
 token7 dut(clk,armed,cmd,st,addr,av,grant,data,resp,last,valid,ready,rid);
 integer beat=-1, tick=0, grant_at=0,rows,total=0;
 reg [31:0] base,expected;
 reg [7:0] packedx[0:767];
 reg [63:0] source[0:7];
 function [7:0] stim(input integer i);
   begin stim=17*i+(i>>7)+91;end
 endfunction
 function [7:0] weight(input integer i);
   begin weight=43*i+(i>>9)+(i>>15)+19;end
 endfunction
 integer p;
 always @(negedge clk) begin
   tick=tick+1;
   if(valid && beat>=0)begin
      if(beat==3) beat=-1;else beat=beat+1;
   end
   if(grant) begin
      if(beat!=-1)$fatal(1,"outstanding");
      beat=0;
   end
   grant=0;valid=0;last=0;
   if(av && tick%5!=1) begin
      if(addr!==expected || addr[4:0]!=0) $fatal(1,"address %x expect %x",addr,expected);
      grant=1;base=addr;expected=expected+32;
   end
   if(beat>=0 && tick%7!=2) begin
      valid=1;last=beat==3;
      for(p=0;p<8;p=p+1)data[p*8+:8]=weight(base+beat*8+p);
   end
 end
 task put(input [31:0] v);
  begin @(negedge clk);cmd=v;repeat(3)@(negedge clk);end
 endtask
 integer f,i,cycles;
 task series(input integer id,input integer n,input integer m,input reg [31:0] start);
 begin
    expected=start;
    for(i=0;i<n;i=i+2) begin
      put(32'hb0000000|(i/2<<16)|(stim(i+1)<<8)|stim(i));
      if(st!==(32'hd0000000|(i/2<<16)|(stim(i+1)<<8)|stim(i)))$fatal(1,"pair");
    end
    put(32'h8a000000|id);
    while(st!=(32'hd3000000|id)) @(negedge clk);
    put(32'he1000000);cycles=st&'h1ffffff;
    put(32'he2000000);
    if(st!==(32'h22000000|(n*m/8)))$fatal(1,"beats");
    if(expected!==start+n*m)$fatal(1,"end");
    for(i=0;i<m;i=i+1)begin
        put(32'he0000000|i);
        if(st[31:25]!=={2'b01,i[4:0]})$fatal(1,"tag");
        $fdisplay(f,"%0d,%0d,%0d",id,i,$signed(st[24:0]));
    end
    total=total+m;
    $display("SIM_MATRIX %0d %0d %0d %0d",id,n,m,cycles);
 end
 endtask
 initial begin
  f=$fopen("sim.csv","w");$fdisplay(f,"id,row,dot");
  repeat(10)@(negedge clk);
  put(32'h8a000000);if(st!=32'ha1000000)$fatal(1,"key");
  put(0);armed=1;put(32'h8a00002b);if(st!=32'hff000001)$fatal(1,"invalid");
  put(32'h8a000000);if(st!=32'hff000001)$fatal(1,"length");
  put(0);
  series(0,288,288,32'h00000000);
  series(4,288,768,32'h00051000);
  series(5,768,288,32'h00087000);
  series(42,288,32000,32'h005b2000);
  $fclose(f);
  put(0);
  if(st!=32'ha1000000)$fatal(1,"reset");
  $display("SIM_COMPLETE %0d",total);$finish;
 end
 initial begin #180000000;$fatal(1,"timeout");end
endmodule
