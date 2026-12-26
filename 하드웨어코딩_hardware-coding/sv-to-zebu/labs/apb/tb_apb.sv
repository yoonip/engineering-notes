`timescale 1ns/1ps
`default_nettype none
module tb_apb #(
    parameter integer WAIT_CYCLES = 1
);
    logic pclk = 0, presetn = 0;
    logic psel = 0, penable = 0, pwrite = 0;
    logic [31:0] paddr = 0, pwdata = 0;
    wire pready, pslverr;
    wire [31:0] prdata;
    integer count = 0, waits_total = 0, errors_seen = 0;
    always #5 pclk = ~pclk;
    apb_regs #(.WAIT_CYCLES(WAIT_CYCLES)) dut (.*);

    // This watchdog covers a stalled bus even if no transaction ever finishes.
    initial begin
        repeat (200 + 20 * WAIT_CYCLES) @(posedge pclk);
        $fatal(1, "APB timeout addr=%h", paddr);
    end

    // Leave PSEL high between adjacent transfers. Each starts with SETUP.
    task automatic transfer(
        input logic wr, input logic [31:0] addr, data, expected,
        input logic expected_err
    );
        integer waits;
        logic [31:0] old_control, old_scratch;
        begin
            @(negedge pclk);
            psel = 1; penable = 0; pwrite = wr; paddr = addr; pwdata = data;
            old_control = dut.control;
            old_scratch = dut.scratch;
            @(negedge pclk);
            penable = 1;
            waits = 0;
            @(posedge pclk);
            while (pready !== 1'b1) begin
                waits = waits + 1;
                if (waits > WAIT_CYCLES)
                    $fatal(1, "APB late/unknown PREADY at %h", addr);
                @(posedge pclk);
            end
            if (dut.control !== old_control || dut.scratch !== old_scratch)
                $fatal(1, "APB state changed before completion at %h", addr);
            if (waits != WAIT_CYCLES || pslverr !== expected_err)
                $fatal(1, "APB addr=%h waits=%0d err=%b expected_err=%b",
                       addr, waits, pslverr, expected_err);
            if (!wr && prdata !== expected)
                $fatal(1, "APB read %h got=%h want=%h", addr, prdata, expected);
            count = count + 1;
            errors_seen = errors_seen + pslverr;
            waits_total = waits_total + waits;
            $display("APB #%0d wr=%b addr=%h in=%h out=%h waits=%0d err=%b",
                     count, wr, addr, data, prdata, waits, pslverr);
        end
    endtask

    initial begin
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/apb.vcd");
            $dumpvars(0, tb_apb);
        end
        if (WAIT_CYCLES < 0) $fatal(1, "WAIT_CYCLES must be nonnegative");
        repeat (3) @(posedge pclk);
        @(negedge pclk);
        presetn = 1;
        // Direction, byte address, data driven, expected read value, error flag
        transfer(0, 0,  0, 0, 0);
        transfer(0, 4,  0, 0, 0);
        transfer(0, 8,  0, 32'h5349_5001, 0);
        transfer(1, 0,  32'h1234_5678, 0, 0);
        transfer(1, 4,  32'hcafe_babe, 0, 0);
        transfer(0, 0,  0, 32'h1234_5678, 0);
        transfer(1, 8,  32'hffff_ffff, 0, 1);
        transfer(0, 8,  0, 32'h5349_5001, 0);
        transfer(1, 2,  32'hffff_ffff, 0, 1);
        transfer(0, 2,  0, 0, 1);
        transfer(1, 32'h1000_0004, 32'hffff_ffff, 0, 1);
        transfer(0, 12, 0, 0, 1);
        transfer(0, 0,  0, 32'h1234_5678, 0);
        transfer(0, 4,  0, 32'hcafe_babe, 0);
        @(negedge pclk);
        psel = 0; penable = 0; presetn = 0;
        repeat (2) @(negedge pclk);
        presetn = 1;
        transfer(0, 0, 0, 0, 0);
        transfer(0, 4, 0, 0, 0);
        @(negedge pclk);
        psel = 0; penable = 0;
        if (count != 16 || errors_seen != 5 || waits_total != 16 * WAIT_CYCLES)
            $fatal(1, "APB coverage shortfall");
        $display("PASS APB transfers=%0d expected_errors=%0d wait_cycles=%0d",
                 count, errors_seen, waits_total);
        $finish;
    end
endmodule
`default_nettype wire
