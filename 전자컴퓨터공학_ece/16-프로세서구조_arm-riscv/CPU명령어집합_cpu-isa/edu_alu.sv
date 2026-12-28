// Educational combinational ALU. C is no-borrow on SUB; logic clears C/V.
module edu_alu #(parameter int W=8)(
    input logic [W-1:0] a,b,
    input logic [2:0] op,
    output logic [W-1:0] result,
    output logic n,z,c,v,valid
);
    logic [W:0] carry;
    logic [W-1:0] rhs, sum;
    always_comb begin
        rhs = (op==3'd1) ? ~b : b;
        carry = '0;
        carry[0] = (op==3'd1);
        sum = '0;
        for (int i=0;i<W;i++) begin
            sum[i] = a[i]^rhs[i]^carry[i];
            carry[i+1] = (a[i]&rhs[i])|(a[i]&carry[i])|(rhs[i]&carry[i]);
        end
        valid=1'b1; c=1'b0; v=1'b0;
        case (op)
            3'd0,3'd1: begin result=sum; c=carry[W]; v=carry[W]^carry[W-1]; end
            3'd2: result=a&b;
            3'd3: result=a|b;
            3'd4: result=a^b;
            default: begin result='0; valid=1'b0; end
        endcase
        n=result[W-1]; z=(result=='0);
    end
endmodule
