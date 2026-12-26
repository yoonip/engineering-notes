`timescale 1ns/1ps // 통합 시험에서 지연과 파형의 단위를 맞춥니다.
`default_nettype none // 배선 오탈자가 암시적 1비트 신호로 굳지 않게 합니다.
module rv_core( // 명령 메모리는 코어 안에 두어 데이터 버스 경쟁에서 분리합니다.
    input wire clk, rst_n, enable, // enable은 부팅 전 대기와 명령 사이 정지에만 씁니다.
    output wire valid, write, // valid가 1인 동안에만 write가 접근 방향을 뜻합니다.
    output wire [31:0] addr, wdata, // 주소 단위는 바이트이고 접근 폭은 한 워드입니다.
    input wire ready, error, // ready와 valid가 함께 1인 에지에서만 오류를 읽습니다.
    input wire [31:0] rdata, // 읽기 완료 에지에서만 레지스터에 복사합니다.
    output wire halted, trap, // 두 신호를 함께 보면 정상 정지와 실패를 구별할 수 있습니다.
    output wire [31:0] pc // 정지한 명령의 바이트 주소를 외부에서 볼 수 있습니다.
); // 버스에 발행한 요청은 하나씩 끝냅니다.
    wire [31:0] insn; // PC를 바꾸지 않으면 같은 명령을 계속 볼 수 있습니다.
    boot_rom rom(.pc(pc), .insn(insn)); // 메모리 파일을 실행 중에 열 필요가 없습니다.
    rv_execute core(.*); // 위 신호와 insn을 동일한 포트 이름으로 연결합니다.
endmodule // 이 경계 밖에는 레지스터 파일이나 내부 상태를 노출하지 않습니다.

module rv_execute( // ROM을 떼고도 실제 실행부에 결함 명령을 넣을 수 있습니다.
    input wire clk, rst_n, enable, // 리셋은 모든 정지 원인보다 우선합니다.
    input wire [31:0] insn, // 현재 pc가 지정한 32비트 명령입니다.
    output logic valid, write, // 요청 상태를 저장해 조합 피드백을 피합니다.
    output logic [31:0] addr, wdata, // 느린 대상이 기다리는 동안 값이 바뀌면 안 됩니다.
    input wire ready, error, // 응답이 따로 오지 않는 단일 완료 규약입니다.
    input wire [31:0] rdata, // LW의 목적 레지스터에 쓸 결과입니다.
    output logic halted, trap, // 오류는 리셋할 때까지 유지합니다.
    output logic [31:0] pc // 다음 명령은 정상 완료 후에만 선택합니다.
); // 아래에서 모든 상태는 같은 클록으로 갱신합니다.
    logic [31:0] x [0:31]; // x0은 읽기 경로와 쓰기 경로 양쪽에서 보호합니다.
    wire [4:0] rd=insn[11:7]; // I형과 U형의 목적지는 같은 비트 위치입니다.
    wire [4:0] rs1=insn[19:15]; // 첫 번째 피연산자 또는 메모리의 기준 주소입니다.
    wire [4:0] rs2=insn[24:20]; // 분기 비교값 또는 저장 데이터입니다.
    wire [31:0] a=(rs1==0) ? 32'd0 : x[rs1]; // x0은 저장 내용과 무관하게 항상 0입니다.
    wire [31:0] b=(rs2==0) ? 32'd0 : x[rs2]; // SW로 0을 보낼 때도 같은 규칙입니다.
    wire [6:0] op=insn[6:0]; // 먼저 대분류를 고르고 세부 기능을 검사합니다.
    wire [2:0] fn3=insn[14:12]; // LW와 바이트 읽기처럼 op가 같은 명령을 구분합니다.
    wire [31:0] imm_i={{20{insn[31]}},insn[31:20]}; // 음수 상수와 역방향 주소를 보존합니다.
    wire [31:0] imm_s={{20{insn[31]}},insn[31:25],insn[11:7]}; // SW에는 rd가 없어 그 자리에 하위 5비트를 넣습니다.
    wire [31:0] imm_b={{19{insn[31]}},insn[31],insn[7],insn[30:25],insn[11:8],1'b0}; // B형의 흩어진 오프셋을 바이트 단위로 조립합니다.
    wire lui=(op==7'h37); // 상위 20비트로 각 MMIO 페이지의 기준 주소를 만듭니다.
    wire addi=(op==7'h13 && fn3==0); // 상수 생성과 반복 횟수 감소에 씁니다.
    wire andi=(op==7'h13 && fn3==7); // DMA의 오류 표시만 분리할 수 있습니다.
    wire load=(op==7'h03 && fn3==2); // 정렬된 32비트 LW만 지원합니다.
    wire store=(op==7'h23 && fn3==2); // 하위 바이트 쓰기 신호가 없어 SW만 지원합니다.
    wire branch=(op==7'h63 && (fn3==0 || fn3==1)); // BEQ와 BNE 이외의 비교는 거부합니다.
    wire take=(a==b) ^ fn3[0]; // BEQ는 같을 때, BNE는 다를 때 이동합니다.
    wire [31:0] next_pc=pc+32'd4; // 압축 명령이 없으므로 한 명령의 길이는 4바이트입니다.
    wire [31:0] target=pc+imm_b; // 분기 기준점은 현재 명령의 주소입니다.
    wire [31:0] effective=a+(store ? imm_s : imm_i); // 기준 주소와 변위를 더한 뒤 정렬을 확인합니다.
    wire [31:0] result=lui ? {insn[31:12],12'b0} : (andi ? (a & imm_i) : (a+imm_i)); // 32비트 덧셈의 넘침은 버립니다.
    logic [4:0] pending_rd; // 오래 걸린 읽기의 목적지를 발행 시점에 저장합니다.
    integer k; // 교육용으로 리셋 직후의 범용 레지스터 값을 모두 정의합니다.
    always_ff @(posedge clk or negedge rst_n) begin // PC와 버스 상태를 한 곳에서만 갱신합니다.
        if (!rst_n) begin // 시스템 차원에서 미완료 거래도 취소해야 합니다.
            pc<=0; // 리셋 벡터는 ROM의 첫 워드입니다.
            valid<=0; // 리셋 중에 유효한 쓰기가 보이면 안 됩니다.
            write<=0; // 초기 파형의 방향을 읽기로 고정합니다.
            addr<=0; // 아직 발행하지 않은 주소를 예측 가능한 값으로 둡니다.
            wdata<=0; // 초기 버스에 X가 남지 않도록 합니다.
            pending_rd<=0; // 리셋 이전 대상 레지스터를 폐기합니다.
            halted<=0; // 이전 종료를 지워 부팅을 허용합니다.
            trap<=0; // 새로운 실행과 이전 실패를 구분합니다.
            for (k=0;k<32;k=k+1) x[k]<=0; // 초기화 비용은 합성 보고서에서 따로 봅니다.
        end else if (valid) begin // 발행된 거래는 새 명령이나 enable보다 우선합니다.
            if (ready) begin // 이 블록에 들어온 한 에지가 완료 사건입니다.
                valid<=0; // 완료된 쓰기를 다음 주기에 반복하지 않습니다.
                if (error) begin // 실패한 읽기값이나 다음 PC를 확정하지 않습니다.
                    trap<=1; // 정상 정지와 다르게 오류를 표시합니다.
                    halted<=1; // 같은 주소에 자동 재시도하지 않습니다.
                end else begin // 성공한 거래만 명령 완료로 인정합니다.
                    if (!write && pending_rd!=0) x[pending_rd]<=rdata; // LW x0도 거래 자체는 수행합니다.
                    pc<=next_pc; // 대기 시간과 무관하게 딱 한 번만 증가합니다.
                end // 오류가 난 경우 PC는 원인 명령에 남습니다.
            end // ready가 낮으면 모든 요청 필드를 그대로 보유합니다.
        end else if (enable && !halted) begin // 다음 명령을 시작해도 되는 유일한 조건입니다.
            if (lui || addi || andi) begin // 즉시 계산되는 명령은 한 주기에 끝납니다.
                if (rd!=0) x[rd]<=result; // x0에 쓰라는 명령도 PC는 전진합니다.
                pc<=next_pc; // 다음 주기에 방금 쓴 값을 읽을 수 있습니다.
            end else if (branch && (!take || target[1:0]==0)) begin // 실제 이동할 때만 정렬 예외를 검사합니다.
                pc<=take ? target : next_pc; // 조건이 거짓이면 순차 실행을 계속합니다.
            end else if ((load || store) && effective[1:0]==0) begin // 잘못 정렬된 요청은 밖으로 내보내지 않습니다.
                valid<=1; // 다음 에지부터 상대가 완료할 수 있습니다.
                write<=store; // 접근 방향을 요청과 함께 보존합니다.
                addr<=effective; // 단일 32비트 주소를 고정합니다.
                wdata<=store ? b : 32'd0; // 읽기 중에는 불필요한 내부 값을 내보내지 않습니다.
                pending_rd<=rd; // 쓰기 완료 때는 이 값을 쓰지 않습니다.
            end else begin // EBREAK와 잘못된 명령 및 주소가 이곳에 모입니다.
                halted<=1; // 현 PC를 보존하고 추가 발행을 금지합니다.
                trap<=(insn!=32'h0010_0073); // 이 실행 환경에서만 EBREAK를 정상 정지로 간주합니다.
            end // 다른 SYSTEM 명령은 정의되지 않은 동작으로 흘리지 않습니다.
        end // enable이 낮거나 이미 정지했다면 상태를 유지합니다.
    end // 대기 없는 명령과 MMIO 모두 동일한 순서로 완료됩니다.
endmodule // 인터럽트, 캐시, 권한 전환은 이 실행부의 범위 밖입니다.
`default_nettype wire // 뒤에서 읽는 독립 소스에 지시어가 남지 않게 합니다.
