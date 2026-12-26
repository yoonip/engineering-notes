`timescale 1ns/1ps
`default_nettype none
module tb_filter;
    logic clk=0, rst_n=0, s_tvalid=0, s_tlast=0, m_tready=0;
    logic [7:0] s_tdata=0;
    wire [7:0] m_tdata;
    wire s_tready, m_tvalid, m_tlast;
    window_filter dut(.*);
    always #5 clk=~clk;
    localparam N=64;
    integer gap=0, n=0, issued=0, received=0, cycles=0, stalls=0, packets=0;
    integer prior=0, older=0, total=0, checksum=0;
    logic [8:0] expected [0:N-1];
    logic [8:0] held;
    bit waiting=0;

    function automatic integer sample(input integer idx);
        // Impulse, maximum plateau, then a reproducible ramp with wrap.
        if (idx==0 || (idx>=8 && idx<16)) sample=255;
        else if (idx<8) sample=0;
        else sample=(idx*37+11)%256;
    endfunction
    initial begin
        if (!$value$plusargs("GAP=%d",gap)) gap=0;
        if (gap<0 || gap>16) $fatal(1,"GAP must be 0..16");
        // Independent expected packets from the input specification, before time advances.
        for (n=0; n<N; n=n+1) begin
            total=sample(n)+2*prior+older;
            expected[n][7:0]=total/4;
            expected[n][8]=(n%8==7);
            older=prior; prior=sample(n);
            if (n%8==7) begin prior=0; older=0; end
        end
        if ($test$plusargs("CORRUPT")) expected[9][0]=~expected[9][0];
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/filter.vcd"); $dumpvars(0,tb_filter);
        end
        repeat(3) @(posedge clk);
        @(negedge clk); rst_n=1;
        while (received<N) begin
            s_tvalid=(issued<N);
            s_tlast=(issued%8==7);
            s_tdata=sample(issued);
            m_tready=(cycles%(gap+1)==0);
            @(posedge clk);
            cycles=cycles+1;
            if (cycles>2000) $fatal(1,"filter timeout");
            if ((m_tvalid !== 1'b0 && m_tvalid !== 1'b1) ||
                (s_tready !== 1'b0 && s_tready !== 1'b1)) $fatal(1,"unknown handshake");
            if (waiting && (!m_tvalid || {m_tlast,m_tdata}!==held))
                $fatal(1,"output changed under backpressure at cycle %0d",cycles);
            waiting=m_tvalid && !m_tready;
            if (waiting) begin held={m_tlast,m_tdata}; stalls=stalls+1; end
            if (m_tvalid && m_tready) begin
                if (received>=issued || {m_tlast,m_tdata}!==expected[received])
                    $fatal(1,"output mismatch index=%0d want=%h got=%h",received,expected[received],{m_tlast,m_tdata});
                received=received+1;
                packets=packets+m_tlast;
                checksum=checksum+m_tdata;
            end
            if (s_tready && s_tvalid) issued=issued+1;
            if (issued-received>2) $fatal(1,"capacity exceeded");
            @(negedge clk);
        end
        s_tvalid=0; m_tready=1;
        repeat (3) begin @(posedge clk); if (m_tvalid!==0) $fatal(1,"extra data"); end
        if (issued!=N || packets!=8 || (gap>0 && stalls==0))
            $fatal(1,"incomplete traffic");
        $display("PASS STREAM gap=%0d in=%0d out=%0d packets=%0d cycles=%0d stalled=%0d checksum=%0d",
            gap,issued,received,packets,cycles,stalls,checksum);
        $finish;
    end
endmodule
`default_nettype wire
