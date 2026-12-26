`timescale 1ns/1ps
`default_nettype none
module tb_parallel;
  logic [7:0] result [0:2];
  function automatic [7:0] swap_halves(input logic [7:0] val);
    swap_halves={val[3:0],val[7:4]};
  endfunction
  task automatic worker(input integer id,delay_ns, input logic [7:0] value);
    logic [7:0] local_copy;
    begin
      local_copy=swap_halves(value);
      #(delay_ns);
      result[id]=local_copy;
      $display("done id=%0d at=%0d ns",id,$time);
    end
  endtask
  initial #50 $fatal(1,"timeout");
  initial begin
    fork
      worker(0,9,8'h2b);
      worker(1,3,8'h90);
      worker(2,5,8'hfe);
    join
    if ($time!=9 || {result[0],result[1],result[2]}!==24'hb209ef)
      $fatal(1,"local storage or concurrency failure");
    $display("PASS parallel workers=3 elapsed=9");
    $finish;
  end
endmodule
`default_nettype wire
