`timescale 1ns/1ps
`default_nettype none
// 저장 내용이 주소만으로 결정되는 읽기 전용 장치. ID별로 버스트 한 개까지 추적합니다.
module pattern_rom #(
    parameter integer FLIP=0,          // 1이면 정상 응답의 한 비트를 바꾸는 검증용 구성입니다.
    parameter integer INJECT_RESP=0    // 오류 표시를 정상 데이터와 분리해 시험합니다.
) (
    input wire clk,rst_n,              // 읽기 엔진과 같은 리셋으로 이전 ID를 함께 폐기합니다.
    input wire arvalid, output wire arready,
    input wire [31:0] araddr, input wire [1:0] arid,
    input wire [7:0] arlen,            // 0은 한 전송입니다. 감소시키기 전에 마지막인지 봅니다.
    output wire rvalid, input wire rready,
    output wire [1:0] rid,rresp, output wire rlast,
    output wire [127:0] rdata           // 낮은 주소에 해당하는 바이트를 하위 8비트부터 놓습니다.
);
    logic [3:0] active;                // AR이 수락되고 아직 마지막 응답을 보내지 않은 슬롯입니다.
    logic [1:0] turn;                  // 기존 엔진의 ID 0~3을 차례대로 살핍니다.
    logic [7:0] index_q[0:3];           // 주기 4 KiB 패턴만 저장하므로 비트 11..4면 충분합니다.
    logic [7:0] left[0:3];              // 슬롯마다 진행 위치가 달라 단일 카운터로 합칠 수 없습니다.
    assign arready=rst_n && !(&active); // 관리자는 사용 중인 ID를 재발행하지 않는 계약입니다.
    assign rvalid=rst_n && active[turn]; // 비어 있는 순번은 한 클록을 소비합니다.
    assign rid=turn;                    // 정지 중 순번이 고정되면 응답 ID도 유지됩니다.
    assign rlast=(left[turn]==0);       // 마지막으로 제시한 뒤 실제 수락 시에만 해제합니다.
    wire [7:0] base=index_q[turn];      // 주소 0x0FF0의 시작 표본은 255입니다.
    assign rresp=(INJECT_RESP!=0 && base==8'd5) ? 2'b10 : 2'b00; // SLVERR 한 번
    for(genvar n=0;n<16;n=n+1) begin: lanes
        localparam [7:0] B=n;           // 8비트 덧셈으로 255 다음을 0으로 접습니다.
        wire [7:0] mask=(FLIP!=0 && n==3 && base==5) ? 8'h80 : 0;
        assign rdata[8*n+:8]=(base+B)^mask; // 전송 순서와 바이트 순서를 따로 정의합니다.
    end
    integer k;
    always_ff @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin
            active<=0; turn<=0;        // 리셋 이전의 주소는 응답할 수 없습니다.
            for(k=0;k<4;k=k+1) begin index_q[k]<=0;left[k]<=0;end
        end else begin
            if(arvalid && arready) begin
                active[arid]<=1;      // 요청 수락 후 다음 주기부터 응답 후보입니다.
                index_q[arid]<=araddr[11:4]; // 16바이트 정렬은 분할기가 보장합니다.
                left[arid]<=arlen;     // 첫 전송에는 아직 감소시키지 않습니다.
            end
            if(!rvalid || rready) turn<=turn+1'b1; // 정지한 유효 데이터는 교체하지 않습니다.
            if(rvalid && rready) begin
                if(rlast) active[turn]<=0; // 재정렬 저장소의 반환은 엔진이 별도로 결정합니다.
                else begin
                    index_q[turn]<=index_q[turn]+1'b1; // INCR 한 번은 16바이트입니다.
                    left[turn]<=left[turn]-1'b1; // 승인된 응답만 길이에서 제외합니다.
                end
            end
        end
    end
endmodule
`default_nettype wire
