`timescale 1ns/1ps
`default_nettype none
// 제어와 결과 레지스터는 상시 전원에 둡니다. 전원 차단의 대상은 전달 경로뿐입니다.
module dma_unit #(parameter integer FLIP=0,INJECT_RESP=0) (
    input wire clk,out_clk,rst_n,             // 관리 클록과 소비 클록은 비율이 달라도 됩니다.
    input wire valid,write, input wire [31:0] addr,wdata,
    output wire ready,error, output logic [31:0] rdata,
    output logic [31:0] dma_sum, output logic [15:0] dma_count,
    output wire irq, output wire [1:0] power_fault
);
    logic sleep_req,busy,done,failed;          // AON 상태는 절전 후에도 읽을 수 있습니다.
    wire running,sleeping,stop_req,isolate,domain_rst_n,clock_en,switch_en;
    wire [3:0] power_state;                    // 파형에서 정지한 전이의 원인을 찾습니다.
    logic power_good,clock_ok,init_ok,iso_ack,drained;
    always_ff @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin power_good<=0;clock_ok<=0;init_ok<=0;iso_ack<=1;drained<=0;end
        else begin
            power_good<=switch_en;             // 실제 전압 모델 대신 한 주기 뒤 상태를 응답합니다.
            clock_ok<=clock_en && power_good;  // 전원 안정 전에는 클록 허가가 성립하지 않습니다.
            init_ok<=domain_rst_n && clock_ok; // 로컬 리셋 해제를 확인합니다.
            iso_ack<=isolate;                  // 격리 요청과 적용 확인을 분리합니다.
            drained<=stop_req && init_ok && !busy; // 마지막 결과를 AON이 받기 전에는 격리를 금지합니다.
        end
    end
    power_ctrl #(.LIMIT(4096)) pm(.state(power_state),.fault(power_fault),.*);         // 느린 소비기 512회 인수에도 충분한 수치인지 측정합니다.
    wire local_n=rst_n && domain_rst_n;        // 스위치 영역의 공통 리셋입니다. 클록 자체는 자르지 않습니다.
    wire path_ready,rejected,protocol_fault;
    wire can_start=running && !stop_req && !busy && !sleep_req && !isolate && path_ready;
    wire start_addr=addr==32'h3000;            // 비트 일부만 해독하면 떨어진 주소도 실행될 수 있습니다.
    wire sleep_addr=addr==32'h3010;
    wire legal_read=addr==32'h3004 || addr==32'h3008 || addr==32'h300c ||
                    sleep_addr || addr==32'h3014;
    wire legal_write=(start_addr && wdata==1 && can_start) || (sleep_addr && wdata<=1);
    assign ready=valid && rst_n;               // 지원하지 않는 명령도 응답하여 버스를 해제합니다.
    assign error=ready && !(write ? legal_write : legal_read);
    wire start=ready && !error && write && start_addr; // 시작과 경로의 요청 승인이 같은 에지입니다.
    assign irq=done;                           // 다음 시작 또는 시스템 리셋까지 완료를 기억합니다.
    always_comb begin
        case(addr)
            32'h3004: rdata={29'b0,failed,done,busy}; // 오류면 done과 failed가 함께 남습니다.
            32'h3008: rdata=dma_sum;
            32'h300c: rdata={16'b0,dma_count};
            32'h3010: rdata={31'b0,sleep_req};
            32'h3014: rdata={28'b0,power_fault,sleeping,running};
            default: rdata=0;                  // 불법 읽기에는 결정적인 값을 냅니다.
        endcase
    end

    wire arvalid,arready,rvalid,rready,rlast,out_valid,out_ready,out_last,out_err;
    wire [31:0] araddr;
    wire [7:0] arlen;
    wire [2:0] arsize;
    wire [1:0] arid,rid,rresp,arburst;
    wire [127:0] rdata_bus,out_data;
    read_path #(.DEPTH(8)) path(
        .arst_n(local_n),.req_valid(start),.req_ready(path_ready),
        .req_addr(32'h0000_0ff0),.req_beats(16'd32), // 4 KiB 경계부터 1, 16, 15회로 분할합니다.
        .rdata(rdata_bus),.*);                // MMIO 32비트와 AXI 128비트를 다른 신호로 묶습니다.
    pattern_rom #(.FLIP(FLIP),.INJECT_RESP(INJECT_RESP)) rom(
        .rst_n(local_n),.rdata(rdata_bus),.*); // 재시작 전에 메모리 쪽 슬롯도 함께 폐기합니다.
    wire [48:0] packet,returned;               // 오류·표본 수·누적값의 세 필드를 한 묶음으로 봅니다.
    wire packet_valid,packet_ready,have_result;
    filter_sink sink(.arst_n(local_n),.*);     // out_clk에서 필터의 마지막 결과까지 반영합니다.
    async_fifo #(.WIDTH(49),.DEPTH(4)) back(
        .wclk(out_clk),.rclk(clk),.arst_n(local_n),
        .s_data(packet),.s_valid(packet_valid),.s_ready(packet_ready),
        .m_data(returned),.m_valid(have_result),.m_ready(busy && !isolate));
    always_ff @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin
            sleep_req<=0;busy<=0;done<=0;failed<=0;dma_sum<=0;dma_count<=0;
        end else begin
            if(ready && !error && write && sleep_addr) sleep_req<=wdata[0];
            if(start) begin
                busy<=1;done<=0;failed<=0;dma_sum<=0;dma_count<=0; // 과거 성공과 현재 실행을 구분합니다.
            end else if(busy && (protocol_fault || rejected || (|power_fault))) begin
                failed<=1;                     // 치명적 오류는 배출 완료로 가장하지 않습니다. 시스템 리셋이 필요합니다.
            end else if(busy && !isolate && have_result) begin
                busy<=0;done<=1;              // 반환 FIFO의 실제 인수가 완료의 유일한 기준입니다.
                failed<=returned[48] || returned[47:32]!=512;
                dma_count<=returned[47:32];    // 오류 작업도 배출한 표본 수는 보존합니다.
                dma_sum<=returned[48] || returned[47:32]!=512 ? 0 : returned[31:0];
            end
        end
    end
endmodule
`default_nettype wire
