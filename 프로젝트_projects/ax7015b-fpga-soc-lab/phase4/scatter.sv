// One independent 64-bit AXI3 ID, 16 beats maximum. The engine is disarmed until
// an explicit tagged command. Descriptors are data, not arbitrary physical pointers.
// Table 0x08000000, source slots 0x08100000, destination 0x08200000.
// 256-byte stride, <=128 bytes per slot. Descriptors cannot cross a 4K boundary.
`timescale 1ns/1ps
module scatter(input wire clk,input wire reset,input wire [31:0] cmd,output reg [31:0] result,
 output wire [31:0] araddr,output wire [3:0] arlen,output wire arvalid,input wire arready,
 input wire [63:0] rdata,input wire [1:0] rresp,input wire rlast,input wire rvalid,output wire rready,
 output wire [31:0] awaddr,output wire [3:0] awlen,output wire awvalid,input wire awready,
 output wire [63:0] wdata,output wire wlast,output wire wvalid,input wire wready,
 input wire [1:0] bresp,input wire bvalid,output wire bready);
 localparam IDLE=0,GET=1,DESC=2,RADDR=3,READ=4,WRITE=5,RESP=6;
 reg [2:0] st=0; reg done=0;reg [7:0] err=0,tag=0,count=0,idx=0,src=0,dst=0;
 reg [3:0] last=0,beat=0;
 reg [31:0] key=0,cycles=0,rc=0,wc=0,beats=0,stall=0;
 reg [63:0] bufdata[0:15];
 reg as=0,ds=0;
 reg [31:0] tick=0,issued=0,finished_at=0,overlap=0,only_addr=0,rawstall=0;
 reg [31:0] accepted=0,completed=0;
 reg [7:0] settled=0;
 wire pending=(st!=IDLE);
 always @(posedge clk)begin
   tick<=tick+1;
   if(reset || !done || pending)settled<=0;else settled<={settled[6:0],1'b1};
 end

 wire busy=st!=IDLE;
 assign araddr=st==GET ? {21'h010000,idx,3'b0} : {16'h0810,src,8'd0};
 assign arvalid=st==GET || st==RADDR;
 assign arlen=st==GET ? 0:last;
 assign rready=st==DESC || st==READ;
 assign awaddr={16'h0820,dst,8'd0}; assign awlen=last;
 assign awvalid=st==WRITE && !as;
 assign wvalid=st==WRITE && !ds;
 assign wlast=beat==last;
 assign wdata=bufdata[beat];
 assign bready=st==RESP;
 wire ah=awvalid && awready, wh=wvalid && wready;
 // 32-bit inputs represent two separate lanes, add/rotate and XOR.
 // Choose distinct addition / rotation operations so a lane swap is observable.
 wire [31:0] t0=rdata[31:0]+key;
 wire [31:0] t1=rdata[63:32]^{key[15:0],key[31:16]};
 wire [63:0] outword={t1,{t0[26:0],t0[31:27]}};
 task automatic finish(input [7:0] why);
 begin st<=IDLE;done<=1;err<=why;finished_at<=tick;completed<=completed+1;end endtask
 always @(posedge clk) begin
  case(cmd[11:8])
    0:result<={8'h5d,tag,6'b0,busy,(done && settled[7]),err};
    1:result<=cycles;
    2:result<=rc;
    3:result<=wc;
    4:result<=beats;
    5:result<=stall;
    6:result<={idx,count,src,dst};
    7:result<=32'h53473231;
    8:result<=issued; 9:result<=finished_at;
    10:result<=overlap;11:result<=only_addr;12:result<=rawstall;
    13:result<=accepted;14:result<=completed;15:result<=32'h54523431;
    default: result<=0;
  endcase
  if(reset)begin st<=IDLE;done<=0;tag<=0;err<=0;rc<=0;wc<=0;beats<=0;cycles<=0;stall<=0;end
  else if(!busy)begin
   if(cmd[31:24]==8'hd5 && cmd[23:16]!=0 && tag!=cmd[23:16] && cmd[15:8]==0)begin
    issued<=tick;overlap<=0;only_addr<=0;rawstall<=0;accepted<=accepted+1;tag<=cmd[23:16];count<=cmd[7:0];idx<=0;err<=0;done<=0;
    rc<=0;wc<=0;beats<=0;cycles<=0;stall<=0;src<=0;dst<=0;
    if(cmd[7:0]==0 || cmd[7:0]>128)finish(1);
    else st<=GET;
   end
  end else begin
   cycles<=cycles+1;
   if((arvalid&&!arready)||(rready&&!rvalid)||(awvalid&&!awready)||(wvalid&&!wready)||(bready&&!bvalid))rawstall<=rawstall+1;
   if(awvalid&&!awready&&wh)overlap<=overlap+1;
   if(ah&&ds)only_addr<=only_addr+1;
   // Count only clocks that did not contribute an expected data beat in WRITE.
   if((arvalid&&!arready)||(rready&&!rvalid)||(st==WRITE&&!wh)||(bready&&!bvalid))stall<=stall+1;
   case(st)
    GET:if(arready)begin rc<=rc+1;st<=DESC;end
    DESC:if(rvalid)begin
      if(rresp!=0 || !rlast)finish(2);
      else if(rdata[31:24]!=8'ha6 || rdata[23:16]==0 || rdata[23:16]>16)finish(3);
      else begin src<=rdata[7:0];dst<=rdata[15:8];last<=rdata[19:16]-1'b1;key<=rdata[63:32];st<=RADDR;end
    end
    RADDR:if(arready)begin rc<=rc+1;st<=READ;beat<=0;end
    READ:if(rvalid)begin
      bufdata[beat]<=outword;
      if(rresp!=0)err<=4;
      if(rlast!=(beat==last))finish(5);
      else if(rlast)begin
         if(err!=0 || rresp!=0)finish(4);
         else begin beat<=0;as<=0;ds<=0;st<=WRITE;end
      end else beat<=beat+1;
    end
    WRITE:begin
     if(ah)begin as<=1;wc<=wc+1;end
     if(wh)begin beats<=beats+1;if(wlast)ds<=1;else beat<=beat+1;end
     if((as||ah)&&(ds||(wh&&wlast)))st<=RESP;
    end
    RESP:if(bvalid)begin
      if(bresp!=0)finish(6);
      else begin idx<=idx+1;
        if(idx==count-1)finish(0);else st<=GET;
      end
    end
    default:finish(7);
   endcase
  end
 end
endmodule
