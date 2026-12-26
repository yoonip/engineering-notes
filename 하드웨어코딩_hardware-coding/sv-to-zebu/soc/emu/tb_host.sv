`timescale 1ns/1ps
`default_nettype none
module tb_host #(parameter integer FLIP=0,INJECT_RESP=0);
    logic clk=0,out_clk=0,arst_n=0;            // 외부 구동은 호스트 쪽에 한정합니다.
    always #2 clk=~clk;                         // 4 ns = 250 MHz
    always #2.5 out_clk=~out_clk;               // 5 ns = 200 MHz
    wire halted,trap,irq,pwm,tick;
    wire [31:0] pc,sum;
    wire [15:0] count;
    wire [1:0] fault;
    soc_board #(.FLIP(FLIP),.INJECT_RESP(INJECT_RESP)) hw(.*); // 장비에 넣는 경계입니다.
    integer cycles=0;
    initial begin
        repeat(8) @(negedge clk); arst_n=1;     // 32 ns에 해제하여 다음 상승 에지 전에 안정시킵니다.
        while(halted!==1 && cycles<20000) begin
            @(negedge clk);cycles=cycles+1;    // 상승 에지의 레지스터 갱신이 끝난 값을 읽습니다.
        end
        $display("SOC_BOARD pc=%08h trap=%0d irq=%0d samples=%0d sum=%0d fault=%0d cycles=%0d",
                 pc,trap,irq,count,sum,fault,cycles);
        if(halted!==1 || trap!==0 || pc!==32'h244 || fault!==0 ||
           irq!==1 || count!==512 || sum!==11443)
            $fatal(1,"BOOT_CHECK");             // 종료 자체와 올바른 프로그램 종료를 구분합니다.
        $finish;
    end
endmodule
`default_nettype wire
