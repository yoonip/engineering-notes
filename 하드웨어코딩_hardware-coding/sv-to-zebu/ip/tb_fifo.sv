`timescale 1ns/1ps
`default_nettype none
module tb_fifo #(parameter integer DEPTH=3);
    logic clk=0, rst_n=0, put=0, take=0;
    logic [7:0] din=0;
    wire [7:0] dout;
    wire full, empty;
    wire [$clog2(DEPTH+1)-1:0] used;
    fifo #(.DEPTH(DEPTH)) dut(.*);
    always #5 clk=~clk;
    initial #50000 $fatal(1,"FIFO timeout");
    logic [7:0] q[0:DEPTH-1];
    integer n=0, checks=0, replaced=0;
    task automatic verify;
        if (used!==n || empty!==(n==0) || full!==(n==DEPTH) ||
            dout!==(n ? q[0] : 8'b0))
            $fatal(1,"FIFO step=%0d expected_size=%0d used=%0d data=%h",checks,n,used,dout);
    endtask
    task automatic step(input logic w,r,reset_n);
        integer i;
        @(negedge clk);
        rst_n=reset_n; put=w; take=r; din=checks*13+1;
        @(posedge clk);
        verify();
        if (!rst_n) n=0;
        else begin
            if (n==DEPTH && w && r) replaced=replaced+1;
            // Reference queue shifts its contents instead of wrapping pointers.
            if (r && n>0) begin
                for (i=1;i<n;i=i+1) q[i-1]=q[i];
                n=n-1;
            end
            if (w && n<DEPTH) begin q[n]=din; n=n+1; end
        end
        #1; verify(); checks=checks+1;
    endtask
    integer round;
    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/fifo.vcd"); $dumpvars(0,tb_fifo); end
        for (round=0; round<5; round=round+1) begin
            step(0,1,1); step(1,1,1);
            repeat(DEPTH) step(1,0,1);
            repeat(DEPTH+1) step(1,1,1);
            repeat(DEPTH+1) step(0,1,1);
        end
        step(1,0,1); step(1,1,0); step(0,0,1);
        if (n!=0 || replaced!=5*(DEPTH+1)) $fatal(1,"FIFO coverage");
        $display("PASS FIFO depth=%0d checks=%0d replacements=%0d",DEPTH,checks,replaced);
        $finish;
    end
endmodule
`default_nettype wire
