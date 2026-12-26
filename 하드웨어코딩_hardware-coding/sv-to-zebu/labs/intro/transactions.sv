`timescale 1ns/1ps
module transactions;
  typedef enum logic [1:0] {WRITE, READ, REJECT} operation_t;
  typedef struct packed {
    operation_t op;
    logic [31:0] addr;
    logic [31:0] data;
  } request_t;
  logic [31:0] model [0:1];
  logic [31:0] seen;
  integer log_fd, i, n, errors, directed;
  logic [31:0] seed, rnd;
  request_t tr;
  function automatic logic writable(input logic [31:0] addr);
    writable = (addr == 0 || addr == 4);
  endfunction
  function automatic logic [31:0] next_state(input logic [31:0] value);
    logic [31:0] x;
    begin
      x = value ^ (value << 13);
      x = x ^ (x >> 17);
      next_state = x ^ (x << 5);
    end
  endfunction
  task automatic apply(input request_t req);
    string message;
    begin
      if (req.op == REJECT) begin
        if (writable(req.addr)) $fatal(1,"expected rejection of valid address");
        errors = errors + 1;
      end else begin
        if (!writable(req.addr)) $fatal(1,"invalid word");
        if (req.op == WRITE) model[req.addr[2]] = req.data;
        else begin
          seen = model[req.addr[2]];
          if (seen !== req.data) $fatal(1,"read mismatch");
        end
      end
      message = $sformatf("op=%0d addr=%08h data=%08h",req.op,req.addr,req.data);
      $fdisplay(log_fd,"%s",message);
      n = n + 1;
    end
  endtask
  initial begin
    if (!$value$plusargs("SEED=%d",seed)) seed = 17;
    if (!seed) $fatal(1,"use a nonzero seed");
    rnd = seed;
    log_fd = $fopen("build/transactions.txt","w");
    if (!log_fd) $fatal(1,"build directory missing");
    n = 0; errors = 0; directed = 0;
    foreach (model[k]) model[k] = '0;
    tr.op = READ; tr.addr = 4; tr.data = 0; apply(tr);
    for (i=0; i<12; i=i+1) begin
      rnd = next_state(rnd);
      tr.op = WRITE; tr.addr = rnd[0] ? 4 : 0; tr.data = rnd; apply(tr);
      tr.op = READ; apply(tr);
      directed = directed | (1 << tr.addr[2]);
    end
    tr.op = REJECT; tr.addr = 2; apply(tr);
    tr.addr = 12; apply(tr);
    $fclose(log_fd);
    if (n != 27 || errors != 2 || directed != 3) $fatal(1,"stimulus gap");
    $display("PASS MODEL seed=%0d requests=%0d rejected=%0d",seed,n,errors);
    $finish;
  end
endmodule
