`timescale 1ns/1ps  // TB와 동일한 시간 단위입니다.
`default_nettype none  // 인터페이스 오탈자를 컴파일 오류로 검출합니다.
module io_devices (  // 0x13xx의 장치별 정책을 이 블록에 모읍니다.
    input wire clk, rst_n, sel, write,                  // sel에는 상위 주소와 정렬 검사가 반영됐습니다.
    input wire [7:0] off, input wire [31:0] wdata,     // 오프셋은 워드 번호가 아닌 바이트 단위입니다.
    output wire done, bad, output logic [31:0] rd,     // rd는 성공한 읽기에서만 의미가 있습니다.
    output wire uart_tx_o, input wire uart_rx_i,       // UART는 비동기 시리얼 데이터를 받습니다.
    output wire spi_cs_n, spi_clk, spi_mosi, input wire spi_miso, // SPI는 자체 SCLK 기준으로 전송합니다.
    output wire pwm_o, tick_o                          // 소프트웨어가 읽지 않아도 동작하는 두 출력입니다.
);
    logic [15:0] pair_q;                               // 더할 두 부호 있는 바이트를 한 쓰기로 바꿉니다.
    wire signed [7:0] sum_a, sum_b;                    // 두 포화 덧셈 구현을 동일 입력으로 비교합니다.
    wire clipped;                                      // 포화 시 원래의 범위 초과를 알려 줍니다.
    satadd add_a(.a($signed(pair_q[7:0])), .b($signed(pair_q[15:8])), .result(sum_a), .clipped(clipped)); // 부호 차이 검출 구현입니다.
    sat8 add_b(.a($signed(pair_q[7:0])), .b($signed(pair_q[15:8])), .y(sum_b)); // 경계 비교 구현으로 결과를 대조합니다.

    wire push, pop, full, empty;                       // FIFO 부수 효과는 승인한 에지에서만 발생합니다.
    wire [7:0] first; wire [1:0] depth;                // 깊이 3의 점유 수는 두 비트면 됩니다.
    fifo #(.DEPTH(3), .WIDTH(8)) queue (               // 2의 거듭제곱이 아닌 깊이에서 래핑을 시험합니다.
        .clk(clk), .rst_n(rst_n), .put(push), .take(pop), // 꽉 참과 비어 있음을 검사한 뒤에만 요청합니다.
        .din(wdata[7:0]), .dout(first), .full(full), .empty(empty), .used(depth) // 선두를 읽고 같은 에지에서 제거합니다.
    );
    logic [3:0] duty; logic en; wire [2:0] phase; wire [1:0] count;                        // 펄스 폭과 카운터 활성화를 독립적으로 저장합니다.
    pwm #(.W(3)) wave(.clk(clk), .rst_n(rst_n), .duty(duty), .pulse(pwm_o), .phase(phase)); // 8단계 주기의 경계에서만 적용합니다.
    tick #(.PERIOD(4)) timer(.clk(clk), .rst_n(rst_n), .en(en), .pulse(tick_o), .count(count)); // 활성 에지 네 번마다 한 번 올립니다.

    wire start_u, u_busy, u_valid, frame;              // 송신 중 여부와 수신 완료는 서로 다른 사건입니다.
    wire [7:0] u_byte;                                 // 정상 정지 비트를 확인한 뒤 바이트가 나옵니다.
    uart_tx #(.CLKS(8)) tx (.clk(clk), .rst_n(rst_n), .send(start_u), // 시뮬레이션에서는 한 비트를 여덟 주기 유지합니다.
        .tx_byte(wdata[7:0]), .tx(uart_tx_o), .busy(u_busy)); // 송신 중 재시작을 막습니다.
    uart_rx #(.CLKS(8)) rx (.clk(clk), .rst_n(rst_n), .rx(uart_rx_i), // 외부 핀을 기존 수신기의 동기화기로 보냅니다.
        .rx_byte(u_byte), .valid(u_valid), .frame_error(frame)); // 정지 비트 오류를 성공과 구분합니다.
    logic u_open, u_done, u_fail;                      // 한 요청이 채운 한 결과만 보관합니다.
    logic [6:0] age; logic [7:0] u_saved;              // 늦은 읽기에도 오류와 결과가 사라지지 않게 합니다.
    wire start_s, s_busy, s_valid; wire [7:0] s_byte;   // SPI는 전송 길이가 고정이고 상대의 별도 ACK가 없습니다.
    spi #(.HALF(2)) serial (                            // SCLK의 반 주기를 두 시스템 클록으로 정합니다.
        .clk(clk), .rst_n(rst_n), .start(start_s), .data_tx(wdata[7:0]), // 쓰기 승인에서 MOSI 전송을 시작합니다.
        .cs_n(spi_cs_n), .sclk(spi_clk), .mosi(spi_mosi), .miso(spi_miso), // 외부 장치와 연결되는 네 선입니다.
        .busy(s_busy), .done(s_valid), .data_rx(s_byte) // 마지막 하강 에지 후 CS 해제를 기다린 결과입니다.
    );
    logic s_open, s_done;                             // 한 주기의 done을 읽을 때까지 보존합니다.
    wire sample, hit;                                  // 매 클록 대신 승인한 비트마다 한 칸 전진합니다.
    detect101 matcher(.clk(clk), .rst(!rst_n), .ce(sample), .bit_in(wdata[0]), .hit(hit)); // 공백은 입력 0이 아닙니다.
    wire start_m, m_valid; wire [15:0] product;         // 곱셈 파이프라인의 완료는 요청보다 늦습니다.
    logic m_open, m_done;                              // 결과를 읽기 전에 다음 요청이 덮어쓰지 못하게 합니다.
    mul_bias math(.clk(clk), .rst(!rst_n), .vin(start_m), // 한 번 승인한 입력을 한 번만 주입합니다.
        .a({4'b0,wdata[3:0]}), .b({4'b0,wdata[7:4]}), .bias({4'b0,wdata[11:8]}), // 각 피연산자는 부호 없는 네 비트입니다.
        .vout(m_valid), .result(product));             // 다음 입력이 없으면 기존 결과 레지스터가 유지됩니다.

    logic [31:0] word_q; logic [3:0] mask;              // 같은 워드를 여러 조합 IP에 동시에 보냅니다.
    wire [31:0] packed_word; wire [2:0] used;         // 유효 바이트 수를 상태에 담아 0과 무효를 구별합니다.
    wire [3:0] ones, gray, binary; wire [7:0] grant;   // 계산 결과의 최대 범위에 맞춘 폭입니다.
    lane_pack lanes(.word(word_q), .valid(mask), .compact(packed_word), .used(used)); // 선택한 바이트를 낮은 위치부터 채웁니다.
    popcount bits(.mask(word_q[7:0]), .count(ones));  // 하위 바이트에서 1의 개수는 최대 8입니다.
    priority_low select_low(.req(word_q[7:0]), .grant(grant)); // 최하위 요청 하나만 남깁니다.
    gray_codec code(.binary(word_q[3:0]), .code(gray), .decoded(binary)); // 변환과 복원을 같은 입력에서 확인합니다.

    logic deny, stall;                                 // 실패와 아직 진행 중인 요청을 따로 판정합니다.
    always @* begin                                    // 모든 오프셋에 응답을 정의해 래치를 피합니다.
        deny = 0; stall = 0; rd = 0;                   // 명시적으로 기다리는 장치 외에는 같은 에지에 응답합니다.
        case (off)                                     // 상위 주소를 통과한 다음에도 8비트 전부를 비교합니다.
            8'h00: begin                               // 양수와 음수 포화를 구분할 수 있는 두 입력입니다.
                rd = {22'b0,(sum_a != sum_b),clipped,sum_a}; // 9번은 불일치, 8번은 포화, 하위는 결과입니다.
                deny = write && |wdata[31:16];         // 두 바이트를 넘는 쓰기가 조용히 잘리지 않게 합니다.
            end
            8'h04: begin                               // 단일 CPU가 대기한 채 스스로 FIFO를 비울 수 없습니다.
                rd = {24'b0, first};                   // 제거하기 직전의 선두를 반환합니다.
                deny = write ? (full || |wdata[31:8]) : empty; // 진행 불가능한 입력은 즉시 실패로 끝냅니다.
            end
            8'h08: begin rd={28'b0,duty}; deny=write && wdata>8; end // duty 8은 항상 켜짐입니다.
            8'h0c: begin rd={31'b0,en}; deny=write && wdata>1; end // 한 비트 이외의 설정은 받지 않습니다.
            8'h10: begin                               // 송신과 다음 수신을 묶은 단일 작업입니다.
                rd = {24'b0,u_saved};                  // 외부의 이후 패킷이 이전 결과를 덮지 못합니다.
                deny = write ? (u_open || u_busy || |wdata[31:8]) : (!u_open || u_fail); // 오류를 읽으면 작업을 닫습니다.
                stall = !write && u_open && !u_done;  // 송신한 요청의 결과만 기다립니다.
            end
            8'h14: begin                               // SPI는 응답 바이트를 별도 레지스터에 보관합니다.
                rd = {24'b0,s_byte};                   // 읽기 전 재시작을 차단하므로 안정적입니다.
                deny = write ? (s_open || s_busy || |wdata[31:8]) : !s_open; // 요청 없는 읽기는 실패합니다.
                stall = !write && s_open && !s_done;  // 프레임이 끝나야 상위에서 소비할 수 있습니다.
            end
            8'h18: begin                               // 상태 관찰은 결과를 소비하지 않습니다.
                rd = {19'b0,used,depth,m_done,m_open,s_done,s_open,u_fail,u_done,u_open,u_busy}; // 낮은 비트부터 UART, SPI, 곱셈, FIFO, 바이트 수입니다.
                deny = write;                         // 상태를 소프트웨어가 임의로 바꾸지 못하게 합니다.
            end
            8'h1c: begin rd={31'b0,hit}; deny=write && wdata>1; end // 직전 표본까지의 101 검출 결과입니다.
            8'h20: begin                               // 아직 미소비 상태인 계산을 덮어쓰지 않습니다.
                rd = {16'b0,product};                  // 결과가 유효한 경우에만 상위로 나갑니다.
                deny = write ? (m_open || |wdata[31:12]) : !m_open; // 12비트 입력의 범위를 지킵니다.
                stall = !write && m_open && !m_done;  // vout이 늦으면 버스도 기다립니다.
            end
            8'h24: rd = word_q;                        // 원본 전체를 읽어 바이트 순서를 대조합니다.
            8'h28: begin rd={28'b0,mask}; deny=write && wdata>15; end // 네 바이트에 하나씩 배정합니다.
            8'h2c: begin rd=packed_word; deny=write; end // 빈 바이트를 없앤 결과만 읽습니다.
            8'h30: begin rd={28'b0,ones}; deny=write; end // 입력 8비트의 합계를 읽습니다.
            8'h34: begin rd={24'b0,grant}; deny=write; end // 우선권 결과를 한 비트만 켜진 형태로 봅니다.
            8'h38: begin rd={28'b0,gray}; deny=write; end // 클록을 건너지 않고 변환식만 시험합니다.
            8'h3c: begin rd={28'b0,binary}; deny=write; end // 원래 하위 네 비트와 비교합니다.
            default: deny = 1;                         // 예약 영역을 성공으로 응답하지 않습니다.
        endcase
    end
    assign done = sel && !stall;                       // 요청이 없을 때는 어떤 완료도 만들지 않습니다.
    assign bad = done && deny;                         // 오류도 완료 에지에서 한 번만 표시합니다.
    wire wr = done && write && !bad;                   // 잘못된 쓰기가 상태를 바꾸지 못하게 합니다.
    wire consume = done && !write;                     // UART의 실패를 읽은 경우에도 이전 요청을 닫습니다.
    assign push = wr && off==8'h04;                    // 큐 입력은 성공한 쓰기 하나당 한 번입니다.
    assign pop = consume && !bad && off==8'h04;        // 빈 큐에서 인덱스가 바뀌면 안 됩니다.
    assign start_u = wr && off==8'h10;                 // 전송 중 새 값을 거절한 경우에는 시작하지 않습니다.
    assign start_s = wr && off==8'h14;                 // SPI 시작을 하드웨어가 한 번만 관측합니다.
    assign sample = wr && off==8'h1c;                  // CE가 낮으면 마지막 검출 결과를 보관합니다.
    assign start_m = wr && off==8'h20;                 // 유효한 피연산자만 곱셈기로 보냅니다.

    always_ff @(posedge clk or negedge rst_n) begin     // 제어 상태를 하나의 클록 도메인에 둡니다.
        if (!rst_n) begin                              // 외부 핀과 내부 작업이 안전하게 다시 시작합니다.
            pair_q<=0; duty<=0; en<=0; word_q<=0; mask<=0; // 기본 출력과 계산 입력을 0으로 둡니다.
            u_open<=0; u_done<=0; u_fail<=0; age<=0; u_saved<=0; // 이전 송수신 상태를 무효화합니다.
            s_open<=0; s_done<=0; m_open<=0; m_done<=0; // 완료가 늦게 나타나도 새 작업으로 오인하지 않습니다.
        end else begin
            if (wr && off==8'h00) pair_q<=wdata[15:0]; // 한 워드 쓰기로 두 피연산자를 함께 교체합니다.
            if (wr && off==8'h08) duty<=wdata[3:0];   // PWM IP가 다음 경계에 받아 갈 설정입니다.
            if (wr && off==8'h0c) en<=wdata[0];       // 카운터를 멈출 때 현재 위치는 보존됩니다.
            if (wr && off==8'h24) word_q<=wdata;      // 다섯 조합 결과의 공통 기준값입니다.
            if (wr && off==8'h28) mask<=wdata[3:0];   // 워드는 그대로 둔 채 바이트 선택만 바꿀 수 있습니다.
            if (start_u) begin                         // 요청마다 타임아웃 기준과 완료 상태를 다시 설정합니다.
                u_open<=1; u_done<=0; u_fail<=0; age<=0; // 읽기가 늦어도 타이머 시작은 쓰기 시점입니다.
            end else if (u_open && !u_done) begin      // 처리 중인 프레임만 캡처합니다.
                if (u_valid || frame || (&age)) begin  // 128번째 에지에 정상 수신이 있으면 성공이 우선합니다.
                    u_done<=1; u_fail<=!u_valid;       // 정지 비트 오류와 무응답은 실패로 보고합니다.
                    u_saved<=u_byte;                   // 다음 프레임 대신 이번 결과를 보존합니다.
                end else age<=age+1'b1;                // 클록이 진행한다는 전제에서 대기 시간을 제한합니다.
            end else if (consume && off==8'h10) begin  // 정상 또는 실패한 결과를 소비했습니다.
                u_open<=0; u_done<=0; u_fail<=0;       // 다음 작업에서 이전 완료가 보이지 않습니다.
            end
            if (start_s) s_open<=1;                    // SPI가 완료될 때까지 전송 슬롯을 예약합니다.
            if (s_valid && s_open) s_done<=1;          // done 펄스를 소프트웨어가 읽을 때까지 늘립니다.
            if (consume && off==8'h14) begin s_open<=0; s_done<=0; end // 데이터를 읽은 뒤 슬롯을 반환합니다.
            if (start_m) m_open<=1;                    // 결과가 오기 전에도 미완료 작업을 표시합니다.
            if (m_valid && m_open) m_done<=1;          // 계산 결과와 완료 표시가 함께 보이게 합니다.
            if (consume && off==8'h20) begin m_open<=0; m_done<=0; end // 곱셈기는 한 번에 한 결과만 보유합니다.
        end
    end
endmodule
`default_nettype wire  // 다른 파일의 암시적 선 설정을 침범하지 않습니다.
