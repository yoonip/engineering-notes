`timescale 1ns/1ps
`default_nettype none
module tb_ecc_bank;
    logic clk=0, rst_n=0, req_valid=0, rsp_ready=0;
    logic [1:0] req_addr=0;
    logic [7:0] req_strb=0;
    logic [63:0] req_data=0;
    wire req_ready, rsp_valid, rsp_ce, rsp_poison;
    wire [63:0] rsp_data;
    wire scrub_evt, scrub_repair, scrub_poison;
    wire [1:0] scrub_addr;
    ecc_bank dut(.*);
    always #2 clk=~clk;
    integer requests=0,repairs=0,quarantines=0,blocked=0,grants=0,replies=0;
    integer m,lane;
    logic [1:0] last_bg;
    logic [63:0] model,pattern;
    logic [71:0] saved;
    localparam [63:0] A=64'h0123_4567_89ab_cdef, B=64'h8877_6655_4433_2211;
    initial begin repeat(9000) @(posedge clk); $fatal(1,"bank timeout"); end

    always @(posedge clk) begin
        if (req_valid && req_ready) grants=grants+1;
        if (rsp_valid && rsp_ready) replies=replies+1;
        if (scrub_evt) begin
            last_bg=scrub_addr;
            if (scrub_repair && !scrub_poison) repairs=repairs+1;
            else if (!scrub_repair && scrub_poison) quarantines=quarantines+1;
            else $fatal(1,"unexpected scrub disposition");
        end
    end

    // Called and returned at falling edges. Immediately re-offer after retirement
    // to exercise priority over pending work without inserting an idle cycle.
    task automatic access_word(input logic [1:0] a, input logic [7:0] st,
        input logic [63:0] d, input logic [63:0] expected,
        input bit expect_ce, input bit expect_poison);
        integer waited;
        begin
            req_valid=1; req_addr=a; req_strb=st; req_data=d;
            waited=0;
            @(posedge clk);
            while(req_ready!==1) begin
                waited=waited+1;
                if(waited>2) $fatal(1,"foreground starvation");
                @(posedge clk);
            end
            if(waited>0) blocked=blocked+1;
            @(negedge clk); req_valid=0;
            if(req_ready!==0 || rsp_valid!==0) $fatal(1,"missing bank lock");
            @(negedge clk);
            repeat(3) begin
                if({rsp_valid,rsp_data,rsp_ce,rsp_poison}!=={1'b1,expected,expect_ce,expect_poison}
                   || req_ready!==0 || scrub_evt!==0)
                    $fatal(1,"reply n=%0d addr=%0d mask=%h got=%h CE=%b poison=%b",
                           requests,a,st,rsp_data,rsp_ce,rsp_poison);
                @(negedge clk);
            end
            rsp_ready=1;
            @(negedge clk); rsp_ready=0;
            if(rsp_valid!==0) $fatal(1,"repeated response");
            requests=requests+1;
        end
    endtask

    task automatic service_idle(input logic [1:0] a, input bit repair);
        begin
            @(negedge clk);
            if(req_ready!==0 || rsp_valid!==0) $fatal(1,"missing background lock");
            @(negedge clk);
            if({scrub_evt,scrub_addr,scrub_repair,scrub_poison}!=={1'b1,a,repair,!repair})
                $fatal(1,"background disposition");
        end
    endtask

    initial begin
        if($test$plusargs("VCD")) begin
            $dumpfile("build/ecc_bank.vcd"); $dumpvars(0,tb_ecc_bank);
        end
        repeat(3) @(negedge clk); rst_n=1;
        // Cold reads and partial writes cannot turn uninitialized bytes into data.
        access_word(0,0,0,0,0,1);
        access_word(0,1,64'h55,0,0,1);
        access_word(0,8'hff,A,A,0,0);
        access_word(1,8'hff,B,B,0,0);

        // Direct deposits at quiescent falling edges model physical bit upsets.
        // Correct the bad low bit before merging an unrelated top byte.
        dut.ram[0]=dut.ram[0]^72'h4;
        access_word(0,0,0,A,1,0);
        if(dut.pending!==4'b0001) $fatal(1,"repair not scheduled");
        access_word(0,8'h80,B,64'h8823_4567_89ab_cdef,1,0);
        if(dut.pending!==0 || repairs!=0) $fatal(1,"stale repair after RMW");
        access_word(0,0,0,64'h8823_4567_89ab_cdef,0,0);

        // Full replacement cancels the old repair without consulting old data.
        dut.ram[0]=dut.ram[0]^72'h1;
        access_word(0,0,0,64'h8823_4567_89ab_cdef,1,0);
        access_word(0,8'hff,A,A,0,0);
        if(dut.pending!==0) $fatal(1,"old repair survived full overwrite");
        access_word(0,0,0,A,0,0);

        // Idle background repair must update the array, including overall parity.
        saved=dut.ram[1];
        dut.ram[1]=saved^(72'b1<<71);
        access_word(1,0,0,B,1,0);
        service_idle(1,1);
        if(dut.ram[1]!==saved) $fatal(1,"parity not repaired");
        access_word(1,0,0,B,0,0);

        // A second upset between read and scrub forces a fresh UE decision.
        dut.ram[0]=dut.ram[0]^72'h4;
        access_word(0,0,0,A,1,0);
        dut.ram[0]=dut.ram[0]^72'h10;
        saved=dut.ram[0];
        service_idle(0,0);
        if(dut.ram[0]!==saved || dut.poisoned[0]!==1) $fatal(1,"UE overwritten");
        access_word(0,1,B,0,0,1);
        if(dut.ram[0]!==saved) $fatal(1,"poisoned RMW changed array");
        dut.ram[0]=saved^72'h14;
        access_word(0,0,0,0,0,1); // Even if raw bits recover, poison is sticky.
        access_word(0,8'hff,A,A,0,0);
        access_word(0,0,0,A,0,0);

        // Detect an unmarked double fault during the RMW itself.
        dut.ram[0]=dut.ram[0]^72'h3;
        saved=dut.ram[0];
        access_word(0,8'hfe,B,0,0,1);
        if(dut.ram[0]!==saved || dut.poisoned[0]!==1) $fatal(1,"unsafe partial write");
        access_word(0,8'hff,A,A,0,0);

        // Two correctable words. One bypass, then mandatory round-robin repairs.
        dut.ram[0]=dut.ram[0]^72'h4;
        dut.ram[1]=dut.ram[1]^72'h8;
        access_word(0,0,0,A,1,0);
        access_word(1,0,0,B,1,0);
        if(dut.pending!==4'b0011) $fatal(1,"lost repair address");
        access_word(0,0,0,A,1,0);
        if(last_bg!==1 || repairs!=2 || dut.pending!==1) $fatal(1,"round robin first");
        access_word(1,0,0,B,0,0);
        if(last_bg!==0 || repairs!=3 || dut.pending!==0) $fatal(1,"round robin wrap");
        access_word(0,0,0,A,0,0);

        // Exhaust every nonempty partial byte mask, verifying persistence by readback.
        model=A;
        access_word(2,8'hff,A,A,0,0);
        for(m=1;m<255;m=m+1) begin
            pattern=~model;
            for(lane=0;lane<8;lane=lane+1)
                if(m[lane]) model[lane*8+:8]=pattern[lane*8+:8];
            access_word(2,m[7:0],pattern,model,0,0);
            access_word(2,0,0,model,0,0);
        end
        if(requests!=grants || replies!=grants || repairs!=3 || quarantines!=1 || blocked!=2)
            $fatal(1,"event ledger");
        $display("PASS ECC_BANK requests=%0d masks=254 repair=%0d scrub_ue=%0d forced=%0d",
                 requests,repairs,quarantines,blocked);
        $finish;
    end
endmodule
`default_nettype wire
