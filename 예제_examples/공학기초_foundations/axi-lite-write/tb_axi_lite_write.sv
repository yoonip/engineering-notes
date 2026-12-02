`timescale 1ns/1ps

module tb_axi_lite_write;
    localparam logic [31:0] RESET_VALUE = 32'h11223344;
    localparam logic [1:0] OKAY = 2'b00;
    localparam logic [1:0] SLVERR = 2'b10;
    logic aclk = 0;
    logic aresetn = 0;
    logic awvalid = 0, awready;
    logic [7:0] awaddr = 0;
    logic wvalid = 0, wready;
    logic [31:0] wdata = 0;
    logic [3:0] wstrb = 0;
    logic bvalid, bready = 0;
    logic [1:0] bresp;
    logic [31:0] reg_value;
    logic write_commit;
    bit held_b = 0;
    logic [1:0] held_resp;
    int aw_count = 0, w_count = 0, b_count = 0, commit_count = 0;
    string trace_path;

    axi_lite_write dut (.*);

    always #5 aclk = ~aclk;

    always @(posedge aclk) begin
        if (!aresetn) begin
            held_b = 0;
        end else begin
            if (held_b && (bvalid !== 1'b1 || bresp !== held_resp))
                $fatal(1, "B validity or response changed while stalled");
            if (bvalid && (awready || wready))
                $fatal(1, "this one-transaction example must stall AW and W during B");
            if (awvalid && awready) aw_count++;
            if (wvalid && wready) w_count++;
            if (bvalid && bready) b_count++;
            held_b = bvalid && !bready;
            held_resp = bresp;
            #1;
            if (write_commit) commit_count++;
        end
    end

    task automatic send_aw(input int wait_cycles, input logic [7:0] address);
        repeat (wait_cycles + 1) @(negedge aclk);
        awaddr = address;
        awvalid = 1;
        do @(posedge aclk); while (!awready);
        @(negedge aclk);
        awvalid = 0;
        awaddr = 8'hA5;  // Change the bus after its address was accepted.
    endtask

    task automatic send_w(
        input int wait_cycles, input logic [31:0] data, input logic [3:0] strobe
    );
        repeat (wait_cycles + 1) @(negedge aclk);
        wdata = data;
        wstrb = strobe;
        wvalid = 1;
        do @(posedge aclk); while (!wready);
        @(negedge aclk);
        wvalid = 0;
        wdata = 32'hBAD0BAD0;
        wstrb = 4'h0;  // Neither live input bus may substitute for saved W.
    endtask

    task automatic expect_value(
        input logic [31:0] value, input bit response_present, input string label
    );
        if (reg_value !== value || bvalid !== response_present)
            $fatal(1, "%s: reg=%08h, bvalid=%b", label, reg_value, bvalid);
    endtask

    task automatic receive_b(
        input logic [1:0] response, input logic [31:0] value,
        input int stall_cycles, input string label
    );
        do @(negedge aclk); while (!bvalid);
        expect_value(value, 1, label);
        if (bresp !== response) $fatal(1, "%s: response=%b", label, bresp);
        repeat (stall_cycles) begin
            @(negedge aclk);
            expect_value(value, 1, label);
            if (bresp !== response) $fatal(1, "%s: response changed", label);
        end
        bready = 1;
        @(negedge aclk);
        bready = 0;
        expect_value(value, 0, label);
        $display("%s reg=%08h resp=%b AW/W/B=%0d/%0d/%0d commit=%0d",
                 label, value, response, aw_count, w_count, b_count, commit_count);
    endtask

    task automatic expect_counts(input int aw, input int w, input int b, input int commits);
        if (aw_count != aw || w_count != w || b_count != b || commit_count != commits)
            $fatal(1, "counts AW/W/B=%0d/%0d/%0d commit=%0d",
                   aw_count, w_count, b_count, commit_count);
    endtask

    task automatic check_partial(input logic [31:0] value, input bit address_first);
        repeat (3) @(negedge aclk);
        expect_value(value, 0, "one half pending");
        if (awready !== !address_first || wready !== address_first)
            $fatal(1, "expected only the empty channel to be ready");
    endtask

    initial begin
        if ($value$plusargs("vcd=%s", trace_path)) begin
            $dumpfile(trace_path);
            $dumpvars(0, tb_axi_lite_write);
        end
        repeat (2) @(posedge aclk);
        aresetn <= 1;
        @(negedge aclk);
        expect_value(RESET_VALUE, 0, "initial reset");

        fork
            send_aw(0, 8'h00);
            send_w(4, 32'hAABBCCDD, 4'b0101);
            check_partial(RESET_VALUE, 1);
        join
        receive_b(OKAY, 32'h11BB33DD, 4, "AW_FIRST");
        expect_counts(1, 1, 1, 1);

        fork
            send_aw(4, 8'h00);
            send_w(0, 32'hDEADBEEF, 4'b1010);
            check_partial(32'h11BB33DD, 0);
        join
        receive_b(OKAY, 32'hDEBBBEDD, 0, "W_FIRST");
        expect_counts(2, 2, 2, 2);

        fork
            send_aw(0, 8'h00);
            send_w(0, 32'hFFFFFFFF, 4'h0);
        join
        receive_b(OKAY, 32'hDEBBBEDD, 0, "ZERO_STROBE");
        expect_counts(3, 3, 3, 2);

        fork
            send_aw(0, 8'h04);
            send_w(0, 32'h00000000, 4'hF);
        join
        receive_b(SLVERR, 32'hDEBBBEDD, 2, "UNMAPPED_OFFSET");
        expect_counts(4, 4, 4, 2);

        fork
            send_aw(0, 8'h02);
            send_w(0, 32'h00000000, 4'h0);
        join
        receive_b(SLVERR, 32'hDEBBBEDD, 0, "UNSUPPORTED_UNALIGNED_ZERO_STROBE");
        expect_counts(5, 5, 5, 2);

        // Diagnostic stimulus deliberately resets an unfinished transaction.
        send_aw(0, 8'h04);
        @(negedge aclk);
        aresetn = 0;
        repeat (2) @(posedge aclk);
        aresetn <= 1;
        @(negedge aclk);
        expect_value(RESET_VALUE, 0, "flush partial write");
        expect_counts(6, 5, 5, 2);

        fork
            send_aw(4, 8'h00);
            send_w(0, 32'hCAFEF00D, 4'hF);
            check_partial(RESET_VALUE, 0);
        join
        receive_b(OKAY, 32'hCAFEF00D, 0, "AFTER_RESET");
        expect_counts(7, 6, 6, 3);

        $display("PASS independent channels, byte strobes, B stall and reset");
        $finish;
    end

    initial #10000 $fatal(1, "timeout waiting for an AXI write channel");
endmodule
