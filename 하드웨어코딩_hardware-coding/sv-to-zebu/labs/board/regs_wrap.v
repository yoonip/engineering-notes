`timescale 1ns/1ps
module regs_wrap (
    input  wire        s_axi_aclk, s_axi_aresetn,
    input  wire [11:0] s_axi_awaddr, s_axi_araddr,
    input  wire [2:0]  s_axi_awprot, s_axi_arprot,
    input  wire        s_axi_awvalid, s_axi_wvalid, s_axi_arvalid,
    output wire        s_axi_awready, s_axi_wready, s_axi_arready,
    input  wire [31:0] s_axi_wdata,
    input  wire [3:0]  s_axi_wstrb,
    output wire [1:0]  s_axi_bresp, s_axi_rresp,
    output wire        s_axi_bvalid, s_axi_rvalid,
    input  wire        s_axi_bready, s_axi_rready,
    output wire [31:0] s_axi_rdata
);
    axi_lite_regs u_regs (
        .aclk(s_axi_aclk), .aresetn(s_axi_aresetn),
        .awaddr({20'd0, s_axi_awaddr}), .awprot(s_axi_awprot),
        .awvalid(s_axi_awvalid), .awready(s_axi_awready),
        .wdata(s_axi_wdata), .wstrb(s_axi_wstrb),
        .wvalid(s_axi_wvalid), .wready(s_axi_wready),
        .bresp(s_axi_bresp), .bvalid(s_axi_bvalid), .bready(s_axi_bready),
        .araddr({20'd0, s_axi_araddr}), .arprot(s_axi_arprot),
        .arvalid(s_axi_arvalid), .arready(s_axi_arready),
        .rdata(s_axi_rdata), .rresp(s_axi_rresp),
        .rvalid(s_axi_rvalid), .rready(s_axi_rready)
    );
endmodule
