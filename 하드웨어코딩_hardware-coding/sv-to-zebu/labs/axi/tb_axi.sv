`timescale 1ns/1ps
`default_nettype none
module tb_axi;
    logic aclk = 0, aresetn = 0;
    logic awvalid = 0, wvalid = 0, bready = 0;
    logic arvalid = 0, rready = 0;
    logic [31:0] awaddr = 0, wdata = 0, araddr = 0;
    logic [3:0] wstrb = 0;
    logic [2:0] awprot = 0, arprot = 0;
    wire awready, wready, bvalid, arready, rvalid;
    wire [1:0] bresp, rresp;
    wire [31:0] rdata;
    localparam [1:0] OKAY = 0, SLVERR = 2;
    integer writes = 0, reads = 0, errors_seen = 0;
    integer aw_count = 0, w_count = 0, ar_count = 0;
    integer b_count = 0, r_count = 0;
    always #5 aclk = ~aclk;
    axi_lite_regs dut (.*);

    initial begin
        repeat (1000) @(posedge aclk);
        $fatal(1, "AXI watchdog timeout");
    end

    // Sample before the DUT's nonblocking updates at each rising edge.
    always @(posedge aclk) begin
        if (!aresetn) begin
            aw_count = 0; w_count = 0; ar_count = 0;
            b_count = 0; r_count = 0;
        end else begin
            if (bvalid && (b_count >= aw_count || b_count >= w_count))
                $fatal(1, "B response without a matched AW/W pair");
            if (rvalid && r_count >= ar_count)
                $fatal(1, "R response without AR");
            if (awvalid && awready) aw_count = aw_count + 1;
            if (wvalid && wready)   w_count = w_count + 1;
            if (arvalid && arready) ar_count = ar_count + 1;
            if (bvalid && bready)   b_count = b_count + 1;
            if (rvalid && rready)   r_count = r_count + 1;
        end
    end

    task automatic send_aw(input logic [31:0] a, input integer delay_cycles);
        begin
            repeat (1 + delay_cycles) @(negedge aclk);
            awaddr = a; awvalid = 1;
            do @(posedge aclk); while (awready !== 1'b1);
            @(negedge aclk);
            awvalid = 0; awaddr = 'x;
        end
    endtask

    task automatic send_w(
        input logic [31:0] d, input logic [3:0] s, input integer delay_cycles
    );
        begin
            repeat (1 + delay_cycles) @(negedge aclk);
            wdata = d; wstrb = s; wvalid = 1;
            do @(posedge aclk); while (wready !== 1'b1);
            @(negedge aclk);
            wvalid = 0; wdata = 'x; wstrb = 'x;
        end
    endtask

    task automatic write_tx(
        input logic [31:0] a, d, input logic [3:0] s,
        input integer aw_gap, w_gap, stalls, input logic [1:0] expected_resp
    );
        begin
            fork
                send_aw(a, aw_gap);
                send_w(d, s, w_gap);
            join
            do @(negedge aclk); while (bvalid !== 1'b1);
            repeat (stalls) begin
                @(posedge aclk);
                if (bvalid !== 1 || bresp !== expected_resp)
                    $fatal(1, "B changed during stall at %h", a);
            end
            if (stalls > 0) @(negedge aclk);
            bready = 1;
            @(posedge aclk);
            if (bvalid !== 1 || bresp !== expected_resp)
                $fatal(1, "B addr=%h response=%b want=%b", a, bresp, expected_resp);
            writes = writes + 1;
            if (bresp == SLVERR) errors_seen = errors_seen + 1;
            $display("AXI W addr=%h data=%h strb=%b gaps=%0d/%0d stall=%0d resp=%b",
                     a, d, s, aw_gap, w_gap, stalls, bresp);
            @(negedge aclk);
            bready = 0;
            if (bvalid !== 0) $fatal(1, "BVALID did not retire");
        end
    endtask

    task automatic read_tx(
        input logic [31:0] a, d, input integer stalls,
        input logic [1:0] expected_resp
    );
        begin
            @(negedge aclk);
            araddr = a; arvalid = 1;
            do @(posedge aclk); while (arready !== 1'b1);
            @(negedge aclk);
            arvalid = 0; araddr = 'x;
            while (rvalid !== 1'b1) @(negedge aclk);
            repeat (stalls) begin
                @(posedge aclk);
                if (rvalid !== 1 || rresp !== expected_resp || rdata !== d)
                    $fatal(1, "R changed during stall at %h", a);
            end
            if (stalls > 0) @(negedge aclk);
            rready = 1;
            @(posedge aclk);
            if (rvalid !== 1 || rresp !== expected_resp || rdata !== d)
                $fatal(1, "R addr=%h data=%h resp=%b want=%h/%b",
                       a, rdata, rresp, d, expected_resp);
            reads = reads + 1;
            if (rresp == SLVERR) errors_seen = errors_seen + 1;
            $display("AXI R addr=%h data=%h stall=%0d resp=%b", a, rdata, stalls, rresp);
            @(negedge aclk);
            rready = 0;
            if (rvalid !== 0) $fatal(1, "RVALID did not retire");
        end
    endtask

    initial begin
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/axi.vcd");
            $dumpvars(0, tb_axi);
        end
        repeat (3) @(posedge aclk);
        aresetn <= 1;
        // Clear an unmatched address. A later W must not reuse it.
        send_aw(4, 0);
        aresetn = 0;
        repeat (2) @(posedge aclk);
        if (bvalid !== 0 || rvalid !== 0) $fatal(1, "Bad response on reset");
        aresetn <= 1;

        read_tx(0, 0, 0, OKAY);
        read_tx(4, 0, 0, OKAY);
        read_tx(8, 32'h5349_5001, 2, OKAY);
        // Address, data, byte mask, address gap, data gap, B stalls, response.
        write_tx(0, 32'h1122_3344, 4'hf, 0, 3, 2, OKAY);
        read_tx(0, 32'h1122_3344, 3, OKAY);
        write_tx(0, 32'haabb_ccdd, 4'h5, 3, 0, 0, OKAY);
        read_tx(0, 32'h11bb_33dd, 0, OKAY);
        write_tx(4, 32'hcafe_babe, 4'hf, 0, 0, 0, OKAY);
        write_tx(4, 32'hffff_ffff, 4'h0, 0, 0, 1, OKAY);
        read_tx(4, 32'hcafe_babe, 0, OKAY);
        // R must hold the old word across an independent write.
        fork
            read_tx(4, 32'hcafe_babe, 6, OKAY);
            write_tx(4, 32'h7654_3210, 4'ha, 0, 0, 1, OKAY);
        join
        read_tx(4, 32'h76fe_32be, 0, OKAY);
        write_tx(8, 32'hffff_ffff, 4'hf, 0, 1, 2, SLVERR);
        read_tx(8, 32'h5349_5001, 0, OKAY);
        write_tx(2, 32'hffff_ffff, 4'hc, 1, 0, 0, SLVERR);
        read_tx(2, 0, 2, SLVERR);
        write_tx(32'h1000_0004, 0, 4'hf, 0, 0, 0, SLVERR);
        read_tx(12, 0, 0, SLVERR);
        read_tx(0, 32'h11bb_33dd, 0, OKAY);
        read_tx(4, 32'h76fe_32be, 0, OKAY);
        repeat (3) @(negedge aclk);
        if (aw_count != writes || w_count != writes || b_count != writes ||
            ar_count != reads || r_count != reads ||
            writes != 8 || reads != 13 || errors_seen != 5)
            $fatal(1, "AXI handshake count mismatch or missing test");
        $display("PASS AXI writes=%0d reads=%0d expected_errors=%0d", writes, reads, errors_seen);
        $finish;
    end
endmodule
`default_nettype wire
