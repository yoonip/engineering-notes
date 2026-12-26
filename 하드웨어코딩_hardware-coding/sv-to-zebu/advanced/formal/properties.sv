`default_nettype none
module split_contract(input wire [31:0] addr,input wire [15:0] beats);
  wire legal;
  wire [4:0] chunk;
  burst_size dut(.*);
  // Independent model uses byte endpoints, exclusive upper address and byte pages.
  wire [32:0] upper={1'b0,addr}+{13'd0,beats,4'd0};
  wire [32:0] next_addr={1'b0,addr}+{24'd0,chunk,4'd0};
  wire [32:0] final_byte=next_addr-1;
  wire eligible=addr[3:0]==0 && beats!=0 && upper<=33'h1_0000_0000;
  always @* begin
    assert(legal==eligible);
    if (eligible) begin
      assert(chunk>0 && chunk<=16);
      assert(next_addr<=upper);
      assert(final_byte[32:12]=={1'b0,addr[31:12]});
      assert(next_addr==upper || chunk==16 || next_addr[11:0]==0);
    end
  end
endmodule

module sequence_contract(
  input wire clk, rst_n, req_valid, cmd_ready,
  input wire [31:0] req_addr, input wire [15:0] req_beats
);
  wire req_ready,cmd_valid,rejected;
  wire [31:0] cmd_addr;
  wire [7:0] cmd_len;
  burst_plan dut(.*);
  reg seen=0;
  reg held;
  reg [39:0] prev;
  reg bad;
  wire [32:0] upper={1'b0,req_addr}+{13'd0,req_beats,4'd0};
  always @(posedge clk) begin
    seen<=rst_n;
    held<=cmd_valid && !cmd_ready;
    prev<={cmd_addr,cmd_len};
    bad<=req_valid && req_ready &&
         (req_addr[3:0]!=0 || req_beats==0 || upper>33'h1_0000_0000);
    if (rst_n && seen) begin
      if (held) assert(cmd_valid && {cmd_addr,cmd_len}==prev);
      assert(rejected==bad);
      assert(!rejected || !cmd_valid);
      assert(!(cmd_valid && req_ready));
    end
  end
endmodule
`default_nettype wire
