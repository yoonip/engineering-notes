`timescale 1ns/1ps  // 같은 시뮬레이션에서 시간과 정밀도를 일치시킵니다.
`default_nettype none  // 버스 포트 철자 오류가 암시적인 1비트 선이 되는 것을 막습니다.
module io_hub (  // 한 번에 하나의 요청만 받아 주소와 응답의 짝을 보존합니다.
    input wire clk, rst_n, valid, write,        // 요청자는 완료 에지까지 네트워크에 같은 요청을 제시합니다.
    input wire [31:0] addr, wdata,             // 바이트 주소를 검사한 다음 장치별 오프셋으로 바꿉니다.
    output wire ready, error,                  // ready가 높을 때만 요청자가 오류를 해석합니다.
    output wire [31:0] rdata,                  // 성공한 읽기만 버스의 유효 데이터로 내보냅니다.
    output wire uart_tx_o, input wire uart_rx_i,       // 보드와 검증 환경이 서로 다른 연결을 쓸 수 있게 핀을 노출합니다.
    output wire spi_cs_n, spi_clk, spi_mosi, input wire spi_miso, // SPI 모드 0에 필요한 선입니다.
    output wire pwm_o, tick_o                  // 버스 접근이 없는 동안에도 관측할 출력입니다.
);
    wire active = valid && rst_n;                       // 리셋 중에는 수락과 부수 효과 모두 막습니다.
    wire aligned = (addr[1:0] == 2'b00);               // 잘못된 주소를 아래 워드로 반올림하지 않습니다.
    wire apb = active && aligned && addr[31:8] == 24'h10; // 0x1000~10ff만 APB로 보냅니다.
    wire lite = active && aligned && addr[31:8] == 24'h11; // 상위 주소 전체를 비교해 거울 주소를 차단합니다.
    wire mem = active && aligned && addr[31:6] == 26'h48; // 0x1200~123f는 16개 워드뿐입니다.
    wire dev = active && aligned && addr[31:8] == 24'h13; // 0x13xx 내부의 미정의 오프셋도 후단에서 검사합니다.
    wire miss = active && !(apb || lite || mem || dev); // 없는 장치가 무한 대기를 유발하지 않게 종료합니다.
    wire [31:0] offset = {24'b0,addr[7:0]};           // APB와 Lite 은행은 0에서 시작하는 바이트 주소를 봅니다.

    logic enable;                                      // APB 설정과 접근을 구별하는 유일한 상태입니다.
    wire p_done, p_bad;                                // 기다림과 오류를 구분해야 실패를 완료로 보고할 수 있습니다.
    wire [31:0] p_rd;                                  // PRDATA는 마지막 접근 에지에만 사용합니다.
    always_ff @(posedge clk or negedge rst_n) begin     // 미완료 전송을 리셋으로 취소합니다.
        if (!rst_n) enable <= 0;                       // 복귀 직후에는 설정 단계부터 시작합니다.
        else enable <= apb && !p_done;                 // 기다리는 동안 유지하고 완료 다음 주기에는 반드시 내립니다.
    end
    apb_regs #(.WAIT_CYCLES(1)) bank_p (              // 한 번 대기시켜 PREADY 연장 경로도 시험합니다.
        .pclk(clk), .presetn(rst_n),                  // 버스와 같은 영역이므로 별도 CDC가 필요 없습니다.
        .psel(apb), .penable(enable), .pwrite(write), // 설정 에지와 접근 에지에 같은 방향을 제시합니다.
        .paddr(offset), .pwdata(wdata),               // 요청자가 보존한 원래 쓰기 데이터를 전달합니다.
        .pready(p_done), .pslverr(p_bad), .prdata(p_rd) // APB 자체의 접근 오류를 상위로 전파합니다.
    );

    logic sent_aw, sent_w, sent_ar;                    // 주소와 데이터가 독립적으로 승인될 수 있습니다.
    wire aw_ok, w_ok, ar_ok, b_ok, r_ok;              // 각 채널의 상대가 제시하는 준비 또는 유효 신호입니다.
    wire [1:0] b_code, r_code;                         // SLVERR와 DECERR의 상위 비트가 1입니다.
    wire [31:0] l_rd;                                  // R 채널 값은 AR 승인 때의 스냅숏입니다.
    wire aw = lite && write && !sent_aw;              // 먼저 끝난 주소 채널에는 같은 요청을 다시 보내지 않습니다.
    wire wd = lite && write && !sent_w;                // 주소 승인을 기다리지 않고 W를 제시합니다.
    wire ar = lite && !write && !sent_ar;             // 읽기 주소도 한 번만 수락됩니다.
    wire l_done = lite && (write ? b_ok : r_ok);      // AW나 W 수락은 쓰기 완료가 아닙니다.
    wire l_bad = write ? b_code[1] : r_code[1];       // 지금 처리한 방향의 상태만 고릅니다.
    always_ff @(posedge clk or negedge rst_n) begin     // 동시에 하나의 버스 거래만 열립니다.
        if (!rst_n) begin                              // 리셋으로 이전 은행의 승인 기록도 비웁니다.
            sent_aw <= 0; sent_w <= 0; sent_ar <= 0;   // 첫 요청은 모든 채널이 미발행 상태입니다.
        end else if (l_done) begin                     // 응답까지 돌아왔으므로 다음 주소를 받을 수 있습니다.
            sent_aw <= 0; sent_w <= 0; sent_ar <= 0;   // 연속된 유효 주기 사이에 별도 빈 주기를 강제하지 않습니다.
        end else begin
            if (aw && aw_ok) sent_aw <= 1;            // 주소를 받은 경우에만 주소 VALID를 거둡니다.
            if (wd && w_ok) sent_w <= 1;              // 데이터 버스만 먼저 승인되는 경우를 보존합니다.
            if (ar && ar_ok) sent_ar <= 1;            // 아직 읽기 응답이 없어도 주소 중복을 막습니다.
        end
    end
    axi_lite_regs bank_l (                             // AXI4-Lite 종단은 기존 레지스터 IP를 재사용합니다.
        .aclk(clk), .aresetn(rst_n),                  // 브리지와 은행이 같은 리셋 경계를 공유합니다.
        .awaddr(offset), .awprot(3'b000),             // 주소 보호 속성을 검사하지 않는 이 종단에 고정값을 줍니다.
        .awvalid(aw), .awready(aw_ok),                // 주소 수락을 다른 채널과 분리합니다.
        .wdata(wdata), .wstrb(4'hf),                  // CPU의 SW만 지원하므로 모든 바이트를 씁니다.
        .wvalid(wd), .wready(w_ok),                   // W 승인이 예상보다 늦어도 데이터는 유지됩니다.
        .bvalid(b_ok), .bready(lite && write), .bresp(b_code), // 원 요청이 살아 있는 동안 응답을 즉시 받습니다.
        .araddr(offset), .arprot(3'b000),             // 읽기와 쓰기에서 같은 로컬 주소를 사용합니다.
        .arvalid(ar), .arready(ar_ok),                // 주소 승인은 실제 데이터 반환과 분리됩니다.
        .rvalid(r_ok), .rready(lite && !write),       // 소비자는 여기서 추가 역압을 넣을 수 없습니다.
        .rdata(l_rd), .rresp(r_code)                  // 읽기 데이터와 오류를 같은 에지에 해석합니다.
    );

    logic read_pending;                                // 동기식 RAM은 읽기 주소를 먼저 받아야 합니다.
    wire [31:0] m_rd;                                   // RAM 출력은 요청 에지 이후에 갱신됩니다.
    wire m_done = mem && (write || read_pending);       // 쓰기는 즉시, 읽기는 한 주기 뒤에 완료합니다.
    always_ff @(posedge clk or negedge rst_n) begin     // RAM 데이터 자체의 초기화를 가정하지 않습니다.
        if (!rst_n) read_pending <= 0;                 // 이전 읽기의 응답을 새 요청에 전달하지 않습니다.
        else read_pending <= mem && !write && !read_pending; // 같은 위치를 두 번 읽지 않습니다.
    end
    ram scratch (                                       // 전원 직후에는 반드시 쓴 위치만 읽어야 합니다.
        .clk(clk), .en(mem && !read_pending),          // 응답 주기에는 새로운 메모리 동작을 차단합니다.
        .addr(addr[5:2]), .be(write ? 4'hf : 4'h0),    // 워드 인덱스와 전폭 쓰기 마스크를 만듭니다.
        .din(wdata), .dout(m_rd)                        // 쓰기 때 나타나는 이전 데이터는 상위에서 버립니다.
    );
    wire d_done, d_bad;                                 // 직렬 장치는 여러 주기 동안 응답을 늦출 수 있습니다.
    wire [31:0] d_rd;                                   // 후단에서 이미 필요한 폭으로 확장한 값입니다.
    io_devices devices (                                // 주변장치의 부수 효과는 해당 창이 선택됐을 때만 허용합니다.
        .clk(clk), .rst_n(rst_n), .sel(dev), .write(write), // 다른 주소 접근이 장치 상태를 건드리지 않습니다.
        .off(addr[7:0]), .wdata(wdata),                 // 바이트 오프셋을 보존해 미정의 위치를 거부합니다.
        .done(d_done), .bad(d_bad), .rd(d_rd),         // 대기와 오류를 독립적으로 전송합니다.
        .uart_tx_o(uart_tx_o), .uart_rx_i(uart_rx_i),   // 송수신선은 테스트벤치 밖에서도 연결 가능합니다.
        .spi_cs_n(spi_cs_n), .spi_clk(spi_clk),        // 칩 선택과 시리얼 클록을 묶습니다.
        .spi_mosi(spi_mosi), .spi_miso(spi_miso),      // 반대 방향 데이터 핀을 구분합니다.
        .pwm_o(pwm_o), .tick_o(tick_o)                  // 핀 상태는 레지스터 읽기와 무관합니다.
    );
    assign ready = miss || (apb && p_done) || l_done || m_done || d_done; // 성공과 실패를 모두 한 번에 완료합니다.
    assign error = miss || (apb && p_done && p_bad) || (l_done && l_bad) || (d_done && d_bad); // 미선택 응답은 가립니다.
    assign rdata = (!ready || write || error) ? 0 :    // 대기 중의 낡은 RAM 출력과 오류 데이터를 차단합니다.
                   apb ? p_rd : lite ? l_rd : mem ? m_rd : d_rd; // 같은 주소 디코드를 응답 선택에도 사용합니다.
endmodule
`default_nettype wire  // 주변 코드에 nettype 설정이 새지 않게 복원합니다.
