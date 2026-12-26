`timescale 1ns/1ps
`default_nettype none
// 하위 쓰기는 64비트 전체를 초기화합니다. 상위 쓰기는 기존 하위 절반을 보존합니다.
module ecc_port(
    input wire clk,rst_n,valid,write,
    input wire [31:0] addr,wdata,
    output wire ready,error, output wire [31:0] rdata
);
    logic waiting;                    // 같은 MMIO 요청이 ECC에 두 번 들어가지 않도록 표시합니다.
    wire req_valid=valid && !waiting;  // 주소 선택과 정렬 검사는 상위에서 수행합니다.
    wire req_ready,rsp_valid;
    wire [1:0] req_addr=addr[4:3];     // 8바이트 워드 4개를 선택합니다.
    wire upper=addr[2];                // 두 번째 32비트 조각은 주소에 4를 더한 곳입니다.
    wire [7:0] req_strb=!write ? 8'h00 : upper ? 8'hf0 : 8'hff;
    wire [63:0] req_data=upper ? {wdata,32'b0} : {32'b0,wdata};
    wire [63:0] rsp_data;
    wire rsp_ce,rsp_poison,scrub_evt,scrub_repair,scrub_poison;
    wire [1:0] scrub_addr;
    assign ready=waiting && rsp_valid && valid; // 응답 시점까지 버스 소유자가 원 주소를 유지합니다.
    assign error=ready && rsp_poison;            // 정정 불가능한 데이터로 명령을 계속하지 않습니다.
    assign rdata=upper ? rsp_data[63:32] : rsp_data[31:0];
    ecc_bank bank(.rsp_ready(ready),.*);         // 완료 수락과 은행의 응답 해제를 같은 에지에 묶습니다.
    always_ff @(posedge clk or negedge rst_n)
        if(!rst_n) waiting<=0;
        else if(ready) waiting<=0;              // 응답이 사라진 뒤 다음 요청을 받습니다.
        else if(req_valid && req_ready) waiting<=1;
endmodule
`default_nettype wire
