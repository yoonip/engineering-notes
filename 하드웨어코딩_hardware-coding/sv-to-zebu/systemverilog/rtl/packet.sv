`timescale 1ns/1ps
`default_nettype none
package packet_types;
  typedef struct packed {
    logic [2:0] opcode;
    logic       last;
    logic [3:0] tag;
    logic [7:0] data;
  } packet_t;
endpackage

module tb_packet;
  import packet_types::*;
  packet_t slots [0:2];
  packet_t p;
  logic [15:0] raw;
  integer j;
  initial begin
    if ($bits(packet_t)!=16 || $size(slots)!=3) $fatal(1,"bad type");
    slots[0]=16'hb281; slots[1]=16'h0255; slots[2]=16'hffff;
    p=slots[0];
    if (p.opcode!==5 || !p.last || p.tag!==2 || p.data!==8'h81)
      $fatal(1,"header decode");
    p.tag=4'h9;
    raw=p;
    if (raw!==16'hb981 || slots[0]!==packet_t'(16'hb281)) $fatal(1,"value copy");
    for (j=0; j<3; j++) begin
      p=slots[j];
      $display("slot=%0d op=%0d end=%b tag=%h data=%h",j,p.opcode,p.last,p.tag,p.data);
    end
    $display("PASS packet bits=16 slots=3");
    $finish;
  end
endmodule
`default_nettype wire
