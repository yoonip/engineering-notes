`timescale 1ns/1ps
`default_nettype none
module tb_uart;
    localparam integer CLKS=16;
    logic clk=0, rst_n=0, send=0, external=0, pin=1;
    logic [7:0] tx_byte=0;
    wire tx, busy, valid, frame_error;
    wire [7:0] rx_byte;
    wire rx=external ? pin : tx;
    uart_tx #(.CLKS(CLKS)) sender(.*);
    uart_rx #(.CLKS(CLKS)) receiver(.*);
    always #5 clk=~clk;
    initial #40000 $fatal(1,"UART timeout");

    integer good=0, bad=0;
    logic [7:0] expected;
    always @(negedge clk) if(rst_n) begin
        case({frame_error,valid})
            2'b00: ;
            2'b01: begin
                if(rx_byte!==expected) $fatal(1,"UART read=%h want=%h",rx_byte,expected);
                good=good+1;
            end
            2'b10: bad=bad+1;
            default: $fatal(1,"UART invalid status");
        endcase
    end
    task automatic loopback(input logic [7:0] value);
        integer n,g0,b0;
        logic [9:0] frame;
        frame={1'b1,value,1'b0};
        g0=good; b0=bad;
        @(negedge clk); expected=value; tx_byte=value; send=1;
        for(n=0;n<10*CLKS;n=n+1) begin
            @(posedge clk); #1;
            // Check the serial wire for every clock, independently of the receiver.
            if(tx!==frame[n/CLKS] || busy!==1'b1)
                $fatal(1,"UART TX step=%0d bit=%b",n,tx);
            @(negedge clk);
            send=(n==7); tx_byte=~value;
        end
        @(posedge clk); #1;
        if(busy!==0 || tx!==1 || good!=g0+1 || bad!=b0) $fatal(1,"UART loopback");
    endtask

    task automatic drive(input logic bitval,input integer length);
        pin=bitval;
        repeat(length) @(negedge clk);
    endtask

    task automatic outside(input logic [7:0] value,input logic stop_bit);
        integer n;
        expected=value;
        drive(0,CLKS);
        for(n=0;n<8;n=n+1) drive(value[n],CLKS);
        drive(stop_bit,CLKS);
        drive(1,2*CLKS);
    endtask

    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/uart.vcd"); $dumpvars(0,tb_uart); end
        repeat(2) @(negedge clk); rst_n=1;
        loopback(8'h00); loopback(8'hff); loopback(8'h96); loopback(8'h55);
        @(negedge clk); external=1;
        drive(0,3); drive(1,12*CLKS);
        if(good!=4 || bad!=0) $fatal(1,"UART false start");
        outside(8'h39,0);
        if(good!=4 || bad!=1) $fatal(1,"UART missing stop error");
        outside(8'hc3,1);
        if(good!=5 || bad!=1) $fatal(1,"UART recovery");
        $display("PASS UART loopback=4 good=%0d frame_errors=%0d false_starts=1",good,bad);
        $finish;
    end
endmodule
`default_nettype wire
