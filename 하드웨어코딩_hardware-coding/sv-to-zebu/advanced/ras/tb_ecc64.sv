`timescale 1ns/1ps
`default_nettype none
module tb_ecc64;
    logic [135:0] vectors [0:67];
    logic [63:0] data;
    logic [71:0] golden, mask;
    wire [71:0] word, corrected;
    wire [6:0] syndrome;
    wire ce,ue;
    wire [63:0] received;
    ecc64_encode enc(.data(data),.word(word));
    ecc64_decode dec(.word(word ^ mask),.corrected(corrected),.syndrome(syndrome),
                     .ce(ce),.ue(ue),.data(received));

    integer n,i,j,singles=0,doubles=0;
    function automatic [6:0] column(input integer bit_index);
        column = (bit_index==71) ? 7'd0 : bit_index[6:0] + 7'd1;
    endfunction

    initial begin
        $readmemh("build/ecc_vectors.hex",vectors);
        for(n=0; n<68; n=n+1) begin
            {data,golden}=vectors[n];
            mask=0; #1;
            if((^vectors[n])===1'bx || word!==golden || received!==data ||
               corrected!==golden || {syndrome,ce,ue}!==9'b0)
                $fatal(1,"clean or golden mismatch vector=%0d",n);
            // Sweep all physical positions including all eight check bits.
            if(n<4) begin
                for(i=0; i<72; i=i+1) begin
                    mask=72'b1<<i; #1;
                    if({ce,ue}!==2'b10 || syndrome!==column(i) ||
                        corrected!==golden || received!==data)
                        $fatal(1,"single n=%0d i=%0d",n,i);
                    singles=singles+1;
                    for(j=i+1; j<72; j=j+1) begin
                        mask=(72'b1<<i)|(72'b1<<j); #1;
                        if({ce,ue}!==2'b01 || syndrome!==(column(i)^column(j)) ||
                            corrected!==(golden^mask) || received!==64'b0)
                            $fatal(1,"double n=%0d i=%0d j=%0d",n,i,j);
                        doubles=doubles+1;
                    end
                end
            end
        end
        // Positions 1, 2, 3 XOR to zero. A triple mimics overall parity damage.
        data=0; mask=72'h7; #1;
        if({syndrome,ce,ue}!==9'd2 || received!==64'd1 ||
           corrected!==72'h800000000000000007)
            $fatal(1,"expected triple miscorrection");
        mask=72'h800000000000000007; #1;
        if({syndrome,ce,ue}!==9'b0 || received!==64'd1 || corrected!==mask)
            $fatal(1,"expected silent four-bit alias");
        // Columns 1, 8, 64 produce syndrome 73, outside the implemented word.
        mask=(72'b1<<63)|(72'b1<<7)|72'b1; #1;
        if({ce,ue}!==2'b01 || syndrome!==73 || received!==64'd0)
            $fatal(1,"unused column must not wrap");
        if(singles!=288 || doubles!=10224) $fatal(1,"incomplete sweep");
        $display("PASS ECC64 golden=68 single=%0d double=%0d triple_miscorrect=1 silent_four=1 unused=1",
                 singles,doubles);
        $finish;
    end
endmodule
`default_nettype wire
