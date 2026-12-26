`timescale 1ns/1ps
`default_nettype none
module tb_axi_faults;
    logic clk=0, rst_n=0;
    logic cmd_valid=0, arready=0, rvalid=0, rlast=0, m_ready=0;
    wire cmd_ready, arvalid, rready, m_valid, m_last, m_err, protocol_fault;
    logic [31:0] cmd_addr=0;
    logic [7:0] cmd_len=0;
    wire [31:0] araddr;
    wire [1:0] arid, arburst;
    wire [7:0] arlen;
    wire [2:0] arsize;
    logic [1:0] rid=0, rresp=0;
    logic [127:0] rdata=0;
    wire [127:0] m_data;
    integer passes=0;
    axi_read_engine dut(.*);
    always #2 clk=~clk;
    initial begin repeat(300) @(posedge clk); $fatal(1,"negative timeout"); end

    // Tasks set up at falling edges, inspect settled values one half-cycle later.
    task automatic restart;
        begin
            rst_n=0; cmd_valid=0; arready=0; rvalid=0; m_ready=0;
            repeat(2) @(negedge clk);
            if({arvalid,m_valid,protocol_fault}!==3'b000) $fatal(1,"reset failure");
            rst_n=1;
            @(negedge clk);
            if({cmd_ready,rready}!==2'b11) $fatal(1,"reset release failure");
        end
    endtask
    task automatic offer(input logic [31:0] addr,input logic [7:0] len);
        begin
            if(cmd_ready!==1) $fatal(1,"command denied");
            cmd_addr=addr; cmd_len=len; cmd_valid=1;
            @(negedge clk); cmd_valid=0;
        end
    endtask
    task automatic first(input logic [7:0] len);
        begin
            offer(32'h1000,len);
            if({arvalid,arid,araddr,arlen}!=={1'b1,2'b0,32'h1000,len})
                $fatal(1,"first address failure");
            arready=1;
            @(negedge clk); arready=0;
        end
    endtask
    task automatic beat(input logic [1:0] id, input bit last,input logic [1:0] status);
        begin
            if(rready!==1) $fatal(1,"unexpected backpressure");
            rid=id; rlast=last; rvalid=1; rdata=128'hcafe; rresp=status;
            @(negedge clk); rvalid=0;
        end
    endtask
    task automatic stopped;
        begin
            repeat(3) begin
                if({protocol_fault,cmd_ready,rready}!==3'b100)
                    $fatal(1,"fault not latched case=%0d",passes);
                @(negedge clk);
            end
            passes=passes+1;
        end
    endtask

    initial begin
        @(negedge clk);
        restart(); offer(32'h1,0); stopped();        // unaligned
        restart(); offer(32'h0,16); stopped();       // too long
        restart(); offer(32'hff0,1); stopped();      // crosses 4 KiB
        restart(); beat(2,1,0); stopped();           // unknown ID
        restart(); first(1); beat(0,1,0); stopped(); // early last
        restart(); first(0); beat(0,0,0); stopped(); // missing last
        restart(); first(0); beat(0,1,1); stopped(); // EXOKAY
        restart(); offer(32'hff0,0);                 // legal last beat on page
        if(!arvalid || protocol_fault) $fatal(1,"legal boundary rejected");
        beat(0,1,0); stopped();                      // before AR handshake
        if(arvalid!==1 || araddr!==32'hff0) $fatal(1,"AR withdrawn on fault");
        restart(); first(0); beat(0,1,0);            // m stalled
        offer(32'h2000,2);                           // AR stalled
        beat(0,1,0);                                 // duplicate final response
        if(protocol_fault!==1) $fatal(1,"duplicate accepted");
        repeat(3) begin
            if({m_valid,m_last,m_err,m_data}!=={3'b110,128'hcafe} ||
               {arvalid,arid,araddr,arlen}!=={1'b1,2'd1,32'h2000,8'd2})
                $fatal(1,"stalled offer disturbed");
            @(negedge clk);
        end
        arready=1; m_ready=1;
        @(negedge clk);
        if({m_valid,arvalid}!==2'b00) $fatal(1,"post-fault duplicate offer");
        stopped();
        restart(); first(0); beat(0,1,3);
        if({m_valid,m_last,m_err,protocol_fault}!==4'b1110)
            $fatal(1,"legal DECERR misclassified");
        m_ready=1;
        @(negedge clk);
        if(m_valid!==0 || passes!=9) $fatal(1,"recovery failure");
        $display("PASS AXI_FAULTS quarantined=%0d held=AR+M recovery=DECERR",passes);
        $finish;
    end
endmodule
`default_nettype wire
