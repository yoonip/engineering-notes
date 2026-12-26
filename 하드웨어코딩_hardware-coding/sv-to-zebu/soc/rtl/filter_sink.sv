`timescale 1ns/1ps
`default_nettype none
// 512바이트짜리 고정 작업 하나를 한 번에 처리합니다. 다음 작업은 결과 확인 뒤에만 시작합니다.
module filter_sink(
    input wire out_clk, arst_n,             // 재정렬 후의 소비기 도메인입니다.
    input wire [127:0] out_data, input wire out_last,out_err,out_valid,
    output wire out_ready,                 // 마지막 바이트를 필터가 인수할 때만 FIFO를 비웁니다.
    output wire [48:0] packet,             // 한 칸에 오류 1, 개수 16, 누적값 32를 원자적으로 반환합니다.
    output wire packet_valid, input wire packet_ready
);
    (* ASYNC_REG="TRUE" *) logic [1:0] sync;
    always_ff @(posedge out_clk or negedge arst_n)
        if(!arst_n) sync<=0; else sync<={sync[0],1'b1}; // 비동기 인가, 로컬 동기 해제
    wire rst_n=sync[1];                    // 입력 FIFO가 일찍 보이더라도 첫 승인을 지연합니다.
    logic [8:0] pos;                       // 필터가 받은 입력 인덱스입니다. 512 다음에는 0으로 순환합니다.
    logic [15:0] emitted;                  // 필터 출력은 입력과 한 주기 이상 차이가 납니다.
    logic [31:0] acc;                      // 최대 합 512*255를 넘겨도 여유 있는 32비트입니다.
    logic bad;                             // 앞선 버스트 오류를 전체 작업 종료까지 기억합니다.
    wire [7:0] x=out_data[8*pos[3:0]+:8];  // 하위 주소부터 바이트 한 개를 선택합니다.
    wire sv=out_valid && rst_n;            // FIFO 머리를 유지한 채 최대 16번 승인합니다.
    wire sr,mv,ml,mr;                      // 필터 입력과 출력이 독립적으로 정지할 수 있습니다.
    wire [7:0] y;
    assign out_ready=rst_n && sr && (&pos[3:0]); // 16번째 바이트와 FIFO pop은 같은 에지입니다.
    wire boundary=(pos==15 || pos==271 || pos==511); // 1+16+15 beat의 마지막 바이트입니다.
    wire end_frame=&pos;                   // 버스트가 갈려도 필터 이전 표본을 보존합니다.
    window_filter fir(.clk(out_clk),.rst_n(rst_n),
        .s_tdata(x),.s_tvalid(sv),.s_tready(sr),.s_tlast(end_frame),
        .m_tdata(y),.m_tvalid(mv),.m_tready(mr),.m_tlast(ml));
    assign mr=!ml || packet_ready;          // 마지막 출력만 반환 FIFO 여유에 의존합니다.
    wire [31:0] next_sum=acc+{24'b0,y};     // 같은 에지의 마지막 표본까지 포함합니다.
    assign packet_valid=mv && ml;           // 완료 이벤트를 펄스로 클록 경계에 보내지 않습니다.
    assign packet={bad,emitted+16'd1,next_sum}; // bad가 1이면 상위에서 합계를 무효 처리합니다.
    always_ff @(posedge out_clk or negedge rst_n) begin
        if(!rst_n) begin pos<=0;emitted<=0;acc<=0;bad<=0;end
        else begin
            if(sv && sr) begin
                pos<=pos+1'b1;            // 정지 시에는 선택한 입력 레인을 바꾸지 않습니다.
                if(out_err || ((&pos[3:0]) && (boundary!=out_last))) bad<=1;
            end
            if(mv && mr) begin
                if(ml) begin acc<=0;emitted<=0;bad<=0;end // 반환 큐가 결과를 소유한 다음에만 지웁니다.
                else begin acc<=next_sum;emitted<=emitted+1'b1;end
            end
        end
    end
endmodule
`default_nettype wire
