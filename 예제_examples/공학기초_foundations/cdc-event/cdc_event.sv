`timescale 1ns/1ps

// Teaching RTL for a single event without a data payload.
module cdc_event (
    input  logic src_clk,
    input  logic src_rst,
    input  logic src_attempt,
    output logic src_ready,
    input  logic dst_clk,
    input  logic dst_rst,
    output logic dst_level_event,
    output logic dst_toggle_event,
    output logic dst_request_event
);
    logic src_level, src_toggle, src_request, dst_ack;
    logic dst_level_prev, dst_toggle_prev;

    // Each register pair keeps its first stage private to the second stage.
    (* ASYNC_REG = "TRUE" *) logic [1:0] dst_level_sync;
    (* ASYNC_REG = "TRUE" *) logic [1:0] dst_toggle_sync;
    (* ASYNC_REG = "TRUE" *) logic [1:0] dst_req_sync;
    (* ASYNC_REG = "TRUE" *) logic [1:0] src_ack_sync;

    assign src_ready = !src_rst && (src_request == src_ack_sync[1]);

    always_ff @(posedge src_clk) begin
        if (src_rst) begin
            src_level <= 1'b0;
            src_toggle <= 1'b0;
            src_request <= 1'b0;
            src_ack_sync <= 2'b00;
        end else begin
            src_level <= src_attempt;  // A one-cycle offer becomes a one-cycle level.
            src_ack_sync <= {src_ack_sync[0], dst_ack};
            if (src_attempt)
                src_toggle <= ~src_toggle;
            if (src_attempt && src_ready)
                src_request <= ~src_request;
        end
    end

    always_ff @(posedge dst_clk) begin
        if (dst_rst) begin
            dst_level_sync <= 2'b00;
            dst_toggle_sync <= 2'b00;
            dst_req_sync <= 2'b00;
            dst_level_prev <= 1'b0;
            dst_toggle_prev <= 1'b0;
            dst_ack <= 1'b0;
            dst_level_event <= 1'b0;
            dst_toggle_event <= 1'b0;
            dst_request_event <= 1'b0;
        end else begin
            dst_level_sync <= {dst_level_sync[0], src_level};
            dst_toggle_sync <= {dst_toggle_sync[0], src_toggle};
            dst_req_sync <= {dst_req_sync[0], src_request};

            dst_level_event <= dst_level_sync[1] & ~dst_level_prev;
            dst_toggle_event <= dst_toggle_sync[1] ^ dst_toggle_prev;
            dst_level_prev <= dst_level_sync[1];
            dst_toggle_prev <= dst_toggle_sync[1];

            // This sink consumes an event immediately and acknowledges that cycle.
            dst_request_event <= (dst_req_sync[1] != dst_ack);
            if (dst_req_sync[1] != dst_ack)
                dst_ack <= dst_req_sync[1];
        end
    end
endmodule
