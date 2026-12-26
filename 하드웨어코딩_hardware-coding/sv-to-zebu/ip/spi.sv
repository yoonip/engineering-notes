`timescale 1ns/1ps
`default_nettype none
// Controller only, mode 0, MSB first, eight bits. HALF >= 1.
module spi #(parameter integer HALF=3)(
    input wire clk,rst_n,start,miso,
    input wire [7:0] data_tx,
    output logic cs_n,sclk,mosi,busy,done,
    output logic [7:0] data_rx
);
    localparam integer CW=HALF>1?$clog2(HALF):1;
    logic [CW-1:0] wait_count;
    logic [7:0] txq,rxq;
    logic [2:0] idx;
    logic finishing;

    always_ff @(posedge clk) begin
        if (!rst_n) begin
            cs_n<=1; sclk<=0; mosi<=0; busy<=0; done<=0;
            data_rx<=0; txq<=0; rxq<=0; idx<=0; wait_count<=0; finishing<=0;
        end else begin
            done<=0;
            if (!busy) begin
                if (start) begin
                    busy<=1; cs_n<=0;
                    txq<=data_tx;
                    mosi<=data_tx[7];
                    idx<=7;
                    wait_count<=HALF-1;
                end
            end else if(wait_count!=0) wait_count<=wait_count-1'b1;
            else begin
                wait_count<=HALF-1;
                if (finishing) begin
                    cs_n<=1; busy<=0; done<=1;
                    data_rx<=rxq;
                    finishing<=0;
                end else if (!sclk) begin
                    sclk<=1;
                    rxq[idx]<=miso;
                end else begin
                    sclk<=0;
                    if(idx==0) finishing<=1;
                    else begin
                        idx<=idx-1'b1;
                        mosi<=txq[idx-1'b1];
                    end
                end
            end
        end
    end
endmodule
`default_nettype wire
