`timescale 1ns/1ps
`default_nettype none
module tb_axi_engine;
    logic clk=0, rst_n=0;
    logic cmd_valid=0, arready=0, rvalid=0, rlast=0, m_ready=0;
    wire cmd_ready, arvalid, rready, m_valid, m_last, m_err, protocol_fault;
    logic [31:0] cmd_addr=0;
    logic [7:0] cmd_len=0;
    wire [31:0] araddr;
    wire [1:0] arid, arburst;
    wire [7:0] arlen;
    wire [2:0] arsize;
    logic [1:0] rid=0, rresp=0;
    logic [127:0] rdata=0;
    wire [127:0] m_data;
    axi_read_engine dut(.*);
    always #2 clk=~clk;

    localparam N=80;
    integer seed=17, cycle=0, req=0, sent=0, done=0, outbeat=0;
    integer nr=0, nm=0, errors=0, expected_errors=0, expected_beats=0;
    integer id_cmd[0:3], next_in[0:3], arrived[0:N-1];
    integer i,k,slot,pick,idx,b,peak=0,ar_wait=0,m_wait=0,dual=0;
    integer ahead=0, interleave=0, last_pick=-1;
    bit prev_last=0, a_stall=0, m_stall=0, corrupt;
    logic [41:0] saved_ar;
    logic [129:0] saved_m;
    logic [31:0] state;
    logic [127:0] expected_data;
    // Requests 0..3 reserve the maximum capacity. Each remaining run
    // includes lengths 1..16 and bursts ending just below a page boundary.
    function automatic integer beats(input integer n);
        beats=(n<4)?16:1+((n*7+3)%16);
    endfunction
    function automatic logic [31:0] address(input integer n);
        address=32'h10000000+($unsigned(n)<<12)+$unsigned((n%3==0)?4096-16*beats(n):32);
    endfunction
    function automatic logic [127:0] payload(input integer n,input integer j);
        logic [31:0] a;
        begin
            a=address(n)+$unsigned(16*j);
            payload={a,~a,n[31:0],j[31:0]};
        end
    endfunction
    function automatic logic [1:0] response(input integer n,input integer j);
        response=((n%7==1)&&(j==beats(n)/2))?2'b10:
                 ((n%7==2)&&(j==beats(n)-1))?2'b11:2'b00;
    endfunction

    initial begin
        if (!$value$plusargs("SEED=%d",seed)) seed=17;
        if (seed==0) $fatal(1,"use nonzero seed");
        state=$unsigned(seed);
        corrupt=$test$plusargs("CORRUPT");
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/axi_engine.vcd"); $dumpvars(0,tb_axi_engine);
        end
        for(i=0;i<4;i=i+1) id_cmd[i]=-1;
        for(i=0;i<N;i=i+1) begin
            arrived[i]=0;
            expected_beats=expected_beats+beats(i);
            if (i%7==1 || i%7==2) expected_errors=expected_errors+1;
        end
        repeat(4) @(posedge clk);
        @(negedge clk); rst_n=1;
        while(done<N) begin
            state=state^(state<<13);
            state=state^(state>>17);
            state=state^(state<<5);
            cmd_valid=req<N;
            cmd_addr=address(req); cmd_len=$unsigned(8'(beats(req)-1));
            arready=(cycle>=4) && (state[2:0]!=0);
            m_ready=(nr>=64) && (state[5:3]>=3);
            // ID 3 completes before 0. IDs 2 and 1 alternate, then ID 0.
            pick=-1;
            if(sent>=4) begin
                if(nr<16) pick=3;
                else if(nr<48) pick=(nr%2==0)?2:1;
                else if(nr<64) pick=0;
                else if(state[9:8]!=0) begin
                    for(k=0;k<4;k=k+1) begin
                        slot=(int'(state[7:6])+k)%4;
                        if(pick<0 && id_cmd[slot]>=0) pick=slot;
                    end
                end
            end
            rvalid=pick>=0;
            if(rvalid) begin
                idx=id_cmd[pick]; b=next_in[pick];
                if(idx<0) $fatal(1,"invalid responder schedule");
                rid=pick[1:0]; rdata=payload(idx,b);
                rresp=response(idx,b);
                rlast=(b==beats(idx)-1);
            end
            @(posedge clk);
            cycle=cycle+1;
            if(cycle>20000 || protocol_fault!==0 || rready!==1)
                $fatal(1,"unexpected stop at cycle %0d",cycle);
            if ((^{cmd_ready,arvalid,m_valid})===1'bx) $fatal(1,"unknown control");
            if(a_stall && (!arvalid || {arid,araddr,arlen}!==saved_ar))
                $fatal(1,"AR changed while stalled");
            if(m_stall && (!m_valid || {m_last,m_err,m_data}!==saved_m))
                $fatal(1,"output changed while stalled");
            a_stall=arvalid && !arready;
            m_stall=m_valid && !m_ready;
            if(a_stall) begin ar_wait=ar_wait+1; saved_ar={arid,araddr,arlen}; end
            if(m_stall) begin m_wait=m_wait+1; saved_m={m_last,m_err,m_data}; end
            if(m_valid) begin
                if(outbeat>=arrived[done]) $fatal(1,"output offered before response");
                expected_data=payload(done,outbeat);
                if(corrupt && done==4 && outbeat==0) expected_data[0]=~expected_data[0];
                if(m_data!==expected_data || m_last!==(outbeat==beats(done)-1) ||
                   m_err!==(response(done,outbeat)!=0))
                    $fatal(1,"ORDER_MISMATCH cmd=%0d beat=%0d",done,outbeat);
            end
            if(arvalid) begin
                if(sent>=req || araddr!==address(sent) || arlen!==$unsigned(8'(beats(sent)-1)) ||
                   arid!==sent[1:0] || arsize!==4 || arburst!==1 || sent-done>=4)
                    $fatal(1,"AR contract fail cmd=%0d",sent);
            end
            if(cmd_valid && cmd_ready) begin
                if(req-done>=4) $fatal(1,"slot overwritten while full");
                req=req+1;
            end
            if(arvalid && arready) begin
                if(id_cmd[arid]!=-1) $fatal(1,"ID reuse before completion");
                id_cmd[arid]=sent; next_in[arid]=0; sent=sent+1;
            end
            if(rvalid && rready) begin
                if(idx>done) ahead=ahead+1;
                if(last_pick>=0 && !prev_last && pick!=last_pick) interleave=interleave+1;
                last_pick=pick; prev_last=rlast;
                arrived[idx]=arrived[idx]+1;
                next_in[pick]=next_in[pick]+1;
                nr=nr+1;
                if(rlast) id_cmd[pick]=-1;
            end
            if(m_valid && m_ready) begin
                if(rvalid) dual=dual+1;
                nm=nm+1;
                if(m_err) errors=errors+1;
                if(m_last) begin done=done+1; outbeat=0; end
                else outbeat=outbeat+1;
            end
            if(nr-nm>peak) peak=nr-nm;
            if(nr-nm>64 || nm>nr || done>sent || sent>req) $fatal(1,"ledger error");
            @(negedge clk);
        end
        cmd_valid=0; rvalid=0; m_ready=1; arready=1;
        repeat(4) begin
            @(posedge clk);
            if({m_valid,arvalid,protocol_fault,cmd_ready}!==4'b0001)
                $fatal(1,"extra output or incomplete recovery");
        end
        if(req!=N || sent!=N || nm!=expected_beats || nr!=nm ||
           errors!=expected_errors || peak!=64 || ahead==0 || interleave<31 ||
           ar_wait==0 || m_wait==0 || dual==0) $fatal(1,"missing coverage");
        $display("PASS AXI_ENGINE seed=%0d bursts=%0d beats=%0d errors=%0d cycles=%0d peak=%0d ahead=%0d switches=%0d ARstall=%0d OUTstall=%0d dual=%0d",
                 seed,done,nm,errors,cycle,peak,ahead,interleave,ar_wait,m_wait,dual);
        $finish;
    end
endmodule
`default_nettype wire
