package replay_pkg;
    import uvm_pkg::*;
    `include "uvm_macros.svh"

    class frame extends uvm_sequence_item;
        `uvm_object_utils(frame)
        int unsigned tick;
        bit eof;
        logic rst_n, cmd, ar, rx, last, valid, ready, err, eob;
        logic [1:0] tag, rid, resp;
        logic [31:0] ca, aa;
        logic [7:0] cl, al;
        logic [127:0] rd, md;
        function new(string name="frame"); super.new(name); endfunction

        function bit parse(string line);
            int n;
            string trailing;
            n=$sscanf(line,"%d %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %s",
                tick,rst_n,cmd,ca,cl,ar,tag,aa,al,rx,rid,rd,resp,last,
                valid,ready,md,err,eob,trailing);
            return n==19 && !$isunknown({rst_n,cmd,ca,cl,ar,tag,aa,al,rx,rid,rd,
                                       resp,last,valid,ready,md,err,eob});
        endfunction
    endclass

    class reader extends uvm_component;
        `uvm_component_utils(reader)
        uvm_analysis_port #(frame) observed;
        function new(string name,uvm_component parent);
            super.new(name,parent); observed=new("observed",this);
        endfunction

        task publish();
            int fd;
            string filename,line;
            frame f;
            bit poison;
            poison=$test$plusargs("POISON");
            if (!$value$plusargs("TRACE_FILE=%s",filename))
                `uvm_fatal("TRACE","TRACE_FILE required")
            fd=$fopen(filename,"r");
            if (fd==0) `uvm_fatal("TRACE","open failed")
            while ($fgets(line,fd)!=0) begin
                f=frame::type_id::create("sample");
                if (!f.parse(line)) `uvm_fatal("PARSE",line)
                if (poison && f.valid) begin
                    f.md[0]=~f.md[0];
                    poison=0;
                end
                observed.write(f);
            end
            $fclose(fd);
            f=frame::type_id::create("eof");
            f.eof=1;
            observed.write(f);
        endtask
    endclass

    typedef bit [129:0] beat_t;
    class request;
        bit [31:0] addr;
        int unsigned beats, seen;
        bit issued;
        beat_t data[$];
    endclass

    class ordered_check extends uvm_component;
        `uvm_component_utils(ordered_check)
        uvm_tlm_analysis_fifo #(frame) stream;
        request slot[int];
        int ordered[$],pending[$];
        int next_id,frames,epoch,cancelled,completed,consumed,issued;
        bit active,held;
        beat_t retained;

        covergroup responses with function sample(bit [1:0] code,bit last);
            option.per_instance=1;
            status: coverpoint code {
                bins good={0}; bins slv={2}; bins dec={3}; illegal_bins ex={1};
            }
            position: coverpoint last;
            kind: cross status,position;
        endgroup

        function new(string name,uvm_component parent);
            super.new(name,parent);
            stream=new("stream",this);
            responses=new();
        endfunction

        function void observe_frame(frame f);
            request q;
            int id;
            bit [31:0] addr;
            beat_t actual;
            frames++;
            if (frames!=int'(f.tick)) `uvm_fatal("TICK","noncontiguous ticks")
            if (!f.rst_n) begin
                if (active) epoch++;
                active=0;
                cancelled+=ordered.size();
                slot.delete(); ordered.delete(); pending.delete();
                next_id=0; held=0;
                return;
            end
            active=1;
            actual={f.eob,f.err,f.md};
            if (held && (!f.valid || retained!=actual))
                `uvm_fatal("HOLD",$sformatf("row %0d",f.tick))
            held=f.valid && !f.ready;
            retained=actual;
            if (f.valid) begin
                if (ordered.size()==0) `uvm_fatal("EMPTY","unexpected output")
                id=ordered[0]; q=slot[id];
                if (q.data.size()==0 || q.data[0]!=actual)
                    `uvm_fatal("M_VALUE",$sformatf("epoch=%0d row=%0d id=%0d data=%h",
                                      epoch,f.tick,id,actual))
                if (f.ready) begin
                    void'(q.data.pop_front());
                    consumed++;
                    if (f.eob) begin
                        void'(ordered.pop_front()); slot.delete(id); completed++;
                    end
                end
            end
            if (f.rx) begin
                id=int'(f.rid);
                if (slot.exists(id)==0) `uvm_fatal("RID","unknown id")
                q=slot[id];
                if (!q.issued || q.seen>=q.beats || f.resp==1)
                    `uvm_fatal("R_STATE","no remaining response")
                addr=q.addr+16*q.seen;
                if (f.rd!={4{addr}} || f.last!=(q.seen+1==q.beats))
                    `uvm_fatal("R_PAYLOAD","data or last")
                q.data.push_back({f.last,f.resp[1],f.rd}); q.seen++;
                responses.sample(f.resp,f.last);
            end
            if (f.ar) begin
                if (pending.size()==0) `uvm_fatal("AR_EMPTY","no command")
                id=pending.pop_front(); q=slot[id];
                if (id!=int'(f.tag) || q.addr!=f.aa || q.beats!=unsigned'(int'(f.al))+1)
                    `uvm_fatal("AR_MATCH","command differs")
                q.issued=1; issued++;
            end
            if (f.cmd) begin
                if (slot.exists(next_id)!=0) `uvm_fatal("ALIAS","live slot reused")
                q=new; q.addr=f.ca; q.beats=unsigned'(int'(f.cl))+1;
                slot[next_id]=q;
                ordered.push_back(next_id); pending.push_back(next_id);
                next_id=(next_id+1)%4;
            end
        endfunction

        task consume();
            frame f;
            forever begin
                stream.get(f);
                if (f.eof) break;
                observe_frame(f);
            end
            if (stream.used()!=0 || ordered.size()!=0 || pending.size()!=0 ||
                slot.num()!=0 || held || epoch!=1 || cancelled!=1 ||
                issued!=9 || completed!=8 || consumed!=16)
                `uvm_fatal("DRAIN","trace ended with inconsistent state or counts")
            $display("REPLAY_OK ar=%0d cancelled=%0d retired=%0d beats=%0d",
                     issued,cancelled,completed,consumed);
        endtask
    endclass

    class replay_test extends uvm_test;
        `uvm_component_utils(replay_test)
        reader source;
        ordered_check sink;
        function new(string name,uvm_component parent); super.new(name,parent); endfunction
        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            source=reader::type_id::create("source",this);
            sink=ordered_check::type_id::create("sink",this);
        endfunction
        function void connect_phase(uvm_phase phase);
            super.connect_phase(phase);
            source.observed.connect(sink.stream.analysis_export);
        endfunction
        task run_phase(uvm_phase phase);
            phase.raise_objection(this);
            fork source.publish(); sink.consume(); join
            phase.drop_objection(this);
        endtask
    endclass
endpackage

module replay_top;
    import uvm_pkg::*;
    import replay_pkg::*;
    initial run_test("replay_test");
endmodule
