`timescale 1ns/1ps

module sample_buffer (
    input  logic       clk,         // 두 인터페이스가 공유하는 클록입니다.
    input  logic       reset,       // 상승 에지에서 확인하는 동기 리셋입니다.
    input  logic       in_valid,    // 입력 값이 유효할 때 1입니다.
    output logic       in_ready,    // 새 입력을 보관할 수 있을 때 1입니다.
    input  logic [7:0] in_data,     // 입력 값은 8비트입니다.
    output logic       out_valid,   // 보관 중인 값이 있을 때 1입니다.
    input  logic       out_ready,   // 다음 블록이 값을 받을 수 있을 때 1입니다.
    output logic [7:0] out_data     // 보관 중인 값의 출력입니다.
);
    assign in_ready = !out_valid || out_ready;  // 비었거나 같은 에지에 전송할 때 새 값을 받을 수 있습니다.

    always_ff @(posedge clk) begin  // 플립플롭은 상승 에지에서 상태를 갱신합니다.
        if (reset) begin  // 리셋이 우선이며 기존 값은 버립니다.
            out_valid <= 1'b0;
            out_data <= 8'h00;
        end else if (in_ready) begin  // 후단이 차 있고 멈췄다면 현재 상태를 유지합니다.
            out_valid <= in_valid;  // 새 데이터가 없으면 빈 상태가 됩니다.
            if (in_valid) begin
                out_data <= in_data;  // 새 값을 받을 수 있을 때만 보관 데이터를 바꿉니다.
            end
        end
    end
endmodule
