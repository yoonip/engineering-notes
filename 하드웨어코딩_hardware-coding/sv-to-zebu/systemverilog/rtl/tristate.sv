`timescale 1ns/1ps
`default_nettype none
module tb_tristate;
  logic oe_a,oe_b;
  logic [3:0] a,b;
  tri [3:0] bus;
  assign bus=oe_a ? a : 4'hz;
  assign bus=oe_b ? b : 4'hz;
  task automatic drive(input logic [1:0] enables,
                       input logic [3:0] value, want);
    begin
      {oe_a,oe_b}=enables;
      b=value;
      #1;
      if (bus!==want) $fatal(1,"en=%b got=%b expected=%b",enables,bus,want);
      $display("en=%b a=%b b=%b bus=%b",enables,a,b,bus);
    end
  endtask
  initial begin
    a=4'b1010;
    drive(2'b00,4'h0,4'bzzzz);
    drive(2'b10,4'h0,4'hA);
    drive(2'b01,4'h3,4'h3);
    drive(2'b11,4'hA,4'hA);
    drive(2'b11,4'h6,4'bxx10);
    if ((bus == 4'b1010) !== 1'bx) $fatal(1,"expected ambiguous equality");
    $display("PASS tristate cases=5");
    $finish;
  end
endmodule
`default_nettype wire
