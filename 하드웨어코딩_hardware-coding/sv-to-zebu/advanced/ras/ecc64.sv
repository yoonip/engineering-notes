`timescale 1ns/1ps
`default_nettype none

// Positions 1..71 have distinct nonzero columns. Position 72 is overall parity.
// The parity tree for check k covers all positions whose index has bit k set.
module ecc64_checks (
    input  wire [70:0] body,
    output wire [6:0]  checks
);
    function automatic [70:0] check_mask(input integer k);
        integer i;
        begin
            for (i=1; i<=71; i=i+1)
                check_mask[i-1] = i[k];
        end
    endfunction
    genvar k;
    generate
        for (k=0; k<7; k=k+1) begin: check_tree
            localparam [70:0] MASK = check_mask(k);
            assign checks[k] = ^(body & MASK);
        end
    endgenerate
endmodule

module ecc64_encode (
    input  wire [63:0] data,
    output wire [71:0] word
);
    function automatic [70:0] place(input logic [63:0] d);
        integer i,n;
        begin
            place = 0;
            n = 0;
            for (i=1; i<=71; i=i+1) begin
                if ((i & (i-1)) != 0) begin
                    place[i-1] = d[n];
                    n = n+1;
                end
            end
        end
    endfunction
    wire [70:0] base = place(data);
    wire [6:0] p;
    ecc64_checks parity(.body(base),.checks(p));
    // Map all seven checks to their power-of-two positions.
    assign word[70:0] = base | {7'b0,p[6],31'b0,p[5],15'b0,p[4],
                                  7'b0,p[3],3'b0,p[2],1'b0,p[1:0]};
    assign word[71] = ^word[70:0];
endmodule

module ecc64_decode (
    input  wire [71:0] word,
    output wire [6:0]  syndrome,
    output wire        ce, ue,
    output wire [71:0] corrected,
    output wire [63:0] data
);
    ecc64_checks parity(.body(word[70:0]),.checks(syndrome));
    wire odd = ^word;
    // Odd errors with unused columns cannot correspond to a single-bit error.
    assign ce = odd && (syndrome <= 71);
    assign ue = (syndrome > 71) || (!odd && (|syndrome));
    wire [6:0] position = (syndrome == 0) ? 7'd71 : syndrome - 7'd1;
    assign corrected = ce ? (word ^ (72'b1 << position)) : word;

    function automatic [63:0] extract(input logic [70:0] body);
        integer i,n;
        begin
            extract = 0;
            n = 0;
            for (i=1; i<=71; i=i+1) begin
                if ((i & (i-1)) != 0) begin
                    extract[n] = body[i-1];
                    n = n+1;
                end
            end
        end
    endfunction
    // A zero result is still invalid whenever ue is set.
    assign data = ue ? 64'b0 : extract(corrected[70:0]);
endmodule

`default_nettype wire
