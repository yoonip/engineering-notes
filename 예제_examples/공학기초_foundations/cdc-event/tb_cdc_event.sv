`timescale 1ns/1ps

module tb_cdc_event;
    logic src_clk = 0;
    logic dst_clk = 0;
    logic src_rst = 1;
    logic dst_rst = 1;
    logic src_attempt = 0;
    logic src_ready, level_event, toggle_event, request_event;
    int offers = 0;
    int accepts = 0;
    int count_level = 0;
    int count_toggle = 0;
    int count_request = 0;
    string trace_path;

    cdc_event dut (
        .src_clk(src_clk), .src_rst(src_rst), .src_attempt(src_attempt),
        .src_ready(src_ready), .dst_clk(dst_clk), .dst_rst(dst_rst),
        .dst_level_event(level_event), .dst_toggle_event(toggle_event),
        .dst_request_event(request_event)
    );

    always #2 src_clk = ~src_clk;
    always #15 dst_clk = ~dst_clk;

    always @(posedge src_clk) begin
        if (!src_rst && src_attempt) begin
            offers++;
            if (src_ready) accepts++;
            $display("src_ns=%0d attempt=1 ready=%0b", $time, src_ready);
        end
    end

    // Hard-coded edge times are read from the stimulus and clock table.
    always @(posedge dst_clk) begin
        #1;
        if (level_event) begin
            count_level++;
            if ($time != 556 || count_level != 1) $fatal(1, "unexpected level event");
        end
        if (toggle_event) begin
            count_toggle++;
            case (count_toggle)
                1: if ($time != 106) $fatal(1, "isolated toggle edge");
                2: if ($time != 316) $fatal(1, "retried toggle edge");
                3: if ($time != 556) $fatal(1, "toggle edge after rearm");
                default: $fatal(1, "extra toggle event");
            endcase
        end
        if (request_event) begin
            count_request++;
            case (count_request)
                1: if ($time != 106) $fatal(1, "isolated request edge");
                2: if ($time != 226) $fatal(1, "burst request edge");
                3: if ($time != 316) $fatal(1, "retried request edge");
                4: if ($time != 436) $fatal(1, "replay after unilateral reset");
                5: if ($time != 556) $fatal(1, "request edge after coordinated reset");
                default: $fatal(1, "extra request event");
            endcase
        end
        if (level_event || toggle_event || request_event)
            $display("dst_ns=%0d level=%0b toggle=%0b request=%0b",
                     $time - 1, level_event, toggle_event, request_event);
    end

    task automatic advance_to(input int target_ns);
        if ($time >= target_ns) $fatal(1, "invalid test schedule");
        #(target_ns - $time);
    endtask

    task automatic offer_at(input int drive_ns);
        advance_to(drive_ns);
        src_attempt = 1;  // Set up one nanosecond before the source edge.
        #2;
        src_attempt = 0;
    endtask

    task automatic expect_counts(
        input int a, input int l, input int t, input int r
    );
        if (accepts != a || count_level != l || count_toggle != t || count_request != r)
            $fatal(1, "ns=%0d accepts=%0d level=%0d toggle=%0d request=%0d",
                   $time, accepts, count_level, count_toggle, count_request);
    endtask

    initial begin
        if ($value$plusargs("vcd=%s", trace_path)) begin
            $dumpfile(trace_path);
            $dumpvars(0, tb_cdc_event);
        end

        advance_to(16);
        src_rst = 0;
        dst_rst = 0;

        offer_at(17);                         // source edge 18; level is missed
        advance_to(120); expect_counts(1, 0, 1, 1);

        offer_at(137); offer_at(145);          // source edges 138 and 146
        advance_to(233); expect_counts(2, 0, 1, 2);

        offer_at(237);                         // producer retries the refused offer
        advance_to(326); expect_counts(3, 0, 2, 3);

        advance_to(331); dst_rst = 1;         // deliberate reset contract violation
        advance_to(346); dst_rst = 0;
        advance_to(439); expect_counts(3, 0, 2, 4);

        advance_to(451); src_rst = 1; dst_rst = 1;
        advance_to(467); src_rst = 0; dst_rst = 0;
        offer_at(493);                         // level overlaps the destination edge 495
        advance_to(565); expect_counts(4, 1, 3, 5);
        if (offers != 5) $fatal(1, "unexpected total offers");

        $display("PASS narrow-loss toggle-cancel busy-refusal single-reset-replay coordinated-rearm");
        $finish;
    end
endmodule
