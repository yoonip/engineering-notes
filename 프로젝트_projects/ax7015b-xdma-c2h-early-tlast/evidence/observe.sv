// Optional Icarus observer. Compile as an additional top beside minimal_tx.
// Only testbench I/O at the module boundary is recorded.
`timescale 1ps/1ps
module observe;
  initial begin
    $dumpfile("stock_io.vcd");
    $dumpvars(0, minimal_tx.clk, minimal_tx.rst, minimal_tx.test_id,
              minimal_tx.src, minimal_tx.src_k, minimal_tx.src_v,
              minimal_tx.accept, minimal_tx.src_last, minimal_tx.side,
              minimal_tx.out_v, minimal_tx.tx, minimal_tx.valid_bytes,
              minimal_tx.eop);
  end
endmodule

// Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
