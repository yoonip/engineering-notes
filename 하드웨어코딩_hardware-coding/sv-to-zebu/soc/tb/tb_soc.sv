`timescale 1ns/1ps
`default_nettype none
// 호스트 경계와 달리 내부 수락 신호를 직접 관찰합니다. 합성 목록에는 포함하지 않습니다.
module tb_soc;
    logic clk=0,out_clk=0,arst_n=0,boot_en=1;
    integer period=5;
    always #2 clk=~clk;
    initial begin
        if(!$value$plusargs("PERIOD=%d",period)) period=5;
        if(period<3 || period>10) $fatal(1,"unsupported period");
        forever #(period*0.5) out_clk=~out_clk; // 0.5 ns 해상도의 정수 주기를 정확하게 사용합니다.
    end
    logic dbg_valid=0,dbg_write=0;
    logic [31:0] dbg_addr=0,dbg_wdata=0;
    wire dbg_ready,dbg_error,cpu_halted,cpu_trap,uart_tx_o;
    wire spi_cs_n,spi_clk,spi_mosi,pwm_o,tick_o,irq;
    wire [31:0] dbg_rdata,cpu_pc,dma_sum;
    wire [15:0] dma_count; wire [1:0] power_fault;
    study_soc dut(.uart_rx_i(uart_tx_o),.spi_miso(spi_mosi),.*); // 외부 루프백
    integer clocks=0,ar=0,r=0,switched=0,emitted=0,received=0,waiting=0;
    integer total=0,sleep_seen=0,contention=0;
    logic [1:0] prev_id; logic [64:0] prior;
    integer logfd;
    function automatic integer sample(input integer i);
        // ROM의 비트 선택을 복제하지 않고 바이트 주소와 레인 번호를 계산합니다.
        if(i<0) sample=0; else sample=((4080+16*(i/16))/16+i%16)%256;
    endfunction
    function automatic integer expected(input integer i);
        expected=(sample(i)+2*sample(i-1)+sample(i-2))/4;
    endfunction
    always @(posedge clk) if(arst_n) begin
        clocks=clocks+1;
        if(clocks>10000 || cpu_trap!==0 || power_fault!==0) $fatal(1,"timeout or trap PC=%h",cpu_pc);
        if(dut.rst_n) begin
            if(waiting && (dut.valid!==1 || {dut.write,dut.addr,dut.wdata}!==prior))
                $fatal(1,"shared request changed before completion");
            waiting=dut.valid && !dut.ready; prior={dut.write,dut.addr,dut.wdata};
            if(dut.cv && dbg_valid) contention=contention+1;
            if(dut.valid && dut.ready) begin
                if(dut.grant!==1 && dut.grant!==2) $fatal(1,"grant");
                if(dut.grant[0] && dut.error) $fatal(1,"CPU MMIO error");
                if(logfd) $fdisplay(logfd,"%0d,%08h,%0d,%0d,%08h,%08h,%0d",clocks,cpu_pc,
                    dut.grant[1],dut.write,dut.addr,dut.write ? dut.wdata : dut.rdata,dut.error);
            end
            if(dut.dma.isolate && dut.dma.busy) $fatal(1,"premature clamp");
            if(dut.dma.sleeping && irq) sleep_seen=1; // 첫 OFF 상태를 절전으로 잘못 세지 않습니다.
            if(dut.dma.start) begin ar=0;r=0;switched=0;end
            if(dut.dma.arvalid && dut.dma.arready) begin
                if(dut.dma.arsize!==4 || dut.dma.arburst!==1) $fatal(1,"burst type");
                case(ar)
                    0: if(dut.dma.araddr!==32'hff0 || dut.dma.arlen!==0) $fatal(1,"first");
                    1: if(dut.dma.araddr!==32'h1000 || dut.dma.arlen!==15) $fatal(1,"body");
                    2: if(dut.dma.araddr!==32'h1100 || dut.dma.arlen!==14) $fatal(1,"tail");
                    default:$fatal(1,"extra burst");
                endcase
                ar=ar+1;
            end
            if(dut.dma.rvalid && dut.dma.rready) begin
                if(r>0 && prev_id!=dut.dma.rid) switched=switched+1;
                prev_id=dut.dma.rid; r=r+1;    // ID 교차 여부를 최종 합계와 별도로 봅니다.
            end
        end
    end
    always @(posedge out_clk) begin
        if(!arst_n || !dut.dma.local_n) begin emitted=0;received=0;total=0;end
        else begin
            if(dut.dma.sink.sv && dut.dma.sink.sr) begin
                if(dut.dma.sink.x!==sample(received)) $fatal(1,"input sample %0d",received);
                received=received+1;
            end
            if(dut.dma.sink.mv && dut.dma.sink.mr) begin
                if(dut.dma.sink.y!==expected(emitted) || dut.dma.sink.ml!==(emitted==511))
                    $fatal(1,"filter output %0d",emitted);
                total=total+dut.dma.sink.y;
                emitted=emitted+1;
                if(emitted==512) begin
                    if(received!=512 || total!=11443) $fatal(1,"filter totals");
                    emitted=0;received=0;total=0; // 다음 작업의 왼쪽 문맥을 초기화합니다.
                end
            end
        end
    end
    task automatic bus(input bit wr,input [31:0] a,d,input bit err);
        @(negedge clk); dbg_addr=a;dbg_wdata=d;dbg_write=wr;dbg_valid=1;
        do @(posedge clk); while(dbg_ready!==1);
        if(dbg_error!==err || (!wr && !err && dbg_rdata!==d))
            $fatal(1,"dbg access %08h got=%h err=%b",a,dbg_rdata,dbg_error);
        @(negedge clk);dbg_valid=0;             // 완료를 본 뒤 별도 대기 에지에서 해제합니다.
    endtask
    initial begin
        logfd=0;
        if($test$plusargs("TRACE")) begin
            logfd=$fopen("build/boot.csv","w");
            if(!logfd) $fatal(1,"log");
            $fdisplay(logfd,"cycle,pc,debug,write,address,data,error");
            $dumpfile("build/soc.vcd");$dumpvars(0,tb_soc);
        end
        repeat(8) @(negedge clk);arst_n=1;
        if($test$plusargs("CONTEND")) begin
            repeat(30) bus(0,32'h1008,32'h53495001,0); // CPU의 APB 쓰기와 무관한 읽기입니다.
            if(contention==0) $fatal(1,"contention missing");
        end
        wait(cpu_halted===1); @(negedge clk);
        if(cpu_pc!==32'h244 || cpu_trap!==0 || irq!==1 || dma_count!==512 ||
            dma_sum!==11443 || sleep_seen!=1 || !dut.dma.running || ar!=3 || r!=32 || switched<3)
            $fatal(1,"boot incomplete ar=%d r=%d changes=%d",ar,r,switched);
        $display("PASS BOOT period=%0d cycles=%0d ar=%0d r=%0d switches=%0d contention=%0d samples=%0d sum=%0d",
                  period,clocks,ar,r,switched,contention,dma_count,dma_sum);
        if(logfd) begin $fclose(logfd);logfd=0;end
        bus(0,32'h10001004,0,1);                // 상위 주소 비트를 버려 scratch에 별칭을 만들면 실패합니다.
        bus(0,32'h1004,32'h123,0);
        bus(0,32'h2000,32'h234,0);
        dut.ecc.bank.ram[0][5]=~dut.ecc.bank.ram[0][5]; // 검증기에서만 물리 오류를 주입합니다.
        bus(0,32'h2000,32'h234,0);              // 단일 오류 정정과 이어지는 스크럽 대기
        repeat(6) @(negedge clk);
        dut.ecc.bank.ram[0][8:7]=~dut.ecc.bank.ram[0][8:7];
        bus(0,32'h2000,0,1);                    // 정정 불가능한 단어를 정상값으로 보지 않습니다.
        bus(1,32'h2000,32'h567,0);bus(0,32'h2004,0,0); // 전체 교체 후 상위 절반이 0입니다.
        bus(1,32'h3000,1,0);
        bus(1,32'h3000,1,1);                    // 실행 중 두 번째 시작은 거절합니다.
        bus(1,32'h3010,1,0);                    // 전송이 끝나기 전에 절전을 요청합니다.
        wait(dut.dma.sleeping===1);
        bus(0,32'h3008,32'h2cb3,0);bus(1,32'h3000,1,1);
        bus(1,32'h3010,0,0);
        wait(dut.dma.running===1);
        bus(1,32'h3000,1,0);
        wait(r>=8);@(negedge clk);arst_n=0;boot_en=0;waiting=0;
        repeat(6) @(negedge clk);arst_n=1;       // 양끝을 함께 비운 후 CPU는 정지 상태로 둡니다.
        wait(dut.dma.running===1);
        bus(0,32'h3004,0,0);bus(0,32'h2000,0,1);
        bus(1,32'h3000,1,0);wait(irq===1);
        bus(0,32'h300c,512,0);bus(0,32'h3008,11443,0);
        $display("PASS RECOVERY alias ECC single+double sleep-during-busy reset-and-restart");
        $finish;
    end
endmodule
`default_nettype wire
