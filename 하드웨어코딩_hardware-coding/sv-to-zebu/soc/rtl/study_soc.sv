`timescale 1ns/1ps
`default_nettype none
// 부트 코어와 검증 포트가 같은 주소 공간을 번갈아 소유하는 단일 코어 SoC입니다.
module study_soc #(parameter integer FLIP=0, INJECT_RESP=0) (
    input wire clk,out_clk,arst_n,boot_en,  // boot_en은 부팅 전에 지정하고 실행 중 유지합니다.
    input wire dbg_valid,dbg_write, input wire [31:0] dbg_addr,dbg_wdata,
    output wire dbg_ready,dbg_error,output wire [31:0] dbg_rdata,
    output wire cpu_halted,cpu_trap, output wire [31:0] cpu_pc,
    output wire uart_tx_o, input wire uart_rx_i, // 외부 루프백은 보드나 상위 시험기가 제공합니다.
    output wire spi_cs_n,spi_clk,spi_mosi, input wire spi_miso,
    output wire pwm_o,tick_o,irq,            // CPU가 멈춰도 주변장치는 독립적으로 동작합니다.
    output wire [31:0] dma_sum, output wire [15:0] dma_count,
    output wire [1:0] power_fault
);
    (* ASYNC_REG="TRUE" *) logic [1:0] release_q;
    always_ff @(posedge clk or negedge arst_n)
        if(!arst_n) release_q<=0; else release_q<={release_q[0],1'b1};
    wire rst_n=release_q[1];               // 첫 동기화 플롭을 기능 논리에서 직접 사용하지 않습니다.
    wire cv,cw; wire [31:0] ca,cd;         // CPU가 요청하는 주소와 쓰기 값입니다.
    wire [3:0] grant;                      // 0번 CPU, 1번 디버그, 2~3번 미사용입니다.
    wire ready,error; wire [31:0] rdata;
    rv_core cpu(.clk(clk),.rst_n(rst_n),.enable(boot_en),
        .valid(cv),.write(cw),.addr(ca),.wdata(cd),
        .ready(ready && grant[0]),.error(error && grant[0]),.rdata(rdata),
        .halted(cpu_halted),.trap(cpu_trap),.pc(cpu_pc));
    arbiter rr(.clk(clk),.rst_n(rst_n),.ready(ready),
        .req({2'b0,dbg_valid,cv}),.grant(grant)); // 완료 전까지 승자는 고정됩니다.
    wire valid=rst_n && (|grant);          // 리셋 중 요청이 보이더라도 장치에는 전달하지 않습니다.
    wire write=grant[0] ? cw : dbg_write;
    wire [31:0] addr=grant[0] ? ca : dbg_addr; // 바이트 주소를 이 지점에서 잘라내지 않습니다.
    wire [31:0] wdata=grant[0] ? cd : dbg_wdata;
    wire aligned=addr[1:0]==0;              // 모든 단말은 4바이트 단위입니다.
    wire io_sel=valid && aligned && addr[31:10]==22'd4; // 0x1000..13ff
    wire ecc_sel=valid && aligned && addr[31:5]==27'h100; // 0x2000..201f
    wire dma_sel=valid && aligned && addr[31:8]==24'h30;  // 0x3000..30ff
    wire bad_sel=valid && !(io_sel || ecc_sel || dma_sel);
    wire ir,ie,er,ee,dr,de;                // 각 장치의 완료와 오류를 분리합니다.
    wire [31:0] idata,edata,ddata;
    io_hub io(.valid(io_sel),.ready(ir),.error(ie),.rdata(idata),.*);
    ecc_port ecc(.valid(ecc_sel),.ready(er),.error(ee),.rdata(edata),.*);
    dma_unit #(.FLIP(FLIP),.INJECT_RESP(INJECT_RESP)) dma(
        .valid(dma_sel),.ready(dr),.error(de),.rdata(ddata),.*);
    assign ready=bad_sel || (io_sel && ir) || (ecc_sel && er) || (dma_sel && dr);
    assign error=bad_sel || (io_sel && ie) || (ecc_sel && ee) || (dma_sel && de);
    assign rdata=io_sel ? idata : ecc_sel ? edata : dma_sel ? ddata : 0;
    assign dbg_ready=grant[1] && ready;    // 상대방의 응답을 디버그 거래로 세지 않습니다.
    assign dbg_error=dbg_ready && error;
    assign dbg_rdata=dbg_ready ? rdata : 0; // 디버그 소유가 아니면 읽기 값도 가립니다.
endmodule
`default_nettype wire
