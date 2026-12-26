`timescale 1ns/1ps
`default_nettype none
module tb_capture;
    reg clk=0, rst_n=0, cmd_valid=0, arready=0, rvalid=0, m_ready=0;
    reg [31:0] cmd_addr=0;
    reg [7:0] cmd_len=0;
    reg [1:0] rid=0, rresp=0;
    reg [127:0] rdata=0;
    reg rlast=0;
    wire cmd_ready, arvalid, rready, m_valid, m_last, m_err, protocol_fault;
    wire [31:0] araddr;
    wire [1:0] arid, arburst;
    wire [7:0] arlen;
    wire [2:0] arsize;
    wire [127:0] m_data;
    axi_read_engine dut(.*);
    always #2 clk=~clk;

    integer fd, cycle=0, addresses=0, outputs=0;
    string filename;
    reg ar_held=0;
    reg [46:0] offer;
    wire take_cmd=cmd_valid && cmd_ready;
    wire take_ar=arvalid && arready;
    wire take_r=rvalid && rready;
    // Write pre-NBA values only. Zero padding on inactive payloads is intentional.
    always @(posedge clk) begin
        cycle=cycle+1;
        if (cycle>500) $fatal(1,"watchdog");
        if (!rst_n) ar_held=0;
        else begin
            if (protocol_fault!==1'b0 || (^{take_cmd,take_ar,take_r,m_valid,m_ready})===1'bx)
                $fatal(1,"fault or unknown control cycle=%0d",cycle);
            if (ar_held && (!arvalid || {araddr,arid,arlen,arsize,arburst}!==offer))
                $fatal(1,"AR changed during stall");
            ar_held=arvalid && !arready;
            offer={araddr,arid,arlen,arsize,arburst};
            if (take_ar) begin
                if (arsize!==4 || arburst!==1) $fatal(1,"AR attributes");
                addresses=addresses+1;
            end
            if (m_valid && m_ready) outputs=outputs+1;
        end
        $fdisplay(fd,"%0d %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
            cycle,rst_n,take_cmd,take_cmd?cmd_addr:32'b0,take_cmd?cmd_len:8'b0,
            take_ar,take_ar?arid:2'b0,take_ar?araddr:32'b0,take_ar?arlen:8'b0,
            take_r,rid,rdata,rresp,rlast,rst_n && m_valid,m_ready,
            (rst_n && m_valid)?m_data:128'b0,(rst_n && m_valid)?m_err:1'b0,(rst_n && m_valid)?m_last:1'b0);
    end

    task automatic command(input integer posn, input integer length);
        begin
            cmd_valid=1; cmd_addr=32'h1000+posn*256; cmd_len=length-1;
            @(posedge clk); while (!cmd_ready) @(posedge clk);
            @(negedge clk); cmd_valid=0;
        end
    endtask

    task automatic respond(input integer group_id, id, beat, input reg last,
                             input reg [1:0] status);
        reg [31:0] address;
        begin
            address=32'h1000+((group_id*4+id)*256)+(beat*16);
            rid=id; rvalid=1; rlast=last; rresp=status;
            rdata={4{address}};
            @(posedge clk); while (!rready) @(posedge clk);
            @(negedge clk); rvalid=0;
        end
    endtask

    task automatic batch(input integer n);
        begin
            arready=0; m_ready=0;
            command(4*n,2); command(4*n+1,1);
            arready=1;
            command(4*n+2,3); command(4*n+3,2);
            while (addresses<5+4*n) @(negedge clk);
            respond(n,3,0,0,0);
            respond(n,2,0,0,0);
            respond(n,3,1,1,0);
            respond(n,1,0,1,n==1 ? 3 : 0);
            respond(n,2,1,0,0);
            respond(n,2,2,1,0);
            respond(n,0,0,0,n==0 ? 2 : 0);
            m_ready=(n==1);
            respond(n,0,1,1,0);
            repeat(2) @(negedge clk);
            m_ready=1;
            while (outputs<8*(n+1)) @(negedge clk);
        end
    endtask

    initial begin
        if (!$value$plusargs("OUT=%s",filename)) filename="build/dv.trace";
        fd=$fopen(filename,"w");
        if (!fd) $fatal(1,"trace open");
        repeat(3) @(negedge clk); rst_n=1; arready=1;
        command(16,3);
        while (addresses<1) @(negedge clk);
        // Coordinated reset cancels the outstanding read, including the responder.
        rst_n=0;
        repeat(2) @(negedge clk); rst_n=1;
        batch(0); batch(1);
        repeat(4) @(negedge clk);
        if (addresses!=9 || outputs!=16) $fatal(1,"counts");
        $fclose(fd);
        $display("TRACE_CAPTURE rows=%0d ar=%0d out=%0d",cycle,addresses,outputs);
        $finish;
    end
endmodule
`default_nettype wire
