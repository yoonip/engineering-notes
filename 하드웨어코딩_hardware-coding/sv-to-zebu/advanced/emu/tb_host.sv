`timescale 1ns/1ps
`default_nettype none
module tb_host #(parameter integer INJECT=0);
    logic clk=0,out_clk=0,arst_n=0,start=0;
    always #2 clk=~clk;
    always #2.5 out_clk=~out_clk;
    wire done,failed,protocol_fault;
    wire [10:0] seen,first_bad;
    wire [6:0] bursts;
    wire [31:0] signature;
    probe #(.INJECT(INJECT)) hw(.*);
`ifdef CHECK_INTERNAL_X
    // Simulation only. Do not route these hierarchical nets across the partition.
    always @(posedge out_clk) if (arst_n && hw.orst_n) begin
        if ($isunknown(hw.out_valid)) $fatal(1,"unknown output control");
        if (hw.out_valid && (^ {hw.out_data,hw.out_last,hw.out_err} === 1'bx))
            $fatal(1,"unknown output payload");
    end
`endif
    initial begin
        repeat(6) @(negedge clk); arst_n=1;
        repeat(8) @(negedge clk); start=1;
        wait(done===1);
        repeat(16) @(negedge out_clk);
        $display("PROBE count=%0d bursts=%0d failed=%0d first_bad=%0d sig=%08x fault=%0d",
                 seen,bursts,failed,first_bad,signature,protocol_fault);
        if (seen!==1024 || bursts!==65 || failed!==0 || first_bad!==2047 ||
            protocol_fault!==0) $fatal(1,"probe failed");
        $finish;
    end
    initial begin repeat (50000) @(posedge clk); $fatal(1,"probe timeout"); end
endmodule
`default_nettype wire
