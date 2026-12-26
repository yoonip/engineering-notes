`timescale 1ns/1ps
`default_nettype none
// Optional checker for an SVA simulator. Keep out of synthesis and Icarus runs.
module async_fifo_checks #(parameter integer WIDTH=130, A=3) (
    input wire wclk, rclk, wrst_n, rrst_n, push, pop,
    input wire s_valid, s_ready, m_valid, m_ready,
    input wire [WIDTH-1:0] s_data, m_data,
    input wire [A:0] wbin, rbin, wgray, rgray
);
    a_write: assert property (@(posedge wclk) disable iff (!wrst_n)
        1'b1 |=> wbin == $past(wbin + {{A{1'b0}}, push}));
    a_read: assert property (@(posedge rclk) disable iff (!rrst_n)
        1'b1 |=> rbin == $past(rbin + {{A{1'b0}}, pop}));
    a_w_gray: assert property (@(posedge wclk) disable iff (!wrst_n)
        !$isunknown(wgray) && wgray == (wbin ^ (wbin >> 1)));
    a_r_gray: assert property (@(posedge rclk) disable iff (!rrst_n)
        !$isunknown(rgray) && rgray == (rbin ^ (rbin >> 1)));
    a_w_step: assert property (@(posedge wclk) disable iff (!wrst_n)
        1'b1 |=> $onehot0(wgray ^ $past(wgray)));
    a_r_step: assert property (@(posedge rclk) disable iff (!rrst_n)
        1'b1 |=> $onehot0(rgray ^ $past(rgray)));
    a_source: assert property (@(posedge wclk) disable iff (!wrst_n)
        s_valid && !s_ready |=> s_valid && $stable(s_data));
    a_sink: assert property (@(posedge rclk) disable iff (!rrst_n)
        m_valid && !m_ready |=> m_valid && $stable(m_data));
    c_read_wrap: cover property (@(posedge rclk) disable iff (!rrst_n)
        (pop && (&rbin)) ##1 (rbin == '0));
    c_stall: cover property (@(posedge rclk) disable iff (!rrst_n)
        (m_valid && !m_ready)[*3] ##1 (m_valid && m_ready));
endmodule
bind async_fifo async_fifo_checks #(.WIDTH(WIDTH),.A($clog2(DEPTH))) check_fifo (
    .wclk(wclk), .rclk(rclk), .wrst_n(wrst_n), .rrst_n(rrst_n),
    .push(push), .pop(pop), .s_valid(s_valid), .s_ready(s_ready),
    .m_valid(m_valid), .m_ready(m_ready), .s_data(s_data), .m_data(m_data),
    .wbin(wbin), .rbin(rbin), .wgray(wgray), .rgray(rgray)
);
`default_nettype wire
