`timescale 1ps/1ps
// Standalone formatter test. Supply the unmodified generated module separately.
// Each sample represents the values at one rising edge of a 125 MHz clock.
module tb_stock_rq;
  reg clk = 0, rst = 1;
  always #4000 clk = ~clk;
  reg [63:0] rq_data = 0;
  reg rq_valid = 0, rq_last = 0, tx_ready = 0;
  reg [7:0] byte_en = 0, bus_id = 0;
  reg [4:0] device_id = 0;
  reg [2:0] function_id = 0;
  reg [3:0] seq_in = 0;
  wire [59:0] user_bits = {32'b0, seq_in, 16'b0, byte_en};
  // RQ TKEEP was not probed. Both requests have one valid DW on the last
  // input beat. This inferred strobe is unused by the audited 64-bit path.
  wire [1:0] rq_keep = !rq_valid ? 2'b00 : rq_last ? 2'b01 : 2'b11;
  wire [3:0] rq_ready, tx_user, seq_out;
  wire [63:0] tx_data;
  wire [7:0] tx_keep;
  wire tx_valid, tx_last, seq_valid;
  design_1_xdma_0_0_dma_req #(.C_AXI_DATA_WIDTH(64), .TCQ(1)) dut (
    .clk(clk), .user_reset(rst),
    .cfg_bus_number(bus_id), .cfg_device_number(device_id), .cfg_function_number(function_id),
    .m_axis_rq_tdata(rq_data), .m_axis_rq_tvalid(rq_valid), .m_axis_rq_tready(rq_ready),
    .m_axis_rq_tlast(rq_last), .m_axis_rq_tkeep(rq_keep), .m_axis_rq_tuser(user_bits),
    .s_axis_tx_tdata(tx_data), .s_axis_tx_tvalid(tx_valid), .s_axis_tx_tready(tx_ready),
    .s_axis_tx_tlast(tx_last), .s_axis_tx_tkeep(tx_keep), .s_axis_tx_tuser(tx_user),
    .pcie_rq_seq_num_vld(seq_valid), .pcie_rq_seq_num(seq_out)
  );

  integer fd, case_no, n, row, idx, payload_bytes, rows, sent, inputs, eops, first_difference;
  reg measured_ready, measured_valid, measured_last;
  reg [63:0] expected_data;
  reg [7:0] expected_keep;

  initial begin
    fd = $fopen("stock_vectors.txt", "r");
    if (!fd) $fatal(1,"Cannot open stock_vectors.txt");
    for (case_no=0; case_no<2; case_no=case_no+1) begin
      n = $fscanf(fd, "%d %d", payload_bytes, rows);
      if (n != 2 || payload_bytes != (case_no==0 ? 12 : 4) || rows != (case_no==0 ? 54 : 52))
        $fatal(1,"Unexpected case header");
      sent = 0; inputs = 0; eops = 0; first_difference = -1;
      @(negedge clk);
      rst = 1; rq_valid = 0; rq_last = 0; tx_ready = 0;
      repeat (6) @(posedge clk);
      for (row=0; row<rows; row=row+1) begin
        @(negedge clk);
        n = $fscanf(fd,"%d %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",
                    idx, rq_data, rq_valid, rq_last, byte_en, seq_in, bus_id, device_id,
                    function_id, rst, tx_ready, measured_ready, measured_valid,
                    measured_last, expected_data, expected_keep);
        if (n != 16 || idx != row+384) $fatal(1,"Unexpected vector row %0d",row);
        @(posedge clk);
        // After a divergent handshake the real feedback loop could change.
        // Consume the remaining rows but make no claims about those cycles.
        if (first_difference < 0) begin
          if (rq_ready[0] !== measured_ready || tx_valid !== measured_valid)
            $fatal(1,"R%0d sample %0d READY or VALID mismatch",payload_bytes,idx);
          if (rq_valid && rq_ready[0]) inputs = inputs+1;
          if (tx_valid && !tx_ready && tx_last !== measured_last)
            $fatal(1,"Unexpected stalled TLAST at %0d",idx);
          if (tx_valid && tx_ready) begin
            if (tx_keep !== expected_keep || tx_data[31:0] !== expected_data[31:0] ||
                (expected_keep == 8'hff && tx_data[63:32] !== expected_data[63:32]))
              $fatal(1,"R%0d sample %0d TX data or keep mismatch",payload_bytes,idx);
            if (tx_keep == 8'hff) sent = sent + 8;
            else if (tx_keep == 8'h0f) sent = sent + 4;
            else $fatal(1,"Unexpected byte count");
            if (tx_last) eops = eops+1;
            $display("R%0d TX sample=%0d data=%016h keep=%02h stock_last=%b live_last=%b bytes=%0d",
                     payload_bytes,idx,tx_data,tx_keep,tx_last,measured_last,sent);
            if (tx_last !== measured_last) begin
              if (payload_bytes != 4 || idx != 433 || tx_last !== 1'b1 ||
                  measured_last !== 1'b0 || sent != 16 || !rq_valid || !rq_last ||
                  !rq_ready[0] || inputs != 3 || tx_data !== 64'hfffde0000000007f)
                $fatal(1,"Unexpected divergence at %0d",idx);
              first_difference = idx;
            end
          end
        end
      end
      if (eops != 1 || inputs != (case_no==0 ? 4 : 3))
        $fatal(1,"Wrong accepted RQ count or TX end count");
      if (first_difference < 0) begin
        if (sent != 16 + payload_bytes) $fatal(1,"TX byte count");
        $display("R%0d MATCH expected=%0d observed=%0d",payload_bytes,16+payload_bytes,sent);
      end else begin
        $display("R4 EARLY_LAST_AT_ADDRESS sample=%0d expected=20 observed=%0d",first_difference,sent);
      end
    end
    if (first_difference == 433)
      $display("STOCK_REPLAY_COMPLETE R12=MATCH R4=EARLY_LAST_AT_ADDRESS");
    else
      $display("STOCK_REPLAY_COMPLETE R12=MATCH R4=MATCH");
    $fclose(fd);
    $finish;
  end
  initial begin #2000000; $fatal(1,"Timeout"); end
endmodule

// Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
