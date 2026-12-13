`timescale 1ns/1ps
// A finite producer FIFO. Each round injects five tickets. The selected
// cancelled ticket is retired without occupying one of four bus descriptors.
module queue6 #(parameter Q=0)(
 input wire clk,empty_reset,put,pop,discard,input wire [2:0] ticket,
 output wire [7:0] head,output wire full,valid
);
 reg [7:0] mem[0:4];
 reg [2:0] h=0,t=0;
 reg [1:0] seq=0;
 assign full=t==5;
 assign valid=h<t;
 assign head=mem[h];
 always @(posedge clk)begin
   if(empty_reset)begin h<=0;t<=0;seq<=0;end
   else begin
     if(put&&!full)begin
       mem[t]<={discard,Q[0],seq,Q[0],ticket};
       t<=t+1;
       if(!discard)seq<=seq+1;
     end
     if(pop&&valid)h<=h+1;
   end
 end
endmodule

module hold6 #(parameter W=32)(
 input wire clk,v,r,input wire [W-1:0] val,output wire bad
);
 reg stalled=0;
 reg [W-1:0] prior=0;
 assign bad=stalled && (!v || val!=prior);
 always @(posedge clk)begin stalled<=v&&!r;prior<=val;end
endmodule

// Internal 32-bit AXI4 subset, four-beat aligned INCR only.
// No WID: target associates the kth group of four W beats with the kth AW.
module chip6(input wire clk,input wire [31:0] cmd,output reg [255:0] result=0);
 localparam IDLE=0,FILL=1,GRANT=2,PRIME=3,WRITE=4,APPLY=5,BSET=6,BACK=7,
            READ=8,RSET=9,RDATA=10,FINISH=11,DONE=12,FAIL=13;
 reg [7:0] state=0;
 reg [4:0] round=0;
 reg [7:0] t=0;
 reg [5:0] i=0;
 reg [3:0] granted=0;
 reg [7:0] descriptors[0:7];
 reg [3:0] trash0=0,trash1=0;
 reg [15:0] flags=0;
 reg [15:0] na=0,nw=0,nb=0,nar=0,nr=0,ncancel=0,nlate=0,nflip=0,nberr=0,nrerr=0;
 wire trigger=cmd==32'h61469832 && state==IDLE;
 wire restart=state==FINISH && round!=31;
 wire left_valid,right_valid,left_full,right_full;
 wire [7:0] lhead,rhead;
 wire choose=i[0]^round[0];
 wire [7:0] head=choose?rhead:lhead;
 wire drop=i[2:0]==(round[4] ? 3'd4:{1'b0,round[1:0]});
 queue6 #(.Q(0)) left(clk,trigger||restart,state==FILL,state==GRANT&&!choose,drop,i[2:0],lhead,left_full,left_valid);
 queue6 #(.Q(1)) right(clk,trigger||restart,state==FILL,state==GRANT&&choose,drop,i[2:0],rhead,right_full,right_valid);
 function automatic [31:0] seed(input [4:0] n,input [2:0] bank,input [1:0] beat);
    seed=32'h358ac97e ^ {4{n,bank}} ^ {16{beat}};
 endfunction
 function automatic [31:0] payload(input [4:0] n,input [2:0] bank,input [1:0] beat);
    reg [7:0] k;
    begin k={n,bank};payload=32'h399afc11 ^ {k^8'hb1,~k,k[2:0],k[7:3],k} ^ {16{beat}};end
 endfunction
 function automatic [1:0] class_of(input [4:0] n,input [2:0] bank);
    class_of=bank==n[2:0] ? 2'd1:bank==(n[2:0]+3'd3) ? 2'd2:2'd0;
 endfunction
 // Five independent ready/valid channels and deterministic backpressure.
 reg [3:0] awn=0,arn=0;
 reg [5:0] wn=0;
 wire [2:0] awbank=descriptors[awn[2:0]][6:4];
 wire [2:0] wbank=descriptors[wn[4:2]][6:4];
 wire [2:0] arbank=descriptors[arn[2:0]][6:4];
 wire [1:0] awid={awbank[2],awbank[0]};
 wire [1:0] arid={arbank[2],arbank[0]};
 wire [15:0] awaddr={4'd0,class_of(round,awbank),3'd0,awbank,4'd0};
 wire [15:0] araddr={9'd0,arbank,4'd0};
 wire [31:0] wdata=payload(round,wbank,wn[1:0]);
 wire [3:0] wstrb=round[3:0]^{wbank,1'b1}^{2{wn[1:0]}};
 wire wlast=wn[1:0]==3;
 wire [7:0] awlag=round[1:0]==0?0:round[1:0]==1?16:round[1:0]==2?40:8;
 wire [7:0] wlag=round[1:0]==0?16:round[1:0]==3?8:0;
 wire [2:0] shift=t[2:0]+round[2:0];
 wire awvalid=state==WRITE && awn<8;
 wire awready=t>=awlag && shift[1:0]!=0;
 wire wvalid=state==WRITE && wn<32;
 wire wready=t>=wlag && shift!=1 && shift!=2;
 wire arvalid=state==READ;
 wire arready=shift[1:0]!=1;
 wire bvalid=state==BACK;
 wire bready=(t[1:0]^round[1:0])!=2;
 wire rvalid=state==RDATA;
 wire rready=shift!=5 && shift!=6;
 reg [1:0] bid=0,bresp=0,rid=0,rresp=0;
 reg [31:0] rdata=0,original=0;
 reg rlast=0,flip=0;
 wire [4:0] unstable;
 hold6 #(.W(18)) m0(clk,awvalid,awready,{awid,awaddr},unstable[0]);
 hold6 #(.W(37)) m1(clk,wvalid,wready,{wdata,wstrb,wlast},unstable[1]);
 hold6 #(.W(4)) m2(clk,bvalid,bready,{bid,bresp},unstable[2]);
 hold6 #(.W(18)) m3(clk,arvalid,arready,{arid,araddr},unstable[3]);
 hold6 #(.W(37)) m4(clk,rvalid,rready,{rid,rdata,rresp,rlast},unstable[4]);

 // All request state is retained through B and R. This also keeps a cancelled
 // post-issue slot quarantined until the last read response retires.
 reg [15:0] wa[0:7],ra[0:7];
 reg [1:0] wi[0:7],replied_id[0:7],replied_b[0:7];
 reg [31:0] wd[0:31],memory[0:31];
 reg [3:0] mask[0:31];
 reg wend[0:31];
 reg [7:0] awtick[0:7],wtick[0:31],commit_tick[0:31],bt0[0:7],bt1[0:7],artick[0:7];
 reg [2:0] brank[0:7];
 reg delayed_cancel[0:7];
 reg [2:0] word_of_b[0:7],word_of_r[0:7];
 reg [3:0] bretired=0,rretired=0;
 reg [1:0] rb[0:3];
 reg [2:0] bslot=0,rslot=0;
 reg [7:0] presented=0;
 wire [1:0] next_bid=i[1:0]^2'd3^round[2:1];
 wire [1:0] next_rid=i[1:0]^2'd2^round[4:3];
 wire [2:0] next_bs=word_of_b[{i[2],next_bid}];
 wire [2:0] next_rs=word_of_r[{i[4],next_rid}];
 wire [2:0] bmatch={bretired[bid],bid[0],bid[1]^round[0]};
 wire [2:0] rmatch={rretired[rid],rid[0],rid[1]^round[0]};
 wire [1:0] rbeat=rb[rid];
 wire [4:0] ptr={rmatch,rbeat};
 wire [2:0] store=wa[i[4:2]][6:4];
 wire [2:0] load=ra[next_rs][6:4];
 wire [31:0] live_word=memory[{load,i[3:2]}];
 wire inject=round[0] && load==(round[2:0]+3'd1) && i[3:2]==round[3:2];
 wire err_r=load==(round[2:0]+3'd4) && i[3:2]==2;
 (* ram_style="block" *) reg [255:0] logbook[0:1023];
 reg [255:0] tap=0;
 wire [31:0] sig={16'h6136,round,rmatch,rbeat,wi[rmatch],descriptors[rmatch][3:0]};
 wire [31:0] marks={trash0,trash1,brank[rmatch],i[4:0],mask[ptr],replied_b[rmatch],rresp,
                    delayed_cancel[rmatch],flip,rid,replied_id[rmatch],wend[ptr],rlast};
 wire [63:0] times_used={awtick[rmatch],wtick[ptr],commit_tick[ptr],bt0[rmatch],bt1[rmatch],
                         artick[rmatch],presented,t};
 wire [255:0] entry={sig,wa[rmatch],ra[rmatch],wd[ptr],rdata,original,marks,times_used};
 integer j;
 always @(posedge clk)begin
   tap<=logbook[cmd[9:0]];
   if(state==DONE && cmd[31:16]==16'hcd66)result<=tap;
   else result<={32'h51494436,16'h0601,state,3'd0,round,flags,na,nw,nb,nar,nr,ncancel,nlate,nflip,nberr,nrerr,16'h51ab};
   if(|unstable)flags[4:0]<=flags[4:0]|unstable;
   if(state>=WRITE && state<=RDATA)t<=t+1;
   case(state)
    IDLE:if(trigger)begin state<=FILL;i<=0;end
    FILL:begin
      if(left_full||right_full)flags[5]<=1;
      awn<=0;wn<=0;arn<=0;bretired<=0;rretired<=0;
      for(j=0;j<4;j=j+1)rb[j]<=0;
      granted<=0;
      if(i==4)begin state<=GRANT;i<=0;end else i<=i+1;
    end
    GRANT:begin
      if(!(choose?right_valid:left_valid) || head[3]!=choose)flags[6]<=1;
      if(head[7])begin
        ncancel<=ncancel+1;
        if(choose)trash1<=head[3:0];else trash0<=head[3:0];
      end else begin
        if(granted>=8)flags[7]<=1;
        descriptors[granted[2:0]]<=head;
        granted<=granted+1;
      end
      if(i==9)begin i<=0;state<=PRIME;end else i<=i+1;
    end
    PRIME:begin
      if(granted!=8 || left_valid || right_valid)flags[8]<=1;
      memory[i[4:0]]<=seed(round,i[4:2],i[1:0]);
      if(i==31)begin i<=0;state<=WRITE;t<=0;end else i<=i+1;
    end
    WRITE:begin
      if(awvalid&&awready)begin
        wa[awn[2:0]]<=awaddr;wi[awn[2:0]]<=awid;awtick[awn[2:0]]<=t;
        word_of_b[{awn[2],awid}]<=awn[2:0];awn<=awn+1;na<=na+1;
      end
      if(wvalid&&wready)begin
        wd[wn[4:0]]<=wdata;mask[wn[4:0]]<=wstrb;wend[wn[4:0]]<=wlast;
        wtick[wn[4:0]]<=t;wn<=wn+1;nw<=nw+1;
      end
      if(awn==8 && wn==32)begin i<=0;state<=APPLY;end
    end
    APPLY:begin
      commit_tick[i[4:0]]<=t;
      if(wa[i[4:2]][11:10]==0)begin
        for(j=0;j<4;j=j+1)if(mask[i[4:0]][j])memory[{store,i[1:0]}][8*j+:8]<=wd[i[4:0]][8*j+:8];
      end
      if(i[1:0]==3)begin
        delayed_cancel[i[4:2]]<=store==(round[2:0]+3'd2);
        if(store==(round[2:0]+3'd2))nlate<=nlate+1;
      end
      if(i==31)begin i<=0;state<=BSET;end else i<=i+1;
    end
    BSET:begin
      bid<=next_bid;bslot<=next_bs;presented<=t+1;
      case(wa[next_bs][11:10])
       1:bresp<=2;2:bresp<=3;default:bresp<=0;
      endcase
      state<=BACK;
    end
    BACK:if(bready)begin
      if(bmatch!=bslot || wi[bmatch]!=bid)flags[9]<=1;
      bretired[bid]<=!bretired[bid];nb<=nb+1;
      if(|bresp)nberr<=nberr+1;
      replied_id[bmatch]<=bid;replied_b[bmatch]<=bresp;
      bt0[bmatch]<=presented;bt1[bmatch]<=t;brank[bmatch]<=i[2:0];
      if(i==7)begin i<=0;state<=READ;end else begin i<=i+1;state<=BSET;end
    end
    READ:if(arready)begin
      ra[arn[2:0]]<=araddr;artick[arn[2:0]]<=t;word_of_r[{arn[2],arid}]<=arn[2:0];nar<=nar+1;
      if(arn==7)begin i<=0;state<=RSET;end else arn<=arn+1;
    end
    RSET:begin
      rid<=next_rid;rslot<=next_rs;rdata<=live_word^{31'd0,inject};
      original<=live_word;flip<=inject;rresp<=err_r?2'd2:0;
      rlast<=i[3:2]==3;presented<=t+1;state<=RDATA;
    end
    RDATA:if(rready)begin
      if(rmatch!=rslot || rbeat!=i[3:2] || rlast!=(rbeat==3))flags[10]<=1;
      if((rdata!=original)!=flip)flags[11]<=1;
      if(|rresp)nrerr<=nrerr+1;
      if(rdata!=original)nflip<=nflip+1;
      rb[rid]<=rb[rid]+1;
      if(rlast)rretired[rid]<=!rretired[rid];
      nr<=nr+1;logbook[{round,i[4:0]}]<=entry;
      if(i==31)begin i<=0;state<=FINISH;end else begin i<=i+1;state<=RSET;end
    end
    FINISH:begin
      if(|bretired || |rretired)flags[12]<=1;
      if(round==31)state<=DONE;
      else begin round<=round+1;state<=FILL;end
    end
    default:;
   endcase
   if(state>=WRITE && state<=RDATA && t==255)begin state<=FAIL;flags[15]<=1;end
 end
endmodule
