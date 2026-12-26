`timescale 1ns/1ps
module sv_top;
  import model_pkg::*;
  apb_fixture f();
  mailbox #(operation) fifo = new(2);
  register_model model = new();

  task automatic produce();
    for (int unsigned i = 0; i < N_TRANSFERS; i++) begin
      operation op;
      op = new();
      op.prepare(i);
      fifo.put(op);
    end
  endtask

  task automatic consume();
    operation op;
    repeat (N_TRANSFERS) begin
      fifo.get(op);
      f.bus.transfer(op.wr, op.addr, op.data);
    end
  endtask

  task automatic observe();
    while (model.count < N_TRANSFERS) begin
      @(f.bus.observed);
      if (f.bus.observed.reset_n && f.bus.observed.sel &&
          f.bus.observed.en && f.bus.observed.ready)
        model.check(f.bus.observed.wr, f.bus.observed.addr,
                    f.bus.observed.wdata, f.bus.observed.err, f.bus.observed.rdata);
    end
  endtask

  initial begin
    fork
      produce();
      consume();
      observe();
    join
    repeat (2) @(negedge f.clk);
    if (!model.passed()) $fatal(1, "SV scoreboard failed");
    $display("SV_LAB_PASS");
    $finish;
  end
endmodule
