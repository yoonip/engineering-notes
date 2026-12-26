`timescale 1ns/1ps
package model_pkg;
  localparam int unsigned N_TRANSFERS = 40;

  class operation;
    rand bit wr;
    rand bit [31:0] addr, data;
    constraint map_hint {
      addr dist {0 := 4, 4 := 4, 8 := 2, 2 := 1, 12 := 1, 32'h8000_0000 := 1};
    }
    function void prepare(input int unsigned index);
      data = '0;
      case (index)
        0: begin wr = 0; addr = 0; end
        1: begin wr = 1; addr = 0; data = 32'h0123_4567; end
        2: begin wr = 1; addr = 4; data = 32'hfeca_2026; end
        3: begin wr = 0; addr = 0; end
        4: begin wr = 0; addr = 4; end
        5: begin wr = 1; addr = 8; data = '1; end
        6: begin wr = 0; addr = 8; end
        7: begin wr = 0; addr = 2; end
        8: begin wr = 1; addr = 12; data = 32'hbad0_0001; end
        9: begin wr = 0; addr = 0; end
        default: if (!this.randomize()) $fatal(1, "Constraint solve failed");
      endcase
    endfunction
  endclass

  class register_model;
    bit [31:0] shadow[2];
    int unsigned count, mismatches;
    bit [3:0] seen;
    bit inject;

    covergroup requests with function sample(bit wr, bit err);
      option.per_instance = 1;
      direction: coverpoint wr { bins rd = {0}; bins wrt = {1}; }
      response: coverpoint err { bins normal = {0}; bins denied = {1}; }
      combinations: cross direction, response;
    endgroup

    function new();
      requests = new();
      inject = $test$plusargs("INJECT");
    endfunction

    function void check(input logic wr, input logic [31:0] addr, data,
                        input logic err, input logic [31:0] actual);
      bit exp_err;
      bit [31:0] exp_data;
      count++;
      if ($isunknown({wr,addr,err}) || (wr && $isunknown(data)) ||
          (!wr && $isunknown(actual))) begin
        mismatches++;
        $display("MODEL_MISMATCH index=%0d unknown input", count-1);
        return;
      end

      exp_err = !(addr inside {0,4,8}) || (wr && addr == 8);
      exp_data = 0;
      if (!exp_err) begin
        if (addr == 8) exp_data = 32'h5349_5001;
        else if (wr) shadow[addr[2]] = data;
        else exp_data = shadow[addr[2]];
      end

      // Optional fault in a LOCAL COPY of the sampled data, never on DUT pins.
      if (inject && !wr && addr == 8) begin
        actual ^= 32'd1;
        inject = 0;
      end
      seen[{wr,err}] = 1'b1;
      requests.sample(wr, err);
      if (err !== exp_err || (!wr && actual !== exp_data)) begin
        mismatches++;
        $display("MODEL_MISMATCH index=%0d wr=%b addr=%08h err=%b/%b data=%08h/%08h",
                 count-1, wr, addr, err, exp_err, actual, exp_data);
      end
    endfunction

    function bit passed();
      $display("MODEL count=%0d mismatches=%0d seen=%04b coverage=%.1f%%",
               count, mismatches, seen, requests.get_inst_coverage());
      return count == N_TRANSFERS && mismatches == 0 && seen == 4'b1111;
    endfunction
  endclass
endpackage
