// 1280 x 720 active, 1650 x 750 total. No change to PCLK or HS cadence.
// The request only starts a bounded, frame-aligned sequence. Idle tag = 0xff.
module stimulus7(input wire pix, input wire request,
                 output reg [23:0] pixel=0, output reg de=0,hs=0,vs=0,output wire tx_armed);
    (* ASYNC_REG="TRUE" *) reg [2:0] trigger=0;
    assign tx_armed=trigger[2];
    reg [10:0] x=0,y=0;
    reg [7:0] tag=255;
    reg used=0;
    wire no_vs=(tag==4 || tag==5 || (tag>=18 && tag<=20));
    wire no_de=(tag==11 || tag==12 || (tag>=18 && tag<=20));
    always @(posedge pix)begin
        trigger<={trigger[1:0],request};
        de<=x<1280 && y<720 && !no_de;
        hs<=x>=1390 && x<1430;
        vs<=y>=725 && y<730 && !no_vs;
        pixel<={tag,tag^y[7:0],tag+x[7:0]};
        if(x==1649) begin
            x<=0;
            if(y==749)begin
                y<=0;
                if(!used && trigger[2]) begin used<=1;tag<=0;end
                else if(tag<31)tag<=tag+1;
                else tag<=255;
            end else y<=y+1;
        end else x<=x+1;
    end
endmodule

// The observer does not borrow counters from the stimulus. Each frame starts
// with a rising DE edge after a long blank. Its report closes at the next start.
module witness7 #(parameter DIRECT=0) (input wire clk, input wire [23:0] pixel, input wire de,hs,vs,
        input wire request,output reg done=0,
        input wire host, input wire [4:0] page,output reg [255:0] result, output reg [255:0] release_info);
    (* ASYNC_REG="TRUE" *) reg [2:0] trigger=0;
    wire armed=DIRECT?request:trigger[2];
    reg lastde=0,lasths=0,lastvs=0;
    reg [17:0] gap=0;
    wire rising=de&&!lastde;
    wire sof=rising && gap>3000;
    reg [11:0] col=0,row=0;
    wire [11:0] x=rising?12'd0:col;
    wire [11:0] y=sof?12'd0:(rising?row+1'b1:row);
    reg [7:0] id=0;
    wire [7:0] current=sof?pixel[23:16]:id;
    wire [23:0] expected={current,current^y[7:0],current+x[7:0]};
    reg [31:0] dt=0,active=0,errors=0,total=0,rotate=0;
    reg [15:0] lines=0;
    reg [23:0] hp=0,tail=0;
    reg [7:0] vp=0;
    wire [31:0] fold=(sof?32'h7015b7a5:rotate)^{8'b0,pixel};
    reg live=0;
    reg [4:0] index=0;
    (* ram_style="block" *) reg [255:0] data[0:31];
    integer j;
    initial for(j=0;j<32;j=j+1)data[j]=0;
    // A completed frame descriptor is released only when content and timing are both valid.
    // The previous published descriptor remains stable across a rejected interval.
    (* ram_style="block" *) reg [255:0] decision[0:31];
    integer k;
    initial for(k=0;k<32;k=k+1)decision[k]=0;
    reg [23:0] h0=0,h1=0,h2=0,h3=0;
    reg width_fault=0,blocked=0;
    reg [7:0] accepted=0,rejected=0,published=255;
    reg [31:0] digest=0;
    wire headers_ok=h0=={id,id,id} && h1=={id,id^8'd1,id}
                 && h2=={id,id^8'd2,id} && h3=={id,id^8'd3,id};
    wire payload_ok=headers_ok && !width_fault && lines==720 && active==921600 && !errors;
    wire timing_ok=dt==1237500 && hp==750 && vp==1;
    wire usable=payload_ok && timing_ok;
    wire recovered=blocked && usable;
    wire [7:0] flags={1'b0,width_fault,blocked,recovered,usable,timing_ok,payload_ok,headers_ok};
    wire [7:0] accept_next=accepted+usable;
    wire [7:0] reject_next=rejected+(!usable);
    wire [7:0] published_next=usable?id:published;
    wire [31:0] digest_next=usable?rotate:digest;
    wire [255:0] decision_next={8'hf7,id,pixel[23:16],flags,
        accept_next,reject_next,published,published_next,digest,digest_next,h0,h1,h2,h3,20'd0,col};
    always @(posedge clk)begin
        if(sof)width_fault<=0;
        else if(!de && lastde && col!=1280)width_fault<=1;
        if(rising)case(y)
           0:h0<=pixel;
           1:h1<=pixel;
           2:h2<=pixel;
           3:h3<=pixel;
           default:;
        endcase
        if(sof && live)begin
            decision[index]<=decision_next;
            accepted<=accept_next;
            rejected<=reject_next;
            published<=published_next;
            digest<=digest_next;
            blocked<=!usable;
        end
    end
    always @(posedge host)release_info<=decision[page];
    wire [255:0] record={id,pixel[23:16],lines,dt,active,hp,vp,errors,total,rotate,8'hd7,tail};
    always @(posedge clk) begin
        trigger<={trigger[1:0],request};
        lastde<=de; lasths<=hs;lastvs<=vs;
        dt<=dt+1;
        if(hs&&!lasths)hp<=hp+1;
        if(vs&&!lastvs)vp<=vp+1;
        if(!de)begin
            if(!(&gap))gap<=gap+1;
        end else begin
            gap<=0;col<=x+1;row<=y;
            if(rising)lines<=lines+1;
            tail<=pixel;
            rotate<={fold[26:0],fold[31:27]}+32'h9e3779b9;
            total<=total+pixel;
            active<=active+1;
            if(pixel!=expected)errors<=errors+1;
        end
        if(sof)begin
            id<=pixel[23:16];
            hp<=0;vp<=0;lines<=1;dt<=1;active<=1;total<=pixel;
            errors<=pixel!=expected;
            if(!done && !live && armed && pixel==0)live<=1;
            if(live)begin
                data[index]<=record;
                index<=index+1;
                if(index==31 || pixel==24'hffffff)begin
                    live<=0;done<=1;
                end
            end
        end
    end
    always @(posedge host)result<=data[page];
endmodule
