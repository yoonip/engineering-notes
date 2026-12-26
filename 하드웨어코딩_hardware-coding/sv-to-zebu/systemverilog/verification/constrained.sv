`timescale 1ns/1ps
`default_nettype none
module tb_constrained;
  class burst;
    rand bit [7:0] addr;
    rand bit [3:0] words;
    constraint legal {
      addr[1:0]==0;
      words inside {1,2,4,8};
      int'(addr)+4*int'(words)<=256;
    }
  endclass
  covergroup sizes with function sample(bit [3:0] length);
    option.per_instance=1;
    n: coverpoint length {
      bins legal[] = {1,2,4,8};
    }
  endgroup
  initial begin
    burst req;
    sizes cg;
    bit [3:0] seen;
    int remaining;
    req=new(); cg=new(); seen=0;
    for (int i=0; i<32; i++) begin
      if (i<4) begin
        if (req.randomize() with { words == (1 << local::i); } == 0)
          $fatal(1,"forced length failed");
      end else if (req.randomize()==0) $fatal(1,"randomize failed");
      remaining=(256-int'(req.addr))/4;
      if (req.addr%4!=0 || int'(req.words)>remaining) $fatal(1,"boundary");
      case (req.words)
        1: seen[0]=1;
        2: seen[1]=1;
        4: seen[2]=1;
        8: seen[3]=1;
        default: $fatal(1,"bad length");
      endcase
      cg.sample(req.words);
      $display("request=%0d addr=%0d words=%0d",i,req.addr,req.words);
    end
    if (seen!=4'hf) $fatal(1,"coverage gap");
    $display("PASS constrained count=32 seen=%b sizes=%0.1f%%",seen,cg.get_inst_coverage());
    $finish;
  end
endmodule
`default_nettype wire
