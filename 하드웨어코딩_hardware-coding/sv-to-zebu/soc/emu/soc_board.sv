`timescale 1ns/1ps
`default_nettype none
// 호스트 경계에 타이밍 민감한 직렬 프로토콜 대신 클록, 리셋, 요약 상태만 둡니다.
module soc_board #(parameter integer FLIP=0,INJECT_RESP=0) (
    input wire clk,out_clk,arst_n,
    output wire halted,trap,irq,
    output wire [31:0] pc,sum, output wire [15:0] count,
    output wire [1:0] fault,output wire pwm,tick
);
    wire serial,mosi;                        // 보드 밖의 케이블 대신 두 직렬 출력을 되돌립니다.
    wire cs_n,sclk;                          // 실제 핀으로 내보내려면 제약과 타이밍을 추가합니다.
    study_soc #(.FLIP(FLIP),.INJECT_RESP(INJECT_RESP)) chip(
        .clk(clk),.out_clk(out_clk),.arst_n(arst_n),.boot_en(1'b1),
        .dbg_valid(1'b0),.dbg_write(1'b0),.dbg_addr(32'b0),.dbg_wdata(32'b0),
        .dbg_ready(),.dbg_error(),.dbg_rdata(), // 하드웨어 자가시험은 외부의 버스 구동에 의존하지 않습니다.
        .cpu_halted(halted),.cpu_trap(trap),.cpu_pc(pc),
        .uart_tx_o(serial),.uart_rx_i(serial), // 수신기가 실제 8N1 비트열을 다시 샘플합니다.
        .spi_cs_n(cs_n),.spi_clk(sclk),.spi_mosi(mosi),.spi_miso(mosi),
        .pwm_o(pwm),.tick_o(tick),.irq(irq), // 종료 후에도 분주기와 PWM은 동작합니다.
        .dma_sum(sum),.dma_count(count),.power_fault(fault));
endmodule
`default_nettype wire
