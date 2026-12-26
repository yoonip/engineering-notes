`timescale 1ns/1ps
`default_nettype none
module tb_reorder;
  typedef bit [3:0] tag_t;
  typedef logic [7:0] data_t;
  data_t pending[tag_t][$];
  int checked=0;
  task automatic issue(tag_t id,data_t expected);
    pending[id].push_back(expected);
  endtask
  task automatic respond(tag_t id,data_t observed);
    data_t expected;
    if (!pending.exists(id)) $fatal(1,"unexpected id=%h",id);
    expected=pending[id].pop_front();
    if (observed!==expected) $fatal(1,"id=%h got=%h expected=%h",id,observed,expected);
    checked++;
    if (pending[id].size()==0) pending.delete(id);
  endtask
  initial begin
    issue(3,8'ha1); issue(2,8'h72); issue(3,8'ha2);
    respond(2,8'h72);
    respond(3,8'ha1);
    respond(3,8'ha2);
    if (pending.num()!=0 || checked!=3) $fatal(1,"incomplete");
    $display("PASS reorder checked=3 pending=0");
    $finish;
  end
endmodule
`default_nettype wire
