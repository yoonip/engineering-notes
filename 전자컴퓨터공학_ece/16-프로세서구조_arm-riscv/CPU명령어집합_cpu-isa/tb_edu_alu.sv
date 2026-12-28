// Proposed exhaustive W=8 RTL testbench; not simulated in this revision.
module tb_edu_alu;
    logic [7:0] a,b,result;
    logic [2:0] op;
    logic n,z,c,v,valid;
    edu_alu #(.W(8)) dut(.*);
    int sa,sb,sval,wide,want_r;
    bit want_c,want_v;
    initial begin
        for(int o=0;o<5;o++) for(int i=0;i<256;i++) for(int j=0;j<256;j++) begin
            a=i[7:0]; b=j[7:0]; op=o[2:0];
            sa=i>=128?i-256:i; sb=j>=128?j-256:j;
            want_c=0; want_v=0;
            case(o)
                0: begin wide=i+j; sval=sa+sb; want_c=wide>=256; want_v=sval< -128||sval>127; want_r=wide&255; end
                1: begin wide=i-j; sval=sa-sb; want_c=i>=j; want_v=sval< -128||sval>127; want_r=wide&255; end
                2: want_r=i&j;
                3: want_r=i|j;
                4: want_r=i^j;
                default: want_r=0;
            endcase
            #1;
            if(!valid || result!==want_r[7:0] || n!==(want_r>=128) ||
               z!==(want_r==0) || c!==want_c || v!==want_v)
                $fatal(1,"mismatch op=%0d a=%0d b=%0d",o,i,j);
        end
        op=3'd7; #1; if(valid!==1'b0) $fatal(1,"invalid op");
        $display("PASS RTL 327680 valid ALU vectors and invalid op");
        $finish;
    end
endmodule
