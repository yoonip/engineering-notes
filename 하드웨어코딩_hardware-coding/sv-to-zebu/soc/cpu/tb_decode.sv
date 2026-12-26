`timescale 1ns/1ps // 통합 시험과 같은 시간 단위입니다.
`default_nettype none // 테스트 배선의 철자 오류를 잡습니다.
module tb_decode; // 생성기와 독립적으로 손으로 정한 기계어를 실행합니다.
    logic clk=0,rst_n=0,enable=1,ready=0,error=0; // 첫 클록에서 리셋을 받습니다.
    logic [31:0] insn, rdata; // ROM 대신 직접 명령을 제시합니다.
    wire [31:0] addr,wdata,pc; // 부작용도 검사하므로 PC만 보지 않습니다.
    wire valid,write,halted,trap; // 잘못된 명령은 발행 전에 멈춰야 합니다.
    rv_execute dut(.*); // 실제 CPU와 같은 실행부를 씁니다.
    always #2 clk=~clk; // 하강 에지에서만 다음 입력을 바꿉니다.
    task automatic step(input logic [31:0] word, expected_pc, input logic v, t); // 실행 후 결과와 대조합니다.
        insn=word; // 직접 넣은 명령의 이진 필드는 생성기의 오류와 독립적입니다.
        @(negedge clk); // 상승 에지의 비차단 대입이 끝난 뒤 읽습니다.
        if ({pc,valid,trap,halted}!=={expected_pc,v,t,t}) $fatal(1,"decode %h pc=%h",word,pc); // 이 시험에서는 EBREAK를 쓰지 않습니다.
    endtask // 성공한 거래의 데이터는 호출한 쪽에서 검사합니다.
    initial begin // 수동 벡터로 경계 조건을 하나씩 고립시킵니다.
        @(negedge clk); rst_n=1; // 첫 리셋을 끝냅니다.
        step(32'h00100013,4,0,0); // ADDI x0,x0,1은 저장되지 않아야 합니다.
        step(32'hfff00093,8,0,0); // ADDI x1,x0,-1의 결과는 0xffffffff입니다.
        step(32'h00102023,8,1,0); // SW x1,0(x0)로 두 값을 동시에 관찰합니다.
        if (addr!==0 || wdata!==32'hffffffff || write!==1) $fatal(1,"zero/sign"); // 주소 0과 쓰기값 -1을 함께 검증합니다.
        rst_n=0; step(0,0,0,0); rst_n=1; // 대기 중 쓰기를 리셋하고 단일 거래를 취소합니다.
        step(32'h00002003,0,1,0); // LW x0,0(x0)도 버스 요청은 나갑니다.
        if (write!==0 || addr!==0) $fatal(1,"discard LW"); // 방향을 잘못 선택하면 장치를 변경할 수 있습니다.
        ready=1; rdata=123; step(32'h00002003,4,0,0); ready=0; // 읽기값은 버려야 합니다.
        step(32'h00002023,4,1,0); // SW x0,0(x0)로 읽기 후의 x0을 검증합니다.
        if (wdata!==0 || addr!==0) $fatal(1,"x0 changed"); // 버린 데이터가 관측되면 실패입니다.
        ready=1; step(32'h00002023,8,0,0); ready=0; // 쓰기가 완료되면 다음 명령으로 갑니다.
        step(32'h00001163,12,0,0); // BNE x0,x0,+2는 이동하지 않으므로 예외가 없습니다.
        step(32'h00000163,12,0,1); // BEQ x0,x0,+2는 잘못 정렬된 대상으로 이동하려 합니다.
        rst_n=0; step(0,0,0,0); rst_n=1; // 분기 실패의 영향을 제거합니다.
        step(32'h00202083,0,0,1); // LW x1,2(x0)은 버스 접근 전에 실패합니다.
        rst_n=0; step(0,0,0,0); rst_n=1; // 다음 실패는 새 실행으로 구분합니다.
        step(32'h00002123,0,0,1); // SW x0,2(x0) 역시 발행되지 않습니다.
        rst_n=0; step(0,0,0,0); rst_n=1; // 미지원 명령은 별도의 반례입니다.
        step(32'h00000083,0,0,1); // LB x1,0(x0)을 LW로 잘못 실행해서는 안 됩니다.
        $display("PASS DECODE x0 sign reset branch misaligned illegal"); // 검사한 항목을 로그에 남깁니다.
        $finish; // 모든 직접 명령을 소진했습니다.
    end // 부트 순서는 tb_core에서 검증합니다.
endmodule // 이 테스트벤치는 합성 대상이 아닙니다.
`default_nettype wire // 다음 소스의 기본값을 복구합니다.
