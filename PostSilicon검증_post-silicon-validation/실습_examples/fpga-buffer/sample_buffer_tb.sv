`timescale 1ns/1ps

module sample_buffer_tb;
    logic clk = 0;   // 초기값 0에서 클록을 시작합니다.
    logic reset = 1; // 리셋 상태에서 출발합니다.
    logic in_valid = 0, in_ready;
    logic out_valid, out_ready = 0;
    logic [7:0] in_data = 0, out_data;

    sample_buffer dut (  // 포트 이름으로 실습 회로에 신호를 연결합니다.
        .clk(clk), .reset(reset),
        .in_valid(in_valid), .in_ready(in_ready), .in_data(in_data),
        .out_valid(out_valid), .out_ready(out_ready), .out_data(out_data)
    );
    always #5 clk = !clk;  // 5 ns마다 값을 반전해 10 ns 주기의 클록을 만듭니다.

    task automatic step(
        input integer id,
        input logic valid_in, ready_out,
        input logic [7:0] data_in,
        input logic expected_ready, expected_valid,
        input logic [7:0] expected_data
    );
        @(negedge clk);  // 회로가 샘플링하는 에지와 다른 시점에 입력을 바꿉니다.
        in_valid = valid_in;
        out_ready = ready_out;
        in_data = data_in;
        #1;  // 조합 출력이 갱신된 뒤 다음 상승 에지 전에 관측합니다.
        if (in_ready !== expected_ready || out_valid !== expected_valid)
            $fatal(1, "FAIL step=%0d handshake", id);  // X 값도 기대와 다른 것으로 판단합니다.
        if (expected_valid && out_data !== expected_data)
            $fatal(1, "FAIL step=%0d data", id);  // 유효한 값에 대해서만 데이터를 대조합니다.
        @(posedge clk);  // 한 번의 샘플링을 기다린 뒤 다음 단계로 넘어갑니다.
    endtask

    initial begin
        repeat (2) @(posedge clk);  // 두 번의 리셋 에지를 보냅니다.
        @(negedge clk);
        reset = 0;
        step(1, 1, 0, 8'ha1, 1, 0, 8'h00);  // 빈 버퍼로 A1을 보냅니다.
        step(2, 1, 0, 8'hb2, 0, 1, 8'ha1);  // 정체 중이며 A1이 유지됩니다.
        step(3, 1, 0, 8'hb2, 0, 1, 8'ha1);  // 송신도 아직 수락되지 않은 B2를 그대로 둡니다.
        step(4, 1, 1, 8'hb2, 1, 1, 8'ha1);  // A1 송신과 B2 수신이 같은 에지에 일어납니다.
        step(5, 0, 1, 8'h00, 1, 1, 8'hb2);  // B2를 꺼냅니다.
        step(6, 0, 0, 8'h00, 1, 0, 8'h00);  // 더 이상 보관한 값이 없습니다.
        step(7, 1, 0, 8'hc3, 1, 0, 8'h00);  // 리셋 전에 C3을 새로 보관합니다.
        @(negedge clk);
        reset = 1;  // C3가 아직 전송되지 않은 상태에서 동기 리셋을 요청합니다.
        in_valid = 0;
        @(posedge clk);
        @(negedge clk);
        reset = 0;
        step(8, 0, 1, 8'h00, 1, 0, 8'h00);  // 리셋 뒤 C3가 전달되지 않습니다.
        $display("PASS 8 FPGA buffer checks");
        $finish;
    end
endmodule
