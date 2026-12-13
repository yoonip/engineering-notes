// Read-only matrix engine. Addresses here are byte offsets from the first weight.
// The controller must supply complete argument pairs before requesting a product.
// Bit 24 of the result is the sign. Every row has its own five-bit response tag.
`timescale 1ns/1ps
module token7(
    input wire clk, armed, input wire [31:0] cmd,
    output reg [31:0] status=32'ha1000000,
    output reg [31:0] araddr=0, output reg arvalid=0,input wire arready,
    input wire [63:0] data,input wire [1:0] resp,input wire last,valid,
    output wire ready,input wire [5:0] rid);
localparam [2:0] IDLE=0,SEND=1,READ=2,FLUSH=3,STOP=4;
reg [2:0] state=IDLE;
reg [31:0] prev=0;
reg [5:0] matrix=0;
reg [14:0] nr=0;
reg [6:0] nw=0,w=0;
reg [14:0] row=0;
reg [1:0] beat=0;
reg [8:0] fill=0;
reg completed=0;
reg [24:0] ticks=0,beats=0;
reg bad=0;
reg [31:0] start_addr;
reg [6:0] width;
reg [14:0] height;
// Width counts 8-byte lanes. Every matrix row is aligned to a 32-byte burst.
always @* begin
 start_addr=0; width=0; height=0;
 case(cmd[5:0])
  `include "address.svh"
  default: begin start_addr=0;width=0;height=0;end
 endcase
end
(* ram_style="distributed" *) reg [15:0] x0[0:95],x1[0:95],x2[0:95],x3[0:95];
wire [63:0] x={x3[w],x2[w],x1[w],x0[w]};
wire launch=state==IDLE && armed && cmd!=prev && cmd[31:16]==16'hb000+{7'b0,fill} && fill<384;
always @(posedge clk) if(launch) case(fill[1:0])
 0:x0[fill[8:2]]<=cmd[15:0]; 1:x1[fill[8:2]]<=cmd[15:0];
 2:x2[fill[8:2]]<=cmd[15:0]; 3:x3[fill[8:2]]<=cmd[15:0];
endcase
assign ready=state==READ;
wire accept=ready && valid;
wire badbeat=(resp!=0 || rid!=0 || (last!=(beat==3)));
wire endrow=w==nw-1'b1;
wire finalrow=row==nr-1'b1;
reg signed [15:0] product[0:7];
reg signed [16:0] pair[0:3];
reg signed [17:0] quad[0:1];
reg signed [18:0] eight;
reg signed [24:0] acc=0;
wire signed [24:0] next_sum=acc+{{6{eight[18]}},eight};
reg [3:0] pipe=0,tail=0;
integer j;
always @(posedge clk) begin
 for(j=0;j<8;j=j+1)
   product[j]<=$signed(data[8*j+:8])*$signed(x[8*j+:8]);
 for(j=0;j<4;j=j+1) pair[j]<=product[2*j]+product[2*j+1];
 for(j=0;j<2;j=j+1) quad[j]<=pair[2*j]+pair[2*j+1];
 eight<=quad[0]+quad[1];
 pipe<={pipe[2:0],accept};
 tail<={tail[2:0],accept && endrow};
 if (state==IDLE) acc<=0;
 else if(pipe[3]) acc<=tail[3]?25'sd0:next_sum;
end
(* ram_style="block" *) reg [24:0] results[0:31999];
reg [24:0] q=0;
reg [14:0] qidx=0;
always @(posedge clk) begin
 if(pipe[3] && tail[3] && state==FLUSH && !bad) results[row]<=next_sum;
 if(cmd[14:0]<32000) q<=results[cmd[14:0]];
 qidx<=cmd[14:0];
end
always @(posedge clk) begin
 prev<=cmd;
 if(state!=IDLE && state!=STOP) ticks<=ticks+1'b1;
 case(state)
 IDLE:begin
  if(!armed) begin status<=32'ha1000000;fill<=0;completed<=0;prev<=0;end
  else if(cmd[31:15]==17'h1c000 && cmd[14:0]==qidx && completed && cmd[14:0]<nr)
    status<={2'b01,qidx[4:0],q};
  else if(cmd!=prev) begin
   if(launch) begin
    status<={7'b1101000,fill,cmd[15:0]};fill<=fill+1'b1;
   end else if(cmd[31:6]==26'h2280000 && width!=0 && fill=={width,2'b00}) begin
    state<=SEND;matrix<=cmd[5:0];araddr<=start_addr;
    nr<=height;nw<=width;row<=0;w<=0;beat<=0;fill<=0;bad<=0;
    completed<=0;ticks<=0;beats<=0;arvalid<=1;
    status<=32'hcc000000|cmd[5:0];
   end else if(cmd==32'he1000000 && completed) status<={7'b0010000,ticks};
   else if(cmd==32'he2000000 && completed) status<={7'b0010001,beats};
   else if(cmd==32'he3000000 && completed) status<=araddr;
   else if(cmd==0) begin status<=32'ha1000000;fill<=0;completed<=0;end
   else if(cmd[31:15]!=17'h1c000) status<=32'hff000001;
  end
 end
 SEND:if(arready && arvalid) begin arvalid<=0;state<=READ;end
 READ:if(accept) begin
    beat<=beat+1'b1;beats<=beats+1'b1;
    w<=endrow?0:w+1'b1;
    if(badbeat || !armed)bad<=1;
    if(last) begin
      if(badbeat || bad || !armed) begin status<=32'hff000002;state<=STOP;end
      else if(endrow) state<=FLUSH;
      else begin araddr<=araddr+32;arvalid<=1;state<=SEND;end
    end
 end
 FLUSH:if(tail[3]) begin
    if(!armed)begin state<=STOP;status<=32'hff000003;end
    else if(finalrow) begin state<=IDLE;completed<=1;status<=32'hd3000000|matrix;end
    else begin row<=row+1'b1;araddr<=araddr+32;arvalid<=1;state<=SEND;end
 end
 STOP: begin arvalid<=0; end
 default: begin arvalid<=0;state<=STOP;status<=32'hff000004;end
 endcase
end
endmodule
