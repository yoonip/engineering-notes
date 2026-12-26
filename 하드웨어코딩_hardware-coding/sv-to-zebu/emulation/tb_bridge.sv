`timescale 1ns/1ps
`default_nettype none
// Host-side reference. Only scalar/vector ports cross the DUT boundary.
module tb_bridge;
    bit pclk = 0, presetn = 0, psel = 0, penable = 0, pwrite = 0;
    logic [31:0] paddr = 0, pwdata = 0;
    wire pready, pslverr;
    wire [31:0] prdata;
    integer count=0, faults=0;
    always #5 pclk = ~pclk;
    apb_regs #(.WAIT_CYCLES(1)) dut(.*);
    initial begin repeat(150) @(posedge pclk); $fatal(1,"bridge timeout"); end
    task automatic access(input bit wr, input logic [31:0] addr, value, expected,
                          input bit error);
        integer wait_count;
        begin
            @(negedge pclk);
            psel=1; penable=0; pwrite=wr; paddr=addr; pwdata=value;
            @(negedge pclk); penable=1;
            wait_count=0;
            @(posedge pclk);
            while (pready!==1'b1) begin
                wait_count=wait_count+1;
                if (pready!==0 || wait_count>1) $fatal(1,"invalid wait cycle");
                @(posedge pclk);
            end
            if (pslverr!==error || wait_count!=1 ||
                (!wr && prdata!==expected)) $fatal(1,"response index=%0d",count);
            $display("TX %0d %0d %08h %08h %0d %0d",count,wr,addr,
                     wr ? value : prdata,pslverr,wait_count);
            count=count+1;
            faults=faults+pslverr;
        end
    endtask
    initial begin
        repeat(3) @(posedge pclk);
        @(negedge pclk); presetn=1;
        access(0, 8, 0, 32'h53495001, 0);
        access(1, 4, 32'h10203040, 0, 0);
        access(1, 0, 32'hABCD1122, 0, 0);
        access(0, 4, 0, 32'h10203040, 0);
        access(1, 8, 32'hDEADBEEF, 0, 1);
        access(0, 8, 0, 32'h53495001, 0);
        access(0, 12, 0, 0, 1);
        access(0, 0, 0, 32'hABCD1122, 0);
        @(negedge pclk); psel=0; penable=0;
        if (count!=8 || faults!=2) $fatal(1,"incomplete");
        $display("PASS BRIDGE count=%0d rejected=%0d",count,faults);
        $finish;
    end
endmodule
`default_nettype wire
