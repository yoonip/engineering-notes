`timescale 1ns/1ps

module tb_rv_skid_buffer #(
    parameter bit SECOND_SLOT = 1'b1
);
    localparam int CAPACITY = SECOND_SLOT ? 2 : 1;
    localparam int WIDTH = 10;
    typedef logic [WIDTH-1:0] payload_t;

    logic clk = 0;
    always #5 clk = !clk;
    logic reset, s_valid, s_ready, m_valid, m_ready;
    payload_t s_payload, m_payload;

    rv_skid_buffer #(.WIDTH(WIDTH), .SECOND_SLOT(SECOND_SLOT)) dut (.*);

    payload_t expected [0:1023];
    int sent = 0, received = 0, edge_count = 0;
    int first_in, first_out, last_out, longest_gap, simultaneous, stall_edges, peak;
    bit was_source_stalled, was_output_stalled, did_push, did_pop;
    payload_t held_input, held_output;
    logic [31:0] rng = 32'h1b78fa03;

    function automatic payload_t token(input int id);
        return {(id % 5 == 4), (id % 3 == 2), id[7:0]};
    endfunction

    task automatic step(
        input bit reset_now,
        input bit offer,
        input payload_t data,
        input bit take,
        input string label_text = ""
    );
        int before_count, after_count;
        @(negedge clk);
        reset = reset_now;
        s_valid = offer;
        s_payload = data;
        m_ready = take;
        @(posedge clk);
        // Read the handshake and the head before nonblocking updates take effect.
        edge_count++;
        did_push = 0;
        did_pop = 0;
        if (reset_now) begin
            sent = 0;
            received = 0;
            first_in = 0;
            first_out = 0;
            last_out = 0;
            longest_gap = 0;
            simultaneous = 0;
            stall_edges = 0;
            peak = 0;
            was_source_stalled = 0;
            was_output_stalled = 0;
            #1;
            if (m_valid !== 0 || s_ready !== 1)
                $fatal(1, "reset did not empty the channel");
        end else begin
            before_count = sent - received;
            if (s_ready !== (before_count < CAPACITY))
                $fatal(1, "input READY must depend only on current occupancy");
            if (m_valid !== (before_count > 0))
                $fatal(1, "output VALID does not match the pending-beat count");
            if (was_source_stalled && (!s_valid || s_payload !== held_input))
                $fatal(1, "test source broke the stall contract");
            if (was_output_stalled && (!m_valid || m_payload !== held_output))
                $fatal(1, "stalled output payload changed");
            if (m_valid && m_payload !== expected[received])
                $fatal(1, "output payload does not match queue head: got %03h, expected %03h",
                       m_payload, expected[received]);

            did_push = s_valid && s_ready;
            did_pop = m_valid && m_ready;
            if (did_pop) begin
                received++;
                if (first_out == 0)
                    first_out = edge_count;
                if (last_out != 0 && edge_count - last_out > longest_gap)
                    longest_gap = edge_count - last_out;
                last_out = edge_count;
            end
            if (did_push) begin
                expected[sent] = s_payload;
                sent++;
                if (first_in == 0)
                    first_in = edge_count;
            end
            if (did_push && did_pop)
                simultaneous++;
            was_source_stalled = s_valid && !s_ready;
            held_input = s_payload;
            was_output_stalled = m_valid && !m_ready;
            held_output = m_payload;
            if (was_output_stalled)
                stall_edges++;
            after_count = sent - received;
            if (after_count > peak)
                peak = after_count;
            if (label_text != "")
                $display("%s: before=%0d in=%0b out=%0b after=%0d",
                         label_text, before_count, did_push, did_pop, after_count);
            #1;
        end
    endtask

    initial begin : run
        string vcd_path;
        bit offer;
        if ($value$plusargs("vcd=%s", vcd_path)) begin
            $dumpfile(vcd_path);
            $dumpvars(0, tb_rv_skid_buffer);
        end

        step(1, 0, '0, 0);
        while (received < 8)
            step(0, sent < 8, token(sent), 1);
        if (last_out - first_out + 1 != (SECOND_SLOT ? 8 : 15)
            || first_out - first_in != 1 || longest_gap != (SECOND_SLOT ? 1 : 2))
            $fatal(1, "continuous traffic did not match the expected output cadence");
        $display("CONTINUOUS capacity=%0d outputs=%0d span=%0d first_latency=%0d longest_gap=%0d",
                 CAPACITY, received, last_out - first_out + 1, first_out - first_in,
                 longest_gap);

        if (SECOND_SLOT) begin
            step(1, 0, '0, 0);
            step(0, 1, token(101), 1, "E1 load A");
            step(0, 1, token(102), 0, "E2 buffer B while A stalls");
            step(0, 1, token(104), 0, "E3 full");
            step(0, 1, token(104), 1, "E4 drain A from full");
            step(0, 1, token(104), 1, "E5 drain B and accept C");
            step(0, 0, '0, 1, "E6 drain C");
            if (sent != 3 || received != 3 || peak != 2 || stall_edges != 2
                || simultaneous != 1 || longest_gap != 1)
                $fatal(1, "directed stall/recovery did not exercise the expected states");
        end

        step(1, 0, '0, 0);
        step(0, 1, token(150), 0);
        if (SECOND_SLOT)
            step(0, 1, token(151), 0);
        if (sent - received != CAPACITY)
            $fatal(1, "reset case did not reach full");
        step(1, 0, '0, 0);
        step(0, 1, token(152), 1);
        step(0, 0, '0, 1);
        if (sent != 1 || received != 1)
            $fatal(1, "reset leaked an old beat or swallowed the new one");
        $display("RESET discarded=%0d delivered_after_reset=%0d", CAPACITY, received);

        step(1, 0, '0, 0);
        for (int i = 0; i < 400; i++) begin
            rng = rng ^ (rng << 13);
            rng = rng ^ (rng >> 17);
            rng = rng ^ (rng << 5);
            offer = was_source_stalled || (rng[1:0] != 0);
            step(0, offer, token(sent), rng[4:3] != 0);
        end
        while (sent != received || was_source_stalled)
            step(0, was_source_stalled, token(sent), 1);
        if (received == 0 || sent != received || peak != CAPACITY || stall_edges == 0
            || (SECOND_SLOT && simultaneous == 0))
            $fatal(1, "varied traffic missed required coverage");
        $display("VARIED capacity=%0d sent=%0d received=%0d peak=%0d stalled=%0d simultaneous=%0d",
                 CAPACITY, sent, received, peak, stall_edges, simultaneous);
        $display("PASS skid buffer capacity=%0d", CAPACITY);
        $finish;
    end

    always @(posedge clk)
        if ($time > 8000)
            $fatal(1, "test timed out");
endmodule
