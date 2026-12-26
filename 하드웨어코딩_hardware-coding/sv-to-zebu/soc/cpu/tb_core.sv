`timescale 1ns/1ps // 벽시계와 구분하여 모의 시간 한도를 정합니다.
`default_nettype none // 잘못 쓴 관측 신호의 암시적 생성을 막습니다.
module tb_core; // 주변장치 대신 프로그램 가능한 응답기로 CPU만 검사합니다.
    logic clk=0, rst_n=0, enable=0, ready=0, error=0; // 0으로 시작하여 첫 클록부터 초기화합니다.
    logic [31:0] rdata; // 유효하지 않은 읽기 결과에는 X를 넣습니다.
    wire [31:0] pc, addr, wdata; // 실행 순서와 실제 요청을 각각 비교합니다.
    wire valid, write, halted, trap; // 정상 종료와 예상된 실패를 구분합니다.
    rv_core dut(.*); // SoC에 들어가는 ROM과 실행부를 그대로 연결합니다.
    always #2 clk=~clk; // 입력은 하강 에지에서 바꾸고 상승 에지에서 샘플합니다.
    initial #400000 $fatal(1,"CPU timeout"); // 완전히 멈춘 거래는 폴링 횟수만으로 발견되지 않습니다.

    task automatic run(input integer mode); // 모드마다 리셋과 새 파일로 시작합니다.
        integer f, rows, tries, count; // 정적 동작 수와 실제 거래 수를 구분합니다.
        reg [255:0] header; // 첫 줄의 열 제목을 읽어 넘깁니다.
        reg [7:0] op; // W와 R은 한 번, P는 목표 상태가 될 때까지 반복합니다.
        reg [31:0] at, expected, ip; // 예상 주소, 데이터, 해당 명령의 PC입니다.
        reg [96:0] held; // 대기 전후의 PC·주소·방향·데이터를 모두 보존합니다.
        begin // task는 같은 신호를 구동하므로 모드를 순차 실행합니다.
            @(negedge clk); rst_n=0; enable=0; ready=0; error=0; // 지난 실행의 실패를 지웁니다.
            repeat(2) @(negedge clk); rst_n=1; // 클록이 들어온 뒤 리셋을 해제합니다.
            repeat(2) @(negedge clk); // enable이 낮은 동안 실행하면 안 됩니다.
            if ({valid,halted,trap,pc}!==35'b0) $fatal(1,"idle"); // 시작 전 부작용을 거부합니다.
            f=$fopen("cpu/transactions.csv","r"); // soc 폴더에서 실행하는 상대 경로입니다.
            if (f==0 || !$fgets(header,f)) $fatal(1,"no table"); // 빈 표를 정상 종료로 보지 않습니다.
            rows=0; tries=0; count=0; enable=1; // 첫 명령의 실행을 허용합니다.
            while (!halted) begin // 종료 신호는 요청 사이에도 올라올 수 있습니다.
                @(negedge clk); // 등록된 요청이 안정된 시점에 관찰합니다.
                if (valid) begin // 새 요청마다 하나의 응답만 만듭니다.
                    if (tries==0) begin // 같은 상태를 폴링할 때는 기존 행을 재사용합니다.
                        if ($fscanf(f,"%c,%h,%h,%h\n",op,at,expected,ip)!=4) $fatal(1,"extra request"); // 표 밖의 요청입니다.
                        rows=rows+1; // 폴링의 중복을 제거한 동작 수입니다.
                    end // 읽은 행을 지금 제시한 요청과 대조합니다.
                    if (pc!==ip || addr!==at || write!==(op=="W")) $fatal(1,"request pc=%h row=%0d",pc,rows); // 순서 검사를 먼저 합니다.
                    if (write && wdata!==expected) $fatal(1,"bad store %h",addr); // 쓰기는 실제 데이터까지 비교합니다.
                    held={pc,addr,write,wdata}; // 정지 중 첫 값을 기준으로 삼습니다.
                    error=1; rdata='x; enable=0; // 준비 전의 오류와 정지 요청은 대기 거래를 취소하지 못합니다.
                    repeat (rows%4) begin // 0~3주기 지연을 순환합니다.
                        @(negedge clk); // 기다리는 동안 한 상승 에지가 지났습니다.
                        if ({pc,addr,write,wdata}!==held || valid!==1 || halted!==0) $fatal(1,"changed under stall"); // 오류 조기 소비도 검출합니다.
                    end // 이제 응답을 유효하게 만듭니다.
                    ready=1; error=(mode==4 && rows==2); // 첫 읽기를 버스 오류로 끝내는 별도 실행입니다.
                    rdata=expected; // 기본적으로 기댓값을 돌려줍니다.
                    if (op=="P" && tries<2) rdata=0; // 실제 분기가 뒤로 두 번 돌아가게 합니다.
                    if (mode==1 && at=='h3008) rdata=expected^1; // 합계의 최하위 비트를 뒤집습니다.
                    if (mode==2 && at=='h3004) rdata=1; // 응답은 계속되지만 DMA가 끝나지 않습니다.
                    if (mode==3 && at=='h3004) rdata=4; // DMA가 오류를 즉시 보고합니다.
                    tries=(op=="P" && rdata!=expected) ? tries+1 : 0; // 일치한 뒤에만 다음 행으로 갑니다.
                    @(negedge clk); ready=0; error=0; enable=1; // 완료 직후 새 명령을 허용합니다.
                    if (valid!==0) $fatal(1,"double completion"); // 완료한 요청을 제거했는지 확인합니다.
                    count=count+1; // 완료된 모든 거래를 셉니다.
                end // 거래가 없는 동안은 내부 명령이 전진합니다.
            end // 종료 위치는 모드마다 달라야 합니다.
            $fclose(f); // 다음 모드에서 같은 표를 처음부터 읽습니다.
            if (halted!==1 || trap!==(mode!=0)) $fatal(1,"stop flags"); // 오류를 정상으로 처리하면 실패입니다.
            if (pc!==(mode==0 ? 'h244 : mode==4 ? 'h10 : 'h248)) $fatal(1,"stop pc %h",pc); // 하드웨어와 펌웨어 오류를 구분합니다.
            if (mode==0 && (rows!=47 || count!=55)) $fatal(1,"incomplete boot"); // 47개 동작과 8개의 추가 폴링입니다.
            if ((mode==1 && rows!=42) || (mode==2 && tries!=2047) || (mode==3 && tries!=1) || (mode==4 && count!=2)) $fatal(1,"fault escaped"); // 각 경로의 최초 검출 지점을 고정합니다.
            repeat(3) @(negedge clk); // 정지 후 실행이 재개되지 않는지도 봅니다.
            if (valid!==0 || halted!==1 || trap!==(mode!=0)) $fatal(1,"restart"); // 리셋 없는 재시작은 금지합니다.
            $display("CPU mode=%0d rows=%0d count=%0d tries=%0d pc=%08h trap=%b",mode,rows,count,tries,pc,trap); // 회귀 기록을 남깁니다.
        end // 모든 모드가 같은 실행부를 사용합니다.
    endtask // 시험마다 전원을 새로 만들지 않고 리셋만 사용합니다.

    integer i; // 정상 한 번과 오류 네 번입니다.
    initial begin // 외부 모드 선택 없이 전체 회귀를 재현합니다.
        for (i=0;i<5;i=i+1) run(i); // 불일치와 시간 초과는 모두 검출되어야 합니다.
        $display("PASS CPU boot=1 faults=4 polls=2047"); // 음성 시험을 통과한 경우에만 출력합니다.
        $finish; // 무한 클록을 끝냅니다.
    end // 명령별 예외는 별도 시험에서 직접 넣습니다.
endmodule // 이 검증은 주변장치 본체의 결과를 입증하지 않습니다.
`default_nettype wire // 파일 뒤에 기본 설정을 복구합니다.
