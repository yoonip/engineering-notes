`timescale 1ns/1ps
`default_nettype none
module tb_ram;
    logic clk=0,en=0;
    logic [3:0] addr=0,be=0;
    logic [31:0] din=0;
    wire [31:0] dout;
    ram dut(.*);
    always #5 clk=~clk;
    initial #5000 $fatal(1,"RAM timeout");
    integer i,checks=0;
    logic [31:0] mask;
    task automatic step(input logic use_port, input logic [3:0] a, lanes,
                        input logic [31:0] value,expected, input logic valid);
        @(negedge clk); en=use_port; addr=a; be=lanes; din=value;
        @(posedge clk); #1;
        if (valid) begin
            if(dout!==expected) $fatal(1,"RAM addr=%h be=%h got=%h want=%h",a,lanes,dout,expected);
            checks=checks+1;
        end
    endtask
    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/ram.vcd"); $dumpvars(0,tb_ram); end
        for(i=0;i<16;i=i+1) step(1,i,15,32'h12345600+i,0,0);
        for(i=0;i<16;i=i+1) begin
            step(1,i,i,32'hdeadbeef,32'h12345600+i,1);
            step(0,15-i,15,0,32'h12345600+i,1);
        end
        for(i=0;i<16;i=i+1) begin
            mask={{8{i[3]}},{8{i[2]}},{8{i[1]}},{8{i[0]}}};
            step(1,i,0,0,((32'h12345600+i)&~mask)|(32'hdeadbeef&mask),1);
        end
        $display("PASS RAM masks=16 checks=%0d",checks);
        $finish;
    end
endmodule
`default_nettype wire
