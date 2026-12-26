`timescale 1ns/1ps
`default_nettype none
module tb_spi #(parameter integer HALF=3);
    logic clk=0, rst_n=0, start=0, miso=0;
    logic [7:0] data_tx=0;
    wire cs_n,sclk,mosi,busy,done;
    wire [7:0] data_rx;
    spi #(.HALF(HALF)) dut(.*);
    always #5 clk=~clk;
    initial #50000 $fatal(1,"SPI timeout");
    integer transfers=0;

    task automatic exchange(input logic [7:0] out_word,in_word);
        integer n,slot;
        logic [7:0] observed;
        @(negedge clk); data_tx=out_word; start=1; miso=in_word[7];
        for(n=0;n<17*HALF;n=n+1) begin
            @(posedge clk); #1;
            slot=n/HALF;
            if (cs_n!==0 || busy!==1 || done!==0 || sclk!==slot[0])
                $fatal(1,"SPI bad timing n=%0d slot=%0d CS=%b SCLK=%b",n,slot,cs_n,sclk);
            if (slot<16 && mosi!==out_word[7-slot/2])
                $fatal(1,"SPI MOSI at n=%d",n);
            if ((n%HALF==0) && slot[0])
                observed[7-slot/2]=mosi;
            @(negedge clk);
            data_tx=~out_word;
            start=(n==2*HALF);  // extra request during busy
            if ((n%HALF==0) && !slot[0] && slot<16) miso=in_word[7-slot/2];
        end
        @(posedge clk); #1;
        if (observed!==out_word || data_rx!==in_word ||
            {cs_n,sclk,busy,done}!==4'b1001)
            $fatal(1,"SPI frame out=%h in=%h",observed,data_rx);
        @(posedge clk); #1;
        if(done!==0 || busy!==0 || cs_n!==1) $fatal(1,"SPI done width");
        transfers=transfers+1;
    endtask

    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/spi.vcd"); $dumpvars(0,tb_spi); end
        repeat(2) @(negedge clk); rst_n=1;
        exchange(8'h96,8'h35); exchange(8'h00,8'hff);
        exchange(8'hff,8'h00); exchange(8'h55,8'haa);
        @(negedge clk); start=1;
        @(negedge clk); start=0;
        repeat(3*HALF) @(negedge clk);
        rst_n=0;
        @(posedge clk); #1;
        if ({cs_n,sclk,busy,done}!==4'b1000) $fatal(1,"SPI reset");
        @(negedge clk); rst_n=1;
        exchange(8'h9b,8'h42);
        $display("PASS SPI half=%0d frames=%0d aborted=1",HALF,transfers);
        $finish;
    end
endmodule
`default_nettype wire
