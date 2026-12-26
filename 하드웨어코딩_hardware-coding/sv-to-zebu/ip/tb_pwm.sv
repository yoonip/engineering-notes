`timescale 1ns/1ps
`default_nettype none
module tb_pwm;
    logic clk=0,rst_n=0;
    logic [3:0] duty=0;
    wire [2:0] phase;
    wire pulse;
    pwm dut(.*);
    always #5 clk=~clk;
    initial #5000 $fatal(1,"PWM timeout");
    integer checks=0;
    task automatic frame(input logic [3:0] setting, input logic [7:0] pattern);
        integer n;
        for(n=0;n<8;n=n+1) begin
            @(negedge clk);
            // Disturb the request after phase 0. No early duty update is allowed.
            duty=(n==0)?setting:~setting;
            @(posedge clk); #1;
            if(phase!==n || pulse!==pattern[7-n])
                $fatal(1,"PWM setting=%d phase=%d pulse=%b",setting,phase,pulse);
            checks=checks+1;
        end
    endtask
    initial begin
        if ($test$plusargs("VCD")) begin $dumpfile("build/pwm.vcd"); $dumpvars(0,tb_pwm); end
        @(negedge clk); rst_n=1;
        repeat (7) @(posedge clk);
        frame(0,8'h00); frame(1,8'h80); frame(3,8'he0);
        frame(7,8'hfe); frame(8,8'hff); frame(15,8'hff);
        @(negedge clk); rst_n=0;
        @(posedge clk); #1;
        if ({phase,pulse}!==4'b0) $fatal(1,"PWM reset");
        $display("PASS PWM frames=6 checks=%0d",checks);
        $finish;
    end
endmodule
`default_nettype wire
