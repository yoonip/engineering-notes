`timescale 1ns/1ps
`default_nettype none
module tb_arbiter;
    logic clk=0, rst_n=0, ready=0;
    logic [3:0] req=0;
    wire [3:0] grant;
    arbiter dut(.*);
    always #5 clk=~clk;
    initial #5000 $fatal(1,"Arbiter timeout");
    integer checks=0, transfers=0;
    task automatic step(input logic [3:0] requests,input logic accept,input logic [3:0] expected);
        @(negedge clk); rst_n=1; req=requests; ready=accept;
        @(posedge clk);
        if (grant!==expected || (grant & ~req)!==0)
            $fatal(1,"Arbiter check=%0d request=%b grant=%b expected=%b",checks,req,grant,expected);
        checks=checks+1;
        if (accept && grant!=0) transfers=transfers+1;
    endtask
    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/arbiter.vcd"); $dumpvars(0,tb_arbiter); end
        step(0,1,0);
        repeat(4) begin
            step(15,1,1); step(15,1,2); step(15,1,4); step(15,1,8);
        end
        step(7,1,1); step(6,1,2); step(4,1,4); step(8,1,8);
        step(8,0,8); step(11,0,8); step(15,1,8);
        step(7,1,1); step(6,1,2); step(4,1,4);
        step(0,1,0); step(2,1,2); step(8,1,8);
        if(transfers!=26) $fatal(1,"Arbiter coverage");
        $display("PASS ARBITER checks=%0d accepted=%0d",checks,transfers);
        $finish;
    end
endmodule
`default_nettype wire
