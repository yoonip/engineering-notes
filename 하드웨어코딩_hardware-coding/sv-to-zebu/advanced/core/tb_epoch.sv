`timescale 1ns/1ps
`default_nettype none
// Demonstrate a *system* error: an isolated reset while the fabric retains data.
// ID, LAST and RESP are perfectly plausible after ID reuse.
module tb_epoch;
    logic clk=0,out_clk=0,arst_n=0;
    always #2 clk=~clk;
    always #2.5 out_clk=~out_clk;
    logic req_valid=0;
    logic [31:0] req_addr=0;
    wire [15:0] req_beats=1;
    wire req_ready,rejected,protocol_fault;
    wire [31:0] araddr;
    wire [1:0] arid,arburst;
    wire [2:0] arsize;
    wire [7:0] arlen;
    wire arvalid,rready;
    logic arready=1,rvalid=0,rlast=1;
    logic [1:0] rid=0,rresp=0;
    logic [127:0] rdata=0;
    wire out_valid,out_last,out_err;
    wire out_ready=1;
    wire [127:0] out_data;
    read_path dut(.*);
    task automatic issue(input logic [31:0] addr);
        @(negedge clk); req_addr=addr; req_valid=1;
        do @(posedge clk); while(!req_ready);
        @(negedge clk); req_valid=0;
        do @(posedge clk); while(!arvalid);
        if (arid!==0 || arlen!==0 || araddr!==addr) $fatal(1,"setup");
    endtask
    bit stale;
    initial begin
        stale=$test$plusargs("STALE");
        #11; arst_n=1;
        issue(32'h1000);
        @(negedge clk); arst_n=0;  // old request in flight
        repeat(4) @(negedge clk); arst_n=1;
        issue(32'h2000);
        @(negedge clk); rdata=stale ? 128'h1000 : 128'h2000;
        rvalid=1;
        @(posedge clk); if (rready!==1) $fatal(1,"no R transfer");
        @(negedge clk); rvalid=0;
        do @(posedge out_clk); while(out_valid!==1);
        if (protocol_fault!==0 || rejected!==0 || out_err!==0 || out_last!==1)
            $fatal(1,"unexpected sideband");
        if (out_data!==128'h2000)
            $fatal(1,"STALE_DATA id=0 expected=2000 got=%04h fault=0",out_data[15:0]);
        $display("PASS EPOCH after fabric cancellation");
        $finish;
    end
    initial begin #2000; $fatal(1,"timeout"); end
endmodule
`default_nettype wire
