`timescale 1ns/1ps  // 파형에서 10 ns마다 한 번 샘플링합니다.
`default_nettype none  // 관측선이 누락되면 컴파일을 중단합니다.
module tb_io;  // CPU 없이도 버스 경계, 잘못된 요청, 외부 핀을 분리해 확인합니다.
    logic clk=0, rst_n=0, valid=0, write=0;           // 첫 양의 에지는 리셋입니다.
    always #5 clk=~clk;                                // 외부 장치도 이 테스트 클록을 기준으로 모델링합니다.
    logic [31:0] addr=0, wdata=0;                      // 유휴 중에는 의미 없는 주소가 부수 효과를 내면 안 됩니다.
    wire ready, error; wire [31:0] rdata;              // 외부에서 보이는 응답만 기대값과 비교합니다.
    wire uart_tx_o, spi_cs_n, spi_clk, spi_mosi, pwm_o, tick_o; // 핀에서 직접 동작을 셉니다.
    logic [1:0] uart_mode=0;                           // 0은 루프백, 1은 무응답, 2는 계속 낮은 선입니다.
    wire uart_rx_i = uart_mode==0 ? uart_tx_o : uart_mode==1; // 실제 수신 FSM을 우회하지 않습니다.
    bit corrupt;                                       // 같은 검사기가 뒤집힌 SPI 선도 구별하는지 시험합니다.
    wire spi_miso = spi_mosi ^ corrupt;                // 직렬 비트 순서 자체는 그대로 둡니다.
    io_hub dut(.*);                                    // 같은 이름의 포트만 연결합니다.
    integer requests=0, errors=0, latency, wait_u, wait_s, wait_m; // 승인한 건만 결과에 셉니다.
    integer highs=0, ticks=0, rises=0, k;             // 모드 0의 표본 수와 독립 출력의 주기를 확인합니다.
    logic [7:0] spi_stream=0;                          // 순서가 틀려도 루프백만 통과하는 경우를 잡습니다.
    always @(posedge spi_clk) if (!spi_cs_n) begin    // 선택 구간의 상승 에지만 표본으로 셉니다.
        rises=rises+1; spi_stream={spi_stream[6:0],spi_mosi}; // MSB 우선으로 한 바이트를 재조립합니다.
    end
    always @(posedge clk) begin                        // 매 버스 에지에 공통으로 적용하는 검사입니다.
        if (!rst_n || !valid) begin                    // 취소 또는 빈 구간에 완료가 남으면 안 됩니다.
            if ({ready,error}!==2'b00) $fatal(1,"IO phantom completion");
        end
        if (error && !ready) $fatal(1,"IO early error"); // 오류는 실패한 완료의 일부입니다.
    end

    task automatic access(                             // 각 호출 사이에 valid를 내리지 않아 연속 거래가 가능합니다.
        input bit wr, input logic [31:0] a, v,        // v는 쓰기 값 또는 기대 읽기 값입니다.
        input bit expect_bad, input integer cycles     // 0이면 가변 지연, 그 외에는 정확한 에지 수입니다.
    );
        begin
            @(negedge clk);                            // DUT 표본 에지보다 반 주기 먼저 구동합니다.
            valid=1; write=wr; addr=a; wdata=wr ? v : 0; // 완료 전까지 모든 입력은 불변입니다.
            latency=0;                                 // 첫 인수 가능 에지를 1로 셉니다.
            do begin
                @(posedge clk); latency=latency+1;     // 시퀀셜 갱신 전 실제 요청자가 본 응답을 읽습니다.
                if (ready!==1 && ready!==0) $fatal(1,"IO unknown ready"); // X를 기다림으로 숨기지 않습니다.
                if (latency>150) $fatal(1,"IO timeout addr=%h",a); // UART 128주기 시간 초과보다 여유 있게 둡니다.
            end while (!ready);
            if (error!==expect_bad || rdata!==((wr || expect_bad) ? 32'd0 : v)) // 오류와 쓰기에서도 누설을 검사합니다.
                $fatal(1,"IO_MISMATCH addr=%08h wr=%b got=%08h expected=%08h err=%b",a,wr,rdata,v,error);
            if (cycles!=0 && latency!=cycles) $fatal(1,"IO latency addr=%h cycles=%0d",a,latency); // 누락된 대기 검출입니다.
            requests=requests+1; if (error) errors=errors+1;  // 각 호출은 승인 에지를 하나만 포함합니다.
        end
    endtask
    task automatic pause_bus(input integer count);     // 연속 접근과 의도적 공백을 분리합니다.
        begin
            @(negedge clk); valid=0;                   // 이전 요청을 다시 수락하지 않게 내립니다.
            repeat(count) @(posedge clk);              // 카운터나 직렬 전송은 이 동안에도 진행합니다.
        end
    endtask
    task automatic abort_write(input logic [31:0] a);  // 설정 단계 또는 주소 승인 직후의 리셋입니다.
        begin
            @(negedge clk); valid=1; write=1; addr=a; wdata=32'hbad; // 실패한 쓰기의 식별값입니다.
            @(posedge clk); if (ready!==0) $fatal(1,"IO abort setup"); // 아직 거래를 끝내지 않아야 합니다.
            @(negedge clk); valid=0; rst_n=0;          // 동기식 IP도 리셋을 볼 수 있게 유지합니다.
            repeat(2) @(posedge clk);                  // 은행과 브리지의 승인 상태를 함께 초기화합니다.
            @(negedge clk); rst_n=1;                   // 읽기 전에는 한 번의 빈 에지를 둡니다.
        end
    endtask

    initial begin
        corrupt=$test$plusargs("CORRUPT");            // 별도 실행에서 외부 SPI 회선의 모든 비트를 뒤집습니다.
        if ($test$plusargs("VCD")) begin               // 반복 회귀 중 불필요한 파일 생성을 줄입니다.
            $dumpfile("build/io.vcd"); $dumpvars(0,tb_io); // CPU 없이 브리지 상태를 직접 분석합니다.
        end
        repeat(3) @(posedge clk); @(negedge clk); rst_n=1; // 모든 동기식 블록이 리셋을 관측합니다.
        abort_write('h1004); access(0,'h1004,0,0,3);   // APB 미완료 쓰기가 복귀 후 재생되면 실패합니다.
        abort_write('h1104); access(0,'h1104,0,0,2);   // AXI의 주소와 데이터가 승인된 상태도 지웁니다.
        access(1,'h1004,'h123,0,3); access(0,'h1004,'h123,0,3); // APB 대기 한 주기를 포함합니다.
        access(1,'h1104,'h456,0,3); access(0,'h1104,'h456,0,2); // Lite 쓰기와 읽기는 지연이 다릅니다.
        access(0,'h1008,'h53495001,0,3); access(0,'h1108,'h53495001,0,2); // 읽기 전용 식별값입니다.
        access(1,'h1008,1,1,3); access(1,'h1108,1,1,3); // 종단에서 반환한 오류를 전달합니다.
        access(0,'h10fc,0,1,3); access(0,'h11fc,0,1,2); // 예약 오프셋은 임의의 레지스터에 별칭을 만들지 않습니다.
        access(1,32'h10001004,8,1,1); access(1,'h1005,9,1,1); // 상위 주소와 정렬 검사의 독립 사례입니다.
        access(0,'h1004,'h123,0,3);                   // 거절된 쓰기 두 건이 값을 바꾸지 않았는지 확인합니다.
        for (k=0;k<16;k=k+1) access(1,'h1200+k[31:0]*4,32'hf0000000+k[31:0],0,1); // 읽기 전에 각 워드부터 초기화합니다.
        access(1,'h1240,7,1,1); access(1,'h123e,9,1,1); // 상한 밖 주소와 마지막 워드 내 정렬 오류입니다.
        for (k=15;k>=0;k=k-1) access(0,'h1200+k[31:0]*4,32'hf0000000+k[31:0],0,2); // 역순 읽기로 별칭을 검출합니다.
        access(1,'h1300,'h017f,0,1); access(0,'h1300,'h17f,0,1); // 127+1의 양수 포화입니다.
        access(1,'h1300,'hff80,0,1); access(0,'h1300,'h180,0,1); // -128-1의 음수 포화입니다.
        access(1,'h1300,'hff01,0,1); access(0,'h1300,0,0,1); // -1+1은 포화 없이 0입니다.
        access(0,'h1304,0,1,1);                        // 비어 있는 큐에서 기다리면 단일 요청자가 진행할 수 없습니다.
        for (k=1;k<=3;k=k+1) access(1,'h1304,k[31:0],0,1); // 비거듭제곱 깊이의 마지막 위치까지 씁니다.
        access(1,'h1304,4,1,1); access(0,'h1318,'h300,0,1); // 실패한 쓰기가 점유 수를 바꾸면 안 됩니다.
        access(0,'h1304,1,0,1); access(1,'h1304,4,0,1); // 빈자리 한 칸을 반환하고 포인터를 래핑합니다.
        for (k=2;k<=4;k=k+1) access(0,'h1304,k[31:0],0,1); // 선두부터 기존 내용을 읽습니다.
        access(1,'h1308,3,0,1); access(1,'h1308,9,1,1); // 잘못된 duty가 유효한 값을 덮어쓰지 않습니다.
        access(0,'h1308,3,0,1); access(1,'h130c,1,0,1); // 타이머와 PWM을 동시에 가동합니다.
        pause_bus(12);                                 // PWM이 새 설정을 한 번 이상 반영한 뒤 측정합니다.
        repeat(16) begin
            @(posedge clk); highs=highs+(pwm_o ? 1 : 0); ticks=ticks+(tick_o ? 1 : 0); // 정수 주기 수를 측정해 시작 위상에 덜 민감합니다.
        end
        if (highs!==6 || ticks!==4) $fatal(1,"IO PWM/tick"); // 3/8과 1/4을 두 PWM 주기에 걸쳐 대조합니다.
        access(0,'h1310,0,1,1); access(0,'h1314,0,1,1); // 시작하지 않은 읽기는 무한히 기다리지 않습니다.
        access(1,'h1310,'h55,0,1); access(1,'h1310,'haa,1,1); // 미소비 UART 전송을 교체할 수 없습니다.
        access(0,'h1310,'h55,0,0); wait_u=latency;     // 송신 직후 읽기로 RX 완료 대기 경로를 거칩니다.
        access(1,'h1314,'h3c,0,1); access(1,'h1314,'hff,1,1); // SPI도 한 프레임만 보유합니다.
        access(0,'h1314,'h3c,0,0); wait_s=latency;     // 잘못된 외부 선은 이 주소에서 검출되어야 합니다.
        access(1,'h1314,'h96,0,1); pause_bus(43);      // 비대칭 패턴을 쓰고 완료를 늦게 읽습니다.
        access(0,'h1314,'h96,0,1);                    // 한 주기 done이 사라진 뒤에도 응답이 남아야 합니다.
        if (rises!=16 || spi_stream!==8'h96) $fatal(1,"IO SPI pins"); // MSB 우선과 전송 비트 수까지 봅니다.
        pause_bus(4); uart_mode=1;                     // 시작 비트가 없도록 외부 선을 높은 상태로 보존합니다.
        access(1,'h1310,'h55,0,1); access(0,'h1310,0,1,129); // 타이머 128에지 후 첫 완료 에지입니다.
        uart_mode=0; pause_bus(5);                      // 정상 루프백으로 복귀합니다.
        access(1,'h1310,'ha6,0,1); pause_bus(92); access(0,'h1310,'ha6,0,1); // 독립적인 다음 프레임으로 복구합니다.
        access(1,'h1310,'h55,0,1);                    // 정상 송신 후 시작 비트부터 외부 선을 강제로 내립니다.
        @(negedge clk); valid=0; uart_mode=2;          // 낮은 정지 비트로 프레임 오류를 유도합니다.
        access(0,'h1310,0,1,0);                        // 허용된 128주기를 모두 쓰기 전에 실패해야 합니다.
        if (latency>90) $fatal(1,"IO frame mistaken for timeout"); // 무응답과 프레임 오류의 경로를 분리합니다.
        uart_mode=0; pause_bus(16);                    // 남아 있는 프레임의 빈 구간까지 기다립니다.
        access(1,'h131c,1,0,1); pause_bus(5);          // 유휴 중 FSM이 0을 추가로 소비하면 안 됩니다.
        access(1,'h131c,0,0,1); pause_bus(7); access(1,'h131c,1,0,1); // 실제 입력열은 101입니다.
        pause_bus(4); access(0,'h131c,1,0,1);         // 결과가 한 주기 뒤에 사라지면 실패합니다.
        access(1,'h1320,'h123,0,1); access(0,'h1320,7,0,0); wait_m=latency; // 3×2+1이 돌아올 때까지 기다립니다.
        access(1,'h1320,'hfff,0,1); pause_bus(6);     // 최대 입력에서 결과 240을 생성합니다.
        access(1,'h1320,0,1,1); access(0,'h1320,240,0,1); // 완료된 결과의 무단 교체를 막습니다.
        access(1,'h1324,32'h44332211,0,1); access(1,'h1328,5,0,1); // 서로 떨어진 두 바이트를 선택합니다.
        access(0,'h132c,'h3311,0,1); access(0,'h1318,'h800,0,1); // 바이트 순서와 2개 선택을 검사합니다.
        access(1,'h1324,'h555,0,1); access(0,'h132c,'h55,0,1); // 값 0인 바이트도 유효한 선택입니다.
        access(0,'h1330,4,0,1); access(0,'h1334,1,0,1); // 0x55에 1이 네 개이며 최하위는 0번입니다.
        access(0,'h1338,7,0,1); access(0,'h133c,5,0,1); // 입력 5의 Gray 변환과 복원입니다.
        access(1,'h1330,7,1,1); access(0,'h1340,0,1,1); // 읽기 전용과 미지정 주소의 오류입니다.
        pause_bus(1);                                   // 마지막 완료가 다음 에지에 남지 않는지 확인합니다.
        if (wait_u<=1 || wait_s<=1 || wait_m<=1) $fatal(1,"IO absent blocking read"); // 대기 경로가 실제로 사용됐습니다.
        $display("PASS IO requests=%0d expected_errors=%0d uart=%0d spi=%0d mul=%0d pwm=%0d ticks=%0d", // 명령별 통계입니다.
                 requests,errors,wait_u,wait_s,wait_m,highs,ticks); // 대기는 첫 읽기 에지를 포함합니다.
        $finish;                                       // 의도한 오류도 모두 판정한 뒤 종료합니다.
    end
    initial begin #30000; $fatal(1,"IO watchdog"); end // 클록 정지나 루프 이탈 실패를 감시합니다.
endmodule
`default_nettype wire  // 다음 컴파일 단위에 설정을 남기지 않습니다.
