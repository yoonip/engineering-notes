`timescale 1ns/1ps
`default_nettype none
module tb_plan;
  bit clk=0,rst_n=0,req_valid=0,cmd_ready=0;
  logic [31:0] req_addr;
  logic [15:0] req_beats;
  wire req_ready,cmd_valid,rejected;
  wire [31:0] cmd_addr;
  wire [7:0] cmd_len;
  always #2 clk=~clk;
  burst_plan dut(.*);
  integer requests=0, bursts=0, rejects=0, stalled=0, tick=0, off, n;
  always @(posedge clk) begin
    tick <= tick+1;
    if (tick>300000) $fatal(1,"plan timeout");
  end
  task automatic run(input logic [31:0] a,input integer count,input bit bad);
    integer pending, k;
    logic [32:0] cursor;
    begin
      @(negedge clk);
      if (req_ready!==1 || cmd_valid!==0) $fatal(1,"still busy");
      req_valid=1; req_addr=a; req_beats=count[15:0];
      @(negedge clk);
      req_valid=0; requests=requests+1;
      if (rejected!==bad) $fatal(1,"reject %h %d",a,count);
      if (bad) begin
        if (cmd_valid!==0) $fatal(1,"invalid descriptor escaped");
        rejects=rejects+1;
      end else begin
        pending=count; cursor={1'b0,a};
        while (pending>0) begin
          // Enumerate the next bytes without using the RTL's page subtraction.
          k=1;
          while (k<pending && k<16 && ((cursor+16*k)>>12)==(cursor>>12)) k=k+1;
          cmd_ready=(tick%7!=0 && tick%7!=1);
          if (cmd_valid!==1 || cmd_addr!==cursor[31:0] || cmd_len!==8'(k-1))
            $fatal(1,"bad burst at %h length %d expected %h %d",cmd_addr,cmd_len,cursor,k);
          if (cmd_ready) begin
            pending=pending-k; cursor=cursor+16*k; bursts=bursts+1;
          end else stalled=stalled+1;
          @(negedge clk);
        end
        if (cmd_valid!==0 || cursor!==({1'b0,a}+16*count)) $fatal(1,"missing/extra beat");
      end
    end
  endtask
  initial begin
    repeat(3) @(negedge clk); rst_n=1;
    for(off=0;off<256;off=off+1)
      for(n=1;n<=33;n=n+1) run(32'h0004_0000+off*16,n,0);
    run(32'hffff_fff0,1,0); run(32'hffff_fff0,2,1); run(0,0,1);
    run(1,1,1); run(32'h0000_0ff0,65535,0);
    if (requests!=8453 || rejects!=3 || stalled==0) $fatal(1,"incomplete");
    $display("PASS PLAN requests=%0d bursts=%0d rejected=%0d stalled=%0d",requests,bursts,rejects,stalled);
    $finish;
  end
endmodule
`default_nettype wire
