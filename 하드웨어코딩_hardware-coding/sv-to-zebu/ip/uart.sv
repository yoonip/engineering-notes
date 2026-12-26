`timescale 1ns/1ps
`default_nettype none
// UART 8N1. CLKS is the number of system clocks per bit (even integer >= 8).
module uart_tx #(parameter integer CLKS=16)(
    input wire clk, rst_n, send,
    input wire [7:0] tx_byte,
    output wire tx, busy
);
    logic [9:0] shift;
    logic [3:0] left;
    logic [$clog2(CLKS)-1:0] ticks;
    assign tx = shift[0];
    assign busy = left!=0;
    always_ff @(posedge clk) begin
        if (!rst_n) begin shift<='1; left<=0; ticks<=0; end
        else if (!busy) begin
            if(send) begin
                shift<={1'b1,tx_byte,1'b0};
                left<=10;
                ticks<=CLKS-1;
            end
        end else if (ticks!=0) ticks<=ticks-1'b1;
        else begin
            shift<={1'b1,shift[9:1]};
            left<=left-1'b1;
            ticks<=CLKS-1;
        end
    end
endmodule

module uart_rx #(parameter integer CLKS=16)(
    input wire clk, rst_n, rx,
    output logic [7:0] rx_byte,
    output logic valid, frame_error
);
    logic meta, line;
    always_ff @(posedge clk) begin
        if (!rst_n) begin meta<=1; line<=1; end
        else begin meta<=rx; line<=meta; end
    end

    typedef enum logic [1:0] {IDLE, START, DATA, STOP} state_t;
    state_t state;
    logic [2:0] index;
    logic [7:0] payload;
    logic [$clog2(CLKS)-1:0] ticks;
    always_ff @(posedge clk) begin
        if(!rst_n) begin
            state<=IDLE; ticks<=0; index<=0; payload<=0;
            valid<=0; frame_error<=0; rx_byte<=0;
        end else begin
            valid<=0;
            frame_error<=0;
            case(state)
                IDLE: if(!line) begin state<=START; ticks<=CLKS/2-1; end
                START: if(ticks!=0) ticks<=ticks-1'b1;
                       else if(line) state<=IDLE;
                       else begin state<=DATA; ticks<=CLKS-1; index<=0; end
                DATA: if(ticks!=0) ticks<=ticks-1'b1;
                      else begin
                          payload[index]<=line;
                          ticks<=CLKS-1;
                          if(index==7) state<=STOP;
                          else index<=index+1'b1;
                      end
                STOP: if(ticks!=0) ticks<=ticks-1'b1;
                      else begin
                          if(line) begin rx_byte<=payload; valid<=1; end
                          else frame_error<=1;
                          state<=IDLE;
                      end
            endcase
        end
    end
endmodule
`default_nettype wire
