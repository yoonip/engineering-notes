`timescale 1ps/1ps
`default_nettype none
module tb_async_fifo #(
    parameter integer DEPTH=8,
    parameter integer W_HALF=2000, R_HALF=2500, R_PHASE=174
);
    localparam integer N=1024;
    logic wclk=0, rclk=0, arst_n=1, run_rclk=0;
    logic s_valid=0, m_ready=0;
    logic [129:0] s_data='0;
    wire [129:0] m_data;
    wire s_ready, m_valid;
    async_fifo #(.DEPTH(DEPTH),.WIDTH(130)) dut(.*);

    // One accepted item per scoreboard entry. No DUT pointers used.
    logic [129:0] received [0:N-1];
    integer accepted, consumed, waits_in, waits_out, err_count, last_count;
    integer hold_in, hold_out, epoch=0, mode=0, flushed;
    bit s_fire, blocked_in, blocked_out;
    logic [129:0] pinned_in, pinned_out;
    integer seed;
    logic [31:0] x,y;
    function automatic [31:0] step(input logic [31:0] v);
        logic [31:0] u;
        begin u=v^(v<<13); u=u^(u>>17); step=u^(u<<5); end
    endfunction
    function automatic [129:0] packet(input integer phase, input integer n);
        logic [31:0] hash;
        begin
            hash=step($unsigned(n) ^ $unsigned(seed));
            packet={(n%23==4),(n%16==15),phase,n,hash,~hash};
        end
    endfunction

    always #(W_HALF) wclk = ~wclk;
    initial begin
        #(R_PHASE);
        forever begin #(R_HALF); if (run_rclk) rclk=~rclk; end
    end
    initial begin
        if (!$value$plusargs("SEED=%d",seed)) seed=17;
        if (seed<1) $fatal(1,"SEED must be positive");
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/cdc.vcd"); $dumpvars(0,tb_async_fifo);
        end
        repeat (50000) @(posedge wclk);
        $fatal(1,"CDC TIMEOUT accepted=%0d consumed=%0d",accepted,consumed);
    end

    // Drivers change at falling edges; random pauses are reproducible.
    always @(negedge wclk or negedge arst_n) begin
        if (!arst_n) begin s_valid<=0; s_data<=0; x<=$unsigned(seed); end
        else begin
            x<=step(x);
            if (!s_valid || s_fire) begin
                s_valid <= accepted<N && (epoch==0 || |x[1:0]);
                s_data <= packet(epoch,accepted);
            end
        end
    end
    always @(negedge rclk or negedge arst_n) begin
        if (!arst_n) begin m_ready<=0; y<=$unsigned(seed) ^ 32'hd14fc21b; end
        else begin
            y<=step(y);
            m_ready <= (mode==2) || (mode==1 && y[0]);
        end
    end

    // Nonblocking counter updates use pre-edge occupancy on coincident clocks.
    always @(posedge wclk or negedge arst_n) begin
        if (!arst_n) begin
            accepted<=0; waits_in<=0; s_fire<=0; blocked_in<=0; hold_in<=0;
        end else begin
            if ((^{s_ready,s_valid})===1'bx) $fatal(1,"CDC X on input handshake");
            if (blocked_in && (!s_valid || s_data!==pinned_in))
                $fatal(1,"source broke hold contract");
            blocked_in<=s_valid && !s_ready;
            pinned_in<=s_data;
            s_fire<=s_valid && s_ready;
            if (s_valid && !s_ready) begin
                waits_in<=waits_in+1;
                if (accepted-consumed==DEPTH) hold_in<=hold_in+1;
            end
            if (s_valid && s_ready) begin
                if (accepted>=N || accepted-consumed>=DEPTH)
                    $fatal(1,"CDC OVERFLOW accepted=%0d consumed=%0d",accepted,consumed);
                if (s_data!==packet(epoch,accepted)) $fatal(1,"input sequence error");
                received[accepted]<=s_data;
                accepted<=accepted+1;
            end
        end
    end
    always @(posedge rclk or negedge arst_n) begin
        if (!arst_n) begin
            consumed<=0; waits_out<=0; blocked_out<=0; hold_out<=0;
            err_count<=0; last_count<=0;
        end else begin
            if ((^{m_valid,m_ready})===1'bx) $fatal(1,"CDC X on output handshake");
            if (blocked_out && (!m_valid || m_data!==pinned_out))
                $fatal(1,"CDC HOLD index=%0d prior=%h now=%h",consumed,pinned_out,m_data);
            blocked_out<=m_valid && !m_ready;
            pinned_out<=m_data;
            if (m_valid) begin
                if (consumed>=accepted) $fatal(1,"CDC UNDERFLOW index=%0d",consumed);
                if (m_data!==received[consumed])
                    $fatal(1,"CDC ORDER index=%0d want=%h got=%h",
                           consumed,received[consumed],m_data);
                if (m_ready) begin
                    consumed<=consumed+1;
                    if (m_data[129]) err_count<=err_count+1;
                    if (m_data[128]) last_count<=last_count+1;
                end else begin
                    waits_out<=waits_out+1;
                    if (m_data[128]) hold_out<=hold_out+1;
                end
            end
        end
    end

    initial begin
        // Epoch 0: fill while the receiving clock is unavailable.
        #1; arst_n=0;
        repeat (6) @(negedge wclk); #1; arst_n=1;
        wait (accepted==DEPTH);
        repeat (5) @(negedge wclk);
        if (s_ready!==0 || m_valid!==0 || consumed!=0 || hold_in==0)
            $fatal(1,"stopped clock did not contain full FIFO");
        #1; run_rclk=1;
        wait (waits_out>=4);
        @(negedge rclk); #1; run_rclk=0; // pause only at low level
        flushed=accepted-consumed;
        if (flushed!=DEPTH) $fatal(1,"wrong flush setup");
        arst_n=0;
        #2;
        if (s_ready!==0 || m_valid!==0) $fatal(1,"asynchronous flush failed");

        // Epoch 1: no old entry may reappear. Fill again, then cross many wraps.
        repeat (5) @(negedge wclk); #1;
        epoch=1; mode=1; arst_n=1;
        wait (accepted==DEPTH);
        repeat (5) @(negedge wclk); #1;
        run_rclk=1;
        wait (accepted>=N/2);
        @(negedge rclk); #1; run_rclk=0;
        repeat (100) @(negedge wclk);
        if (s_ready!==0 || accepted-consumed!=DEPTH) $fatal(1,"clock stop overrun");
        #1; run_rclk=1;
        wait (accepted==N);
        @(negedge wclk); #1; mode=2;
        wait (consumed==N);
        repeat (10) @(posedge rclk);
        if (m_valid!==0 || s_ready!==1 || hold_in==0 || hold_out==0 ||
            err_count!=45 || last_count!=64)
            $fatal(1,"CDC coverage missing full=%0d held_last=%0d err=%0d last=%0d",
                   hold_in,hold_out,err_count,last_count);
        $display("PASS CDC depth=%0d w_ps=%0d r_ps=%0d phase=%0d seed=%0d flushed=%0d issued=%0d read=%0d stalled_last=%0d full_stalls=%0d err=%0d last=%0d",
            DEPTH,2*W_HALF,2*R_HALF,R_PHASE,seed,flushed,accepted,consumed,hold_out,hold_in,err_count,last_count);
        $finish;
    end
endmodule
`default_nettype wire
