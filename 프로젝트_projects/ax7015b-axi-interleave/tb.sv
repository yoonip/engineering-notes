`timescale 1ns/1ps
module tb;
 reg clk=0;
 reg [31:0] cmd=0;
 wire [255:0] data;
 integer i,f,t,r;
 chip6 dut(clk,cmd,data);
 always #10 clk=~clk;
 reg [255:0] saved;
 initial begin
   t=$fopen("cycles.csv","w");
   $fdisplay(t,"round,state,t,awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready");
   repeat(10)@(negedge clk);
   cmd=32'h61469832;
   repeat(5)@(negedge clk);
   cmd=0;
   wait(dut.state>=12);
   repeat(6)@(negedge clk);
   $display("RESULT %h",data);
   $fclose(t);
   if(data!==256'h51494436_06010c1f_00000100_04000100_01000400_00400020_00100040_002051ab)$fatal(1,"header");
   f=$fopen("simulation.csv","w");
   $fdisplay(f,"n,value");
   for(i=0;i<1024;i=i+1)begin
     cmd=32'hcd660000 | i;
     repeat(5)@(negedge clk);
     saved=data;
     repeat(2)@(negedge clk);
     if(^data===1'bx || saved!==data)$fatal(1,"invalid record %d %h",i,data);
     $fdisplay(f,"%0d,%064x",cmd[9:0],data);
   end
   $fclose(f);
   $display("CHIP6_SIM_OK");
   $finish;
 end
 always @(negedge clk)if(dut.state>=4 && dut.state<=10)
  $fdisplay(t,"%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",dut.round,dut.state,dut.t,
    dut.awvalid,dut.awready,dut.wvalid,dut.wready,dut.bvalid,dut.bready,dut.arvalid,dut.arready,dut.rvalid,dut.rready);
 initial #1100000 $fatal(1,"timeout");
endmodule
