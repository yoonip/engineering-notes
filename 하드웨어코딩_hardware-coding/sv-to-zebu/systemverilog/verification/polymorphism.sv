`timescale 1ns/1ps
`default_nettype none
module tb_polymorphism;
  typedef bit [7:0] octet_t;
  virtual class transform;
    pure virtual function octet_t apply(octet_t value);
  endclass
  class invert extends transform;
    virtual function octet_t apply(octet_t value);
      return ~value;
    endfunction
  endclass
  class rotate_left extends transform;
    virtual function octet_t apply(octet_t value);
      return {value[6:0],value[7]};
    endfunction
  endclass
  initial begin
    invert inv;
    rotate_left rot;
    transform stages[0:1];
    octet_t value;
    inv=new(); rot=new();
    stages[0]=inv; stages[1]=rot;
    value=8'h81;
    foreach (stages[i]) begin
      value=stages[i].apply(value);
      $display("after stage %0d: %02h",i,value);
    end
    if (value!=8'hfc) $fatal(1,"bad transformation");
    $display("PASS polymorphism value=%02h",value);
    $finish;
  end
endmodule
`default_nettype wire
