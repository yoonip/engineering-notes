`timescale 1ns/1ps
`default_nettype none
module tb_power;
    localparam integer LIMIT=16;
    logic clk=0, rst_n=0, sleep_req=1;
    logic power_good, clock_ok, init_ok, iso_ack, drained;
    logic power_d, clock_d, init_d, iso_d, drain_d;
    logic inject_drop=0, stuck_clamp=0, offer=0, can_retire=0;
    wire stop_req, isolate, domain_rst_n, clock_en, switch_en, running, sleeping;
    wire [1:0] fault;
    wire [3:0] state;
    integer pending, accepted, retired;
    wire add = offer && running && !stop_req;
    wire sub = pending!=0 && init_ok && !iso_ack && can_retire;
    power_ctrl #(.LIMIT(LIMIT)) dut(.*);
    always #5 clk=~clk;
    initial begin
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/power.vcd"); $dumpvars(0,tb_power);
        end
        repeat (1000) @(posedge clk);
        $fatal(1,"POWER TIMEOUT state=%0d fault=%0d",state,fault);
    end

    // Abstract, two-cycle feedback model. No actual supplies or gated clocks.
    // The pending counter is independent of the sequencer.
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            power_good<=0; clock_ok<=0; init_ok<=0; iso_ack<=0; drained<=0;
            power_d<=0; clock_d<=0; init_d<=0; iso_d<=0; drain_d<=0;
            pending<=0; accepted<=0; retired<=0;
        end else begin
            power_d<=switch_en && !inject_drop; power_good<=power_d;
            clock_d<=clock_en && power_good; clock_ok<=clock_d;
            init_d<=domain_rst_n && clock_ok; init_ok<=init_d;
            iso_d<=isolate && !stuck_clamp; iso_ack<=iso_d;
            drain_d<=stop_req && pending==0 && init_ok; drained<=drain_d;
            pending<=pending+integer'(add)-integer'(sub);
            if (add) accepted<=accepted+1;
            if (sub) retired<=retired+1;
        end
    end

    // Check the observations that existed BEFORE each transition.
    logic old_iso, old_drained, old_power, old_clock, old_rst;
    logic old_clock_ok, old_power_good, old_iso_ack, old_init_ok;
    always @(negedge clk) begin
        if (rst_n) begin
            if ((^{switch_en,clock_en,domain_rst_n,isolate,stop_req,state,fault})===1'bx)
                $fatal(1,"POWER UNKNOWN");
            if (clock_en && !old_clock && !old_power_good)
                $fatal(1,"POWER EARLY_CLOCK without power_good");
            if (domain_rst_n && !old_rst && !old_clock_ok)
                $fatal(1,"POWER EARLY_RELEASE");
            if (!isolate && old_iso && (!old_init_ok || !old_drained))
                $fatal(1,"POWER EARLY_JOIN");
            if (running && (stop_req || iso_ack || !init_ok || !clock_ok))
                $fatal(1,"POWER INVALID_RUN");
            if (isolate && !old_iso && fault!=2 && (!old_drained || pending!=0))
                $fatal(1,"POWER EARLY_CLAMP pending=%0d",pending);
            if (!domain_rst_n && old_rst && fault!=2 && !old_iso_ack)
                $fatal(1,"POWER EARLY_RESET");
            if (!clock_en && old_clock && fault!=2 && (old_init_ok || old_drained))
                $fatal(1,"POWER EARLY_HALT");
            if (!switch_en && old_power && (old_clock_ok || !old_iso_ack || pending!=0))
                $fatal(1,"POWER EARLY_OFF");
            if (sleeping && (power_good || !iso_ack || pending!=0))
                $fatal(1,"POWER INVALID_OFF");
        end
        old_clock=clock_en; old_power=switch_en; old_rst=domain_rst_n;
        old_iso=isolate; old_drained=drained;
        old_clock_ok=clock_ok; old_power_good=power_good;
        old_iso_ack=iso_ack; old_init_ok=init_ok;
    end

    task automatic cold_boot;
        begin
            @(negedge clk); #1; rst_n=0; offer=0; can_retire=0;
            inject_drop=0; stuck_clamp=0; sleep_req=1;
            repeat (3) @(negedge clk);
            #1; rst_n=1; wait(sleeping); @(negedge clk);
        end
    endtask
    task automatic wake_up;
        begin
            sleep_req=0; wait(running); @(negedge clk);
        end
    endtask
    task automatic queue_three;
        begin
            offer=1; repeat (3) @(negedge clk); offer=0;
            if (accepted!=3 || pending!=3) $fatal(1,"POWER QUEUE");
            sleep_req=1;
        end
    endtask
    task automatic check_timeout(input logic [3:0] expected);
        begin
            wait(state==expected);
            repeat (LIMIT-1) @(posedge clk);
            @(negedge clk);
            if (fault!=0) $fatal(1,"POWER PREMATURE_TIMEOUT");
            @(negedge clk);
            if (fault!=1 || state!=expected || !stop_req)
                $fatal(1,"POWER MISSING_TIMEOUT expected=%0d got=%0d",expected,state);
            repeat (3) @(negedge clk);
            if (fault!=1 || state!=expected) $fatal(1,"POWER LOST_FAULT");
        end
    endtask

    initial begin
        cold_boot(); wake_up(); queue_three();
        repeat (4) @(negedge clk);
        if (!stop_req || isolate || pending!=3) $fatal(1,"POWER STALL");
        sleep_req=0; can_retire=1; // wake queued while draining
        wait(sleeping);
        if (accepted!=3 || retired!=3 || fault!=0) $fatal(1,"POWER LOST_RESPONSE");
        wait(running);
        $display("PASS POWER sleep+wake accepted=%0d retired=%0d",accepted,retired);

        cold_boot(); wake_up(); queue_three(); check_timeout(8);
        if (!clock_en || !switch_en || !domain_rst_n || isolate || pending!=3)
            $fatal(1,"POWER DRAIN_LOSS");
        $display("PASS POWER blocked drain preserved pending=%0d",pending);

        cold_boot(); wake_up(); stuck_clamp=1; sleep_req=1; check_timeout(9);
        if (!switch_en || !isolate || !clock_en || !domain_rst_n)
            $fatal(1,"POWER CLAMP_TIMEOUT");
        $display("PASS POWER missing isolation feedback");

        cold_boot(); inject_drop=1; sleep_req=0; check_timeout(2);
        if (clock_en || !isolate || domain_rst_n) $fatal(1,"POWER RAMP_TIMEOUT");
        $display("PASS POWER missing power_good");

        cold_boot(); wake_up(); inject_drop=1;
        wait(fault!=0); @(negedge clk);
        if (fault!=2 || !isolate || !stop_req || domain_rst_n || clock_en)
            $fatal(1,"POWER BROWNOUT");
        $display("PASS POWER supply loss detected");
        $finish;
    end
endmodule
`default_nettype wire
