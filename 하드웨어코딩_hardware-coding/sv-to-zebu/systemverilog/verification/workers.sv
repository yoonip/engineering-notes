`timescale 1ns/1ps
`default_nettype none
module tb_workers;
  typedef struct packed {
    bit [7:0] ticket;
    bit [7:0] value;
  } token_t;
  mailbox #(token_t) inbox=new(1);
  bit blocked=0;
  int delivered=0;
  initial #200 $fatal(1,"deadlock");
  initial begin
    fork
      begin : producer
        token_t msg;
        for (int i=1; i<=3; i++) begin
          msg.ticket=i[7:0];
          msg.value=$unsigned(8'(3*i));
          if (inbox.try_put(msg)==0) begin
            blocked=1;
            inbox.put(msg);
          end
        end
      end
      begin : consumer
        token_t msg;
        repeat (3) begin
          #5;
          inbox.get(msg);
          delivered++;
          if (msg.ticket!=delivered[7:0] || msg.value!=$unsigned(8'(delivered*3)))
            $fatal(1,"bad ticket or value");
        end
      end
    join
    if (!blocked || delivered!=3 || inbox.num()!=0 || $time!=15) $fatal(1,"flow");
    $display("PASS workers delivered=3 elapsed=15");
    $finish;
  end
endmodule
`default_nettype wire
