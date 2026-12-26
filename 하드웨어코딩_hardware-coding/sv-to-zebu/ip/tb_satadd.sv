`timescale 1ns/1ps
`default_nettype none
module tb_satadd;
    logic signed [7:0] a,b;
    wire signed [7:0] result;
    wire clipped;
    satadd dut(.*);
    initial #70000 $fatal(1,"Saturating adder timeout");
    integer i,j,exact,want,nclip=0;
    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/satadd.vcd"); $dumpvars(0,tb_satadd); end
        for(i=-128;i<=127;i=i+1) for(j=-128;j<=127;j=j+1) begin
            a=i; b=j; #1;
            exact=i+j;
            want=exact>127 ? 127 : (exact< -128 ? -128 : exact);
            if (result!==want[7:0] || clipped!==(want!=exact))
                $fatal(1,"SATADD a=%d b=%d got=%d clipped=%b",a,b,result,clipped);
            if(clipped) nclip=nclip+1;
        end
        $display("PASS SATADD pairs=65536 clipped=%0d",nclip);
        $finish;
    end
endmodule
`default_nettype wire
