`timescale 1ns/1ps
`default_nettype none
module lane_pack(input wire [31:0] word, input wire [3:0] valid,
                 output logic [31:0] compact, output logic [2:0] used);
  integer k;
  always_comb begin
    compact = '0;
    used = 0;
    for (k=0; k<4; k++) begin
      if (valid[k]) begin
        compact[int'(used)*8 +: 8] = word[k*8 +: 8];
        used = used + 3'd1;
      end
    end
  end
endmodule

module tb_lanes;
  logic [31:0] word = 32'h4433_2211;
  logic [3:0] valid;
  wire [31:0] compact;
  wire [2:0] used;
  lane_pack dut(.*);
  integer mask,k,n;
  logic [31:0] ref_word;
  initial begin
    for (mask=0; mask<16; mask++) begin
      valid=mask[3:0]; #1;
      n=0; ref_word=0;
      // Independent direction and shift operations for the reference.
      for (k=3; k>=0; k--) if (valid[k]) begin
        ref_word=(ref_word<<8) | ((word>>(k*8)) & 32'hff);
        n++;
      end
      if ({used,compact} !== {n[2:0],ref_word})
        $fatal(1,"mask=%h got=%0d/%h want=%0d/%h",valid,used,compact,n,ref_word);
    end
    $display("PASS lanes masks=16");
    $finish;
  end
endmodule
`default_nettype wire
