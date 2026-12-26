`timescale 1ns/1ps
`default_nettype none
// Protocol model for a controlled throughput experiment. No DRAM timing claims.
module tb_system #(parameter integer DEPTH=8);
    logic clk=0,out_clk=0,arst_n=0;
    always #2 clk=~clk;
    integer period=5, mode=1, gap=0, latency=8;
    initial begin
        if (!$value$plusargs("PERIOD=%d",period)) period=5;
        if (!$value$plusargs("MODE=%d",mode)) mode=1;
        if (!$value$plusargs("GAP=%d",gap)) gap=0;
        if (!$value$plusargs("LATENCY=%d",latency)) latency=8;
        if (period<2 || period>50 || mode<0 || mode>2 || gap<0 ||
            gap>20 || latency<1 || latency>512) $fatal(1,"configuration out of range");
        #0.37;
        forever #(period*0.5) out_clk=~out_clk;
    end
    localparam [31:0] START=32'h0001_0ff0;
    localparam integer N=1024;
    logic req_valid=0;
    wire [31:0] req_addr=START;
    wire [15:0] req_beats=16'd1024;
    wire req_ready, rejected, protocol_fault;
    wire arvalid, rready,out_valid,out_last,out_err;
    wire [31:0] araddr;
    wire [1:0] arid,arburst;
    wire [2:0] arsize;
    wire [7:0] arlen;
    logic arready=0,rvalid=0,rlast=0,out_ready=0;
    logic [1:0] rid=0,rresp=0;
    logic [127:0] rdata=0;
    wire [127:0] out_data;
    read_path #(.DEPTH(DEPTH)) dut(.*);
    function automatic [127:0] word(input [31:0] a);
        word={a,~a,a^32'h2468_ace0,a+32'h3210};
    endfunction
    integer busy[0:3], seq[0:3], todo[0:3], due[0:3];
    logic [31:0] cursor[0:3];
    integer i,j,k,chosen,rr=0,cycle=0,next_addr=START,ars=0,rs=0,pushed=0;
    integer blocked=0, bubble=0, reversed=0, num=0, peak=0;
    integer reads=0,lasts=0,errors=0,output_edges=0;
    integer pending=0;
    bit hold=0;
    logic [129:0] held;
    realtime started, first_time;
    initial begin
        for (i=0;i<4;i=i+1) busy[i]=0;
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/system.vcd"); $dumpvars(0,tb_system);
        end
        #11.31; arst_n=1;
        @(negedge clk); req_valid=1;
        do @(posedge clk); while (!req_ready);
        started=$realtime;
        @(negedge clk); req_valid=0;
    end
    always @(posedge clk) begin
        cycle=cycle+1;
        if (cycle>100000) $fatal(1,"path timeout AR=%0d R=%0d OUT=%0d",ars,rs,reads);
        if (pending && (arvalid!==0 || rvalid!==0 || dut.m_valid!==0 || dut.cmd_valid!==0))
            $fatal(1,"unexpected work during drain");
        if (arst_n && (rejected || protocol_fault)) $fatal(1,"unexpected fault");
        if (arvalid && arready) begin
            if (busy[arid] || araddr!==next_addr || arsize!==4 || arburst!==1 ||
                arlen>15 || araddr[11:4]+{1'b0,arlen}>255)
                $fatal(1,"AR id/address/size");
            if ((ars==0 && arlen!=0) || (ars>=1 && ars<=63 && arlen!=15) ||
                (ars==64 && arlen!=14)) $fatal(1,"not maximal");
            seq[arid]=ars; busy[arid]=1; todo[arid]=arlen+1;
            cursor[arid]=araddr; due[arid]=cycle+latency;
            next_addr=next_addr+16*(arlen+1); ars=ars+1;
            num=num+1;
        end
        if (num>peak) peak=num;
        if (!dut.m_valid && rs>pushed) bubble=bubble+1;
        if (rvalid && rready) begin
            for (j=0;j<4;j=j+1)
                if (busy[j] && seq[j]<seq[rid]) reversed=reversed+1;
            rs=rs+1; todo[rid]=todo[rid]-1;
            cursor[rid]=cursor[rid]+16; rr=(rid+1)%4;
            if (rlast) begin busy[rid]=0; num=num-1; end
        end
        if (dut.m_valid && dut.m_ready) pushed=pushed+1;
        if (dut.m_valid && !dut.m_ready) blocked=blocked+1;
    end
    // mode 0: oldest; 1: interleaved round robin; 2: youngest eligible slot.
    always @(negedge clk) if (arst_n) begin
        arready=(cycle%11!=3);
        if (!rvalid || rready) begin
            chosen=-1;
            for(k=0;k<4;k=k+1) begin
                i=(k+rr)%4;
                if (busy[i] && cycle+1>=due[i]) begin
                    if (chosen<0) chosen=i;
                    else if (mode==0 && seq[i]<seq[chosen]) chosen=i;
                    else if (mode==2 && seq[i]>seq[chosen]) chosen=i;
                end
            end
            rvalid=(chosen>=0);
            if (rvalid) begin
                rid=chosen[1:0]; rlast=(todo[chosen]==1);
                rdata=word(cursor[chosen]);
                if (cursor[chosen]==START+16*17) rresp=2'b10;
                else if (cursor[chosen]==START+16*1011) rresp=2'b11;
                else rresp=0;
                if ($test$plusargs("FLIP") && cursor[chosen]==START+16*39)
                    rdata[5]=~rdata[5];
            end
        end
    end
    always @(negedge out_clk) begin
        out_ready=arst_n && (output_edges%(gap+1)==0);
    end
    always @(posedge out_clk) if (arst_n) begin
        output_edges=output_edges+1;
        if (hold && (out_valid!==1 || {out_err,out_last,out_data}!==held))
            $fatal(1,"output changed while stalled");
        hold=out_valid && !out_ready;
        held={out_err,out_last,out_data};
        if (pending && out_valid!==0) $fatal(1,"spurious output");
        if (out_valid && out_ready) begin
            if (reads==0) first_time=$realtime;
            if (reads>=N || out_err!==((reads==17)||(reads==1011)) ||
                (!out_err && out_data!==word(START+16*reads)) ||
                out_last!==((reads%16==0)||(reads==N-1)))
                $fatal(1,"ordered output mismatch at beat %0d",reads);
            lasts=lasts+out_last; errors=errors+out_err; reads=reads+1;
            if (reads==N) begin
                if (rs!=N || pushed!=N || ars!=65 || lasts!=65 || errors!=2 || num!=0 ||
                    next_addr!=START+N*16 || peak<2 || (mode!=0 && reversed==0))
                    $fatal(1,"drain counts");
                $display("METRIC first_ns=%0.3f elapsed_ns=%0.3f fifo_stall=%0d no_head=%0d peak=%0d inversions=%0d",
                    first_time-started,$realtime-started,blocked,bubble,peak,reversed);
                pending=1;
            end
        end
        else if (pending>0) begin
            pending=pending+1;
            if (pending==17) begin
                if (rs!=N || pushed!=N || ars!=65 || num!=0 || out_valid!==0 || arvalid!==0 || rvalid!==0 || dut.m_valid!==0)
                    $fatal(1,"extra work");
                $display("PASS PATH bursts=%0d beats=%0d tails=%0d errors=%0d",ars,reads,lasts,errors);
                $finish;
            end
        end
    end
endmodule
`default_nettype wire
