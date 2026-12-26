`timescale 1ns/1ps                              // 5 ns 주기의 반 주기 2.5 ns를 정확히 표현합니다.
`default_nettype none                          // 핀 이름 오타가 암묵적인 1비트 배선이 되는 것을 막습니다.

interface soc_port(input wire clk, arst_n);   // 클래스에는 실제 핀을 가리키는 가상 인터페이스를 넘깁니다.
    logic valid=0, wr=0;                      // 리셋 중에는 디버그 요청이 없습니다.
    logic [31:0] addr=0, wd=0;                // 첫 요청 전의 미정 주소가 파형 해석을 방해하지 않게 합니다.
    wire ready, err, halted, trap, irq;       // 응답과 CPU·DMA 상태는 DUT만 구동합니다.
    wire [31:0] rd, pc, sum;                  // 버스 응답과 독립 관측 포트를 구별합니다.
    wire [15:0] count;                        // 512바이트를 낮은 8비트로 잘라 비교하지 않습니다.
    wire [1:0] fault;                         // 절전 전환에 실패했는지 별도로 봅니다.
endinterface

package soc_dv_pkg;                           // 기존 예제와 클래스 이름이 충돌하지 않도록 묶습니다.
    import uvm_pkg::*;                        // 표준 컴포넌트와 시퀀스 기반 클래스를 가져옵니다.
    `include "uvm_macros.svh"                 // 팩토리 등록과 오류 보고 매크로를 사용합니다.

    function automatic int unsigned reference_sum(); // RTL의 128비트 조립과 분리한 바이트 모델입니다.
        int unsigned x, recent, older, total;  // 덧셈 도중 8비트로 잘리지 않게 합니다.
        recent=0; older=0; total=0;            // 한 패킷의 경계에서만 이전 값을 0으로 만듭니다.
        for (int unsigned i=0;i<512;i++) begin // 버스트 수와 독립적으로 모든 바이트를 열거합니다.
            x=(255+i/16+i%16)%256;            // 주소의 전송 번호와 레인으로 메모리 값을 만듭니다.
            total+=(x+2*recent+older)/4;      // 각 표본을 먼저 버림 처리한 후에 누적합니다.
            older=recent; recent=x;           // 오래된 값부터 옮겨 직전 표본이 사라지지 않게 합니다.
        end
        return total;                         // 버스트 끝에서 이력을 지우는 구현을 구별합니다.
    endfunction

    class soc_item extends uvm_sequence_item; // 한 요청의 의도 또는 한 번 완료한 관측을 나타냅니다.
        `uvm_object_utils(soc_item)            // 수동으로 필드를 채우므로 자동 복사 매크로가 필요 없습니다.
        logic wr, err;                        // 오류 핀의 X가 0으로 변하지 않게 4상태로 유지합니다.
        logic [31:0] addr, data;              // 쓰기에는 입력값, 읽기에는 응답값을 담습니다.
        int unsigned stalls;                  // 요청이 대기한 상승 에지 수를 보존합니다.
        function new(string name="soc_item"); super.new(name); endfunction // 팩토리가 이름만으로 생성합니다.
    endclass

    class soc_driver extends uvm_driver #(soc_item); // 시퀀서가 승인한 요청만 구동합니다.
        `uvm_component_utils(soc_driver)       // 테스트에서 실제 드라이버를 생성합니다.
        virtual soc_port vif;                 // 객체 안에 정적 하드웨어를 복제하지 않습니다.
        function new(string name,uvm_component parent); super.new(name,parent); endfunction // 계층 이름을 보존합니다.
        task run_phase(uvm_phase phase);      // 점유한 항목은 응답을 받은 뒤 반환합니다.
            soc_item x;                       // 시퀀서에서 받은 요청의 핸들입니다.
            forever begin
                seq_item_port.get_next_item(x); // 새 항목 없이는 버스에 접근하지 않습니다.
                @(negedge vif.clk);           // 상승 에지의 RTL 읽기와 구동 경합을 피합니다.
                vif.addr=x.addr; vif.wr=x.wr; // 주소와 방향은 완료 전까지 바꾸지 않습니다.
                vif.wd=x.wr ? x.data : 0;     // 읽기 기댓값이 DUT 입력으로 새지 않도록 합니다.
                vif.valid=1;                  // READY를 먼저 기다리면 생길 수 있는 교착을 피합니다.
                do @(posedge vif.clk); while (vif.ready!==1'b1); // 실제 완료 에지를 포함해 기다립니다.
                @(negedge vif.clk);           // 모니터가 상승 에지의 요청을 먼저 관측하게 합니다.
                vif.valid=0;                  // 완료된 요청을 다시 제출하지 않습니다.
                seq_item_port.item_done();    // 다음 기대 항목으로 넘어가기 전에 핀 전송을 끝냅니다.
            end
        endtask
    endclass

    class soc_monitor extends uvm_monitor;    // 시퀀서의 예측 대신 외부 핀에서 실제 사건을 복원합니다.
        `uvm_component_utils(soc_monitor)
        virtual soc_port vif;                 // 드라이버와 같은 물리 인터페이스를 읽습니다.
        uvm_analysis_port #(soc_item) observed; // write 호출로 완료 사건을 즉시 전달합니다.
        function new(string name,uvm_component parent);
            super.new(name,parent);           // 상위 테스트 아래에 배치합니다.
            observed=new("observed",this);    // 수신자는 연결 단계에서 정합니다.
        endfunction
        task run_phase(uvm_phase phase);
            bit held;                          // 직전 에지에서 한 요청이 대기했는지를 기억합니다.
            logic [64:0] previous;             // 방향 1, 주소 32, 쓰기 데이터 32를 한 묶음으로 비교합니다.
            int unsigned delay_count;          // 응답마다 초기화하는 대기 횟수입니다.
            soc_item a;                        // 완료할 때마다 별도 객체를 할당합니다.
            forever begin
                @(posedge vif.clk);            // RTL이 요청을 인수하는 바로 그 에지입니다.
                if (vif.arst_n!==1'b1) begin   // 부팅 중에는 이전 이력을 적용하지 않습니다.
                    held=0; delay_count=0;     // 첫 유효 표본을 비교할 이전 요청이 없습니다.
                end else begin
                    if (vif.trap!==0 || vif.fault!==0) // 디버그 포트가 조용해도 CPU·전력 오류를 잡습니다.
                        `uvm_fatal("SOC_FAULT",$sformatf("pc=%08h power=%b",vif.pc,vif.fault))
                    if (held && (vif.valid!==1 || {vif.wr,vif.addr,vif.wd}!==previous))
                        `uvm_fatal("HOLD","request changed during stall")
                    if ($isunknown(vif.valid)) `uvm_fatal("X_VALID","unknown request")
                    if (vif.valid) begin       // 유효하지 않은 주소·데이터에는 의미를 부여하지 않습니다.
                        if ($isunknown({vif.ready,vif.wr,vif.addr,vif.wd}))
                            `uvm_fatal("X_REQUEST","unknown request or ready")
                        previous={vif.wr,vif.addr,vif.wd}; // 다음 에지의 정지 검사를 준비합니다.
                        held=!vif.ready;       // 이번에 완료하면 다음 요청의 변경을 허용합니다.
                        if (held) delay_count++; // 대기 중에는 분석 포트에 아직 쓰지 않습니다.
                        else begin
                            a=new("observed"); // 뒤 전송이 앞 전송의 핸들을 덮어쓰지 않습니다.
                            a.wr=vif.wr; a.addr=vif.addr; a.err=vif.err; // 응답 오류도 관측값입니다.
                            a.data=vif.wr ? vif.wd : vif.rd; // 실제 방향에 맞는 핀을 선택합니다.
                            a.stalls=delay_count; delay_count=0; // 이 요청의 지연만 남깁니다.
                            if ($test$plusargs("MUTATE_DATA") && a.addr=='h1008 && !a.wr)
                                a.data[0]=~a.data[0]; // ID의 하위 비트 반전을 검사기가 잡아야 합니다.
                            if ($test$plusargs("MUTATE_ERROR") && a.addr=='h4000)
                                a.err=0;        // 주소 해석 오류가 사라졌을 때의 검출력을 점검합니다.
                            if (!($test$plusargs("MUTATE_DROP") && a.addr=='h1204 && !a.wr))
                                observed.write(a); // 마지막 읽기만 누락시켜 종료 검사를 시험합니다.
                        end
                    end
                end
            end
        endtask
    endclass

    class soc_score extends uvm_scoreboard;    // 의도와 완료의 일대일 대응을 판정합니다.
        `uvm_component_utils(soc_score)
        uvm_analysis_imp #(soc_item,soc_score) sink; // observed.write가 아래 write로 이어집니다.
        soc_item pending[$];                   // 완료되지 않은 기대 항목만 보존합니다.
        int unsigned sent, checked, rejected, waited; // 단순 종료와 검증 통과를 구분할 근거입니다.
        bit [7:0] hit;                         // 여덟 관심 조건을 실제 완료 사건에서만 표시합니다.
        function new(string name,uvm_component parent);
            super.new(name,parent);            // 팩토리 계층의 부모를 지정합니다.
            sink=new("sink",this);             // this의 write 메서드에 수신을 위임합니다.
        endfunction
        function void predict(soc_item req);  // 버스에 내보내기 전에 요청 내용을 동결합니다.
            soc_item p; p=new("intent");       // 원본 핸들을 그대로 보관하면 변경을 놓칠 수 있습니다.
            p.wr=req.wr; p.addr=req.addr; p.data=req.data; p.err=req.err; // 비교하는 필드만 복사합니다.
            pending.push_back(p); sent++;      // 보낸 순서와 예정된 완료 수를 기록합니다.
        endfunction
        function void write(soc_item a);      // 제로 시간 함수이므로 관측으로 DUT를 멈추지 않습니다.
            soc_item p;                        // 단일 미결 포트이므로 선두 항목과 대조합니다.
            if (pending.size()==0) `uvm_fatal("EXTRA","completion without intent")
            p=pending.pop_front();             // 한 완료가 두 항목을 소비할 수 없습니다.
            if ({a.wr,a.addr}!=={p.wr,p.addr}) `uvm_fatal("INTENT","direction/address mismatch")
            if (a.err!==p.err) `uvm_fatal("ERR_FLAG",$sformatf("addr=%08h",a.addr))
            if (a.wr && a.data!==p.data) `uvm_fatal("WR_DATA","wrong write payload")
            if (!a.wr && !p.err && a.data!==p.data) // 거부된 읽기 데이터에는 값 계약이 없습니다.
                `uvm_fatal("RD_DATA",$sformatf("addr=%08h expected=%08h actual=%08h",a.addr,p.data,a.data))
            checked++;                         // 모든 비교가 끝난 사건만 집계합니다.
            if (a.err) rejected++;             // 정상적으로 거절한 요청을 별도로 셉니다.
            if (a.stalls!=0) waited++;         // 총 대기 주기가 아니라 대기를 겪은 요청 수입니다.
            if (!a.wr && a.addr=='h1008 && !a.err) hit[0]=1; // APB 식별자 확인
            if (!a.wr && a.addr=='h1108 && !a.err) hit[1]=1; // AXI-Lite 식별자 확인
            if (a.wr && a.addr=='h1108 && a.err) hit[2]=1;   // 읽기 전용 쓰기 거절
            if (a.addr=='h2018 && a.err) hit[3]=1;           // 초기화 전 ECC 읽기 거절
            if (a.addr=='h1202 && a.err) hit[4]=1;           // 비정렬 주소 거절
            if (a.addr=='h3000 && a.err) hit[5]=1;           // 진행 중 재시작 거절
            if (a.addr=='h3004 && a.data==1) hit[6]=1;       // DMA 진행 상태 관측
            if (a.addr=='h3008 && a.data==reference_sum()) hit[7]=1; // 필터 결과 확인
        endfunction
        function void audit();                 // 마지막 요청을 누락해도 조용히 통과하지 않게 합니다.
            if (pending.size()!=0 || sent!=checked) `uvm_fatal("PENDING","unmatched request")
            else if (checked!=39 || hit!==8'hff || rejected!=6 || waited==0) `uvm_fatal("MISSING","mandatory events absent")
            else $display("SOC_UVM_PASS checked=%0d rejected=%0d waited=%0d goals=%02h",checked,rejected,waited,hit);
        endfunction
    endclass

    class soc_sequence extends uvm_sequence #(soc_item); // CPU와 디버그 접근의 순서를 정합니다.
        `uvm_object_utils(soc_sequence)
        soc_score board;                     // 검사용 의도를 실제 구동보다 먼저 등록합니다.
        virtual soc_port vif;                // 버스를 우회하지 않고 상태 핀으로 완료를 기다립니다.
        function new(string name="soc_sequence"); super.new(name); endfunction
        task access_bus(bit wr,bit [31:0] addr,bit [31:0] data,bit err=0);
            soc_item x; x=new("request");     // 재사용에 따른 필드 누락을 방지합니다.
            start_item(x);                    // 시퀀서가 실행 권한을 부여할 때까지 기다립니다.
            x.wr=wr; x.addr=addr; x.data=data; x.err=err; // 기댓값과 요청을 구분해 기록합니다.
            board.predict(x);                 // 같은 에지에 완료하는 주변장치도 대조할 수 있습니다.
            finish_item(x);                   // 드라이버가 마지막 에지를 처리한 뒤 복귀합니다.
        endtask
        task body();
            int unsigned goal;                // 두 번의 DMA 실행에 동일한 명세를 적용합니다.
            goal=reference_sum();             // 하드웨어의 관측값으로 정답을 만들지 않습니다.
            if (goal!='h2cb3) `uvm_fatal("MODEL","unexpected reference sum")
            do @(posedge vif.clk); while (vif.arst_n!==1); // 초기 리셋이 끝나기 전에는 접근하지 않습니다.
            access_bus(0,'h1008,'h53495001);  // 부팅 중 읽기 전용 APB ID에 접근합니다.
            access_bus(0,'h1108,'h53495001);  // CPU의 설정값을 덮어쓰지 않고 다른 포트를 사용합니다.
            access_bus(0,'h1008,'h53495001);  // 전환 뒤에도 같은 장치가 선택되는지 봅니다.
            do @(negedge vif.clk); while (vif.halted!==1); // 이후 가변 레지스터의 소유권을 넘겨받습니다.
            if (vif.trap!==0 || vif.irq!==1 || vif.sum!==goal || vif.count!==512)
                `uvm_fatal("BOOT","first DMA result or CPU status incorrect")
            access_bus(0,'h1004,'h123);       // 펌웨어가 남긴 APB 쓰기 결과를 관측합니다.
            access_bus(0,'h1104,'h456);       // 주소 하위 비트가 같은 AXI 저장소를 구분합니다.
            access_bus(0,'h1200,'h67a);       // 펌웨어가 쓴 단일 포트 메모리를 읽습니다.
            access_bus(0,'h2000,'h234);       // ECC의 하위 32비트 보존을 확인합니다.
            access_bus(0,'h2004,'h345);       // 상위 절반의 부분 쓰기가 적용되었는지 봅니다.
            access_bus(0,'h3004,2);           // 절전 복귀 후 첫 DMA의 완료 상태를 읽습니다.
            access_bus(0,'h3008,goal);        // 핀과 소프트웨어 관측값을 같은 명세로 대조합니다.
            access_bus(0,'h300c,512);         // 누적합만으로는 드러나지 않는 누락도 봅니다.
            access_bus(0,'h3014,1);           // 꺼졌던 도메인이 다시 실행 상태여야 합니다.
            access_bus(1,'h1004,'ha55a00ff);  // 32비트 모든 바이트가 같은 값인 패턴을 피합니다.
            access_bus(0,'h1004,'ha55a00ff);  // 새 디버그 쓰기가 반영되어야 합니다.
            access_bus(0,'h1104,'h456);       // 같은 오프셋의 다른 장치는 바뀌면 안 됩니다.
            access_bus(1,'h1104,'hff003366);  // AXI 주소와 데이터 채널의 결합을 확인합니다.
            access_bus(0,'h1104,'hff003366);  // 읽기 채널에서 최신 커밋을 확인합니다.
            access_bus(1,'h123c,'h89abcdef);  // 마지막 RAM 워드의 주소 절단 오류를 노립니다.
            access_bus(0,'h123c,'h89abcdef);  // 동기 읽기 지연 후 실제 값을 확인합니다.
            access_bus(1,'h2008,'haabbccdd);  // 사용하지 않은 두 번째 ECC 워드를 초기화합니다.
            access_bus(0,'h200c,0);           // 전체 쓰기로 정의한 상위 0을 확인합니다.
            access_bus(1,'h200c,'h11223344);  // 상위 절반만 바꿉니다.
            access_bus(0,'h2008,'haabbccdd);  // 기존 하위 절반까지 바뀌면 실패합니다.
            access_bus(0,'h200c,'h11223344);  // 선택한 상위 절반의 갱신도 확인합니다.
            access_bus(1,'h1008,0,1);         // 읽기 전용 APB 레지스터에 대한 거부입니다.
            access_bus(0,'h1008,'h53495001);  // 오류 반환 뒤 상태가 유지되어야 합니다.
            access_bus(1,'h1108,0,1);         // AXI-Lite에서도 금지 쓰기 오류가 전파되어야 합니다.
            access_bus(0,'h1108,'h53495001);  // 거부된 쓰기로 식별자가 깨지지 않아야 합니다.
            access_bus(0,'h2018,0,1);         // 미초기화 ECC 코드를 정상 데이터로 읽지 않습니다.
            access_bus(0,'h4000,0,1);         // 유효 범위 밖의 주소를 다른 장치로 접지 않습니다.
            access_bus(0,'h1202,0,1);         // 비정렬 접근에 대한 정책을 검사합니다.
            access_bus(1,'h3000,1);           // CPU가 절전 복귀시킨 DMA를 다시 시작합니다.
            access_bus(0,'h3004,1);           // 이전 완료 표시가 지워지고 busy만 남아야 합니다.
            access_bus(1,'h3000,1,1);         // 진행 중 중복 명령을 거절해야 합니다.
            do @(negedge vif.clk); while (vif.irq!==1); // 재실행 완료의 래치된 신호를 기다립니다.
            if (vif.sum!==goal || vif.count!==512) `uvm_fatal("RESTART","second DMA result incorrect")
            access_bus(0,'h3004,2);           // 합격 조건에 busy 해제와 fault 부재까지 포함합니다.
            access_bus(0,'h3008,goal);        // 이전 누적합을 이어서 쓰지 않았는지 봅니다.
            access_bus(0,'h300c,512);         // 바이트 카운터도 다시 시작해야 합니다.
            access_bus(1,'h1204,'h55aa6699);  // 마지막 누락 검사를 위한 독립 주소입니다.
            access_bus(0,'h1204,'h55aa6699);  // 이 관측을 제거하면 pending이 하나 남습니다.
        endtask
    endclass

    class soc_test extends uvm_test;           // 단일 활성 포트라 테스트에서 계층을 직접 조립합니다.
        `uvm_component_utils(soc_test)
        virtual soc_port vif;                  // 테스트벤치 최상위에서 등록한 인터페이스입니다.
        uvm_sequencer #(soc_item) sequencer;   // 구동 요청을 한 번에 하나씩 전달합니다.
        soc_driver driver;                     // 버스 입력을 전담합니다.
        soc_monitor mon;                        // 독립적으로 완료를 관측합니다.
        soc_score board;                        // 요청과 완료의 일치 여부를 판정합니다.
        function new(string name,uvm_component parent); super.new(name,parent); endfunction
        function void build_phase(uvm_phase phase);
            super.build_phase(phase);           // 표준 구성 절차를 보존합니다.
            if (!uvm_config_db#(virtual soc_port)::get(this,"","vif",vif))
                `uvm_fatal("NO_VIF","missing soc_port")
            sequencer=new("sequencer",this);    // 제어 포트가 하나라 중재기 하나면 충분합니다.
            driver=soc_driver::type_id::create("driver",this); // 다른 구동기로 교체할 수 있게 생성합니다.
            mon=soc_monitor::type_id::create("monitor",this); // 관측 계층을 별도로 둡니다.
            board=soc_score::type_id::create("board",this); // 비교기는 실제 버스를 구동하지 않습니다.
            driver.vif=vif; mon.vif=vif;        // 두 객체가 같은 핀에서 동작해야 합니다.
        endfunction
        function void connect_phase(uvm_phase phase);
            driver.seq_item_port.connect(sequencer.seq_item_export); // 요청과 item_done 경로입니다.
            mon.observed.connect(board.sink);   // 시퀀서와 다른 핀 관측 경로입니다.
        endfunction
        task run_phase(uvm_phase phase);
            soc_sequence seq;                   // 전체 시나리오를 하나의 시퀀스로 실행합니다.
            phase.raise_objection(this);        // run_phase가 즉시 끝나지 않게 합니다.
            seq=soc_sequence::type_id::create("scenario"); // 다른 시나리오로 교체할 수 있습니다.
            seq.board=board; seq.vif=vif;       // 기대열과 외부 상태를 전달합니다.
            seq.start(sequencer);               // 마지막 항목의 인수까지 기다립니다.
            repeat (3) @(negedge vif.clk);      // 마지막 완료가 중복되는지도 관찰합니다.
            board.audit();                      // 필수 조건과 잔여 기대열을 종료 전에 검사합니다.
            phase.drop_objection(this);         // 이제 UVM의 후속 단계를 허용합니다.
        endtask
    endclass
endpackage

module soc_uvm_top;                             // 클록과 핀 연결만 정적 계층에서 담당합니다.
    import uvm_pkg::*;                          // 설정 DB와 run_test에 접근합니다.
    import soc_dv_pkg::*;                       // 팩토리에 등록할 테스트 정의를 포함합니다.
    bit clk=0, out_clk=0, arst_n=0;             // 첫 에지 전에 리셋 조건을 확정합니다.
    always #2 clk=~clk;                         // 250 MHz 제어 및 읽기 도메인입니다.
    always #2.5 out_clk=~out_clk;               // 200 MHz 소비 도메인입니다.
    soc_port pins(clk,arst_n);                   // 실제 배선과 동적 객체를 잇습니다.
    wire serial, mosi, cs_n, sclk, pwm, tick;   // 보드 대신 송수신 핀을 직접 연결합니다.
    study_soc dut(
        .clk(clk),.out_clk(out_clk),.arst_n(arst_n),.boot_en(1'b1), // CPU를 실제 ROM에서 부팅합니다.
        .dbg_valid(pins.valid),.dbg_write(pins.wr),.dbg_addr(pins.addr),.dbg_wdata(pins.wd), // 디버그 요청
        .dbg_ready(pins.ready),.dbg_error(pins.err),.dbg_rdata(pins.rd), // 완료와 오류 응답
        .cpu_halted(pins.halted),.cpu_trap(pins.trap),.cpu_pc(pins.pc), // 부팅 종료와 실패 위치
        .uart_tx_o(serial),.uart_rx_i(serial), // 8N1 송신 비트를 수신기에 되돌립니다.
        .spi_cs_n(cs_n),.spi_clk(sclk),.spi_mosi(mosi),.spi_miso(mosi), // 모드 0 루프백
        .pwm_o(pwm),.tick_o(tick),.irq(pins.irq), // DMA 완료는 인터럽트로도 확인합니다.
        .dma_sum(pins.sum),.dma_count(pins.count),.power_fault(pins.fault) // 버스 외부 관측점입니다.
    );
    initial begin
        repeat (8) @(negedge clk); arst_n=1;    // 상승 에지와 겹치지 않게 해제합니다.
        repeat (100000) @(posedge clk);         // 무응답 디버그 포트와 멈춘 CPU를 함께 한정합니다.
        $fatal(1,"SOC_UVM_TIMEOUT pc=%08h",pins.pc); // 잘못된 정상 종료를 차단합니다.
    end
    initial begin
        uvm_config_db#(virtual soc_port)::set(null,"uvm_test_top","vif",pins); // 정확한 계층으로만 전달합니다.
        run_test("soc_test");                   // UVM이 테스트 생성과 단계 실행을 맡습니다.
    end
endmodule
`default_nettype wire                           // 다른 컴파일 단위의 기본값을 복구합니다.
