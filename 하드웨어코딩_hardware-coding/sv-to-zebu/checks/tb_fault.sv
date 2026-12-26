`timescale 1ns/1ps
`default_nettype none
module tb_fault;
    logic a,b,c;
    wire n = a & b;
    wire good = n | c;
    wire stuck0 = 1'b0 | c;
    wire stuck1 = 1'b1 | c;
    integer idx, hits0=0, hits1=0;
    logic [7:0] mask0=0,mask1=0;
    initial begin
        for (idx=0; idx<8; idx=idx+1) begin
            {a,b,c}=idx[2:0];
            #1;
            if ((^{good,stuck0,stuck1}) === 1'bx) $fatal(1,"unknown output");
            mask0[idx]=good^stuck0;
            mask1[idx]=good^stuck1;
            hits0=hits0+mask0[idx]; hits1=hits1+mask1[idx];
            $display("abc=%b%b%b good=%b sa0=%b sa1=%b",a,b,c,good,stuck0,stuck1);
        end
        if (mask0!==8'h40 || mask1!==8'h15) $fatal(1,"fault masks %b %b",mask0,mask1);
        $display("PASS FAULT patterns=8 detects_sa0=%0d detects_sa1=%0d",hits0,hits1);
        $finish;
    end
endmodule
`default_nettype wire
