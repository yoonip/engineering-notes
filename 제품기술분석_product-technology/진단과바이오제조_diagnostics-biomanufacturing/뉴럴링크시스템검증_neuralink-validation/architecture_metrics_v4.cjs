"use strict";
// Run with Node.js: node architecture_metrics_v4.cjs
// Generic offline reference only, no actual RTL or hardware.
function run(){
 const checks=[];const eq=(a,b)=>Math.abs(a-b)<1e-9;
 function test(name,ok){if(!ok)throw Error(name);checks.push({name,status:"PASS"});}
 function quant(x,s){if(!Number.isFinite(x)||!Number.isFinite(s)||s<=0)throw Error("invalid value or scale");let q=Math.sign(x)*Math.floor(Math.abs(x/s)+0.5);return Math.max(-127,Math.min(127,q));}
 const q={positive_tie:quant(2.5,1),negative_tie:quant(-2.5,1),positive_clip:quant(200,1),negative_clip:quant(-200,1)};
 test("defined signed half-away rounding",q.positive_tie===3&&q.negative_tie===-3);
 test("symmetric saturation",q.positive_clip===127&&q.negative_clip===-127);
 let rejected=false;try{quant(2,0)}catch{rejected=true}test("invalid scale rejected",rejected);
 function dot(x,w,sx,sw){if(x.length!==w.length)throw Error("shape");let sum=0;for(let i=0;i<x.length;i++)sum+=quant(x[i],sx)*quant(w[i],sw);return {accumulator:sum,value:sum*sx*sw};}
 const exact=dot([.5,-1,2],[2,1,-.5],.5,.5);
 test("exact grid dot product",eq(exact.value,-1)&&exact.accumulator===-4);
 const bounded=dot(Array(1024).fill(127),Array(1024).fill(127),1,1);
 test("1024-term positive accumulator bound",bounded.accumulator===16516096&&bounded.accumulator<2147483647);
 const negative=dot(Array(1024).fill(-127),Array(1024).fill(127),1,1);
 test("1024-term negative accumulator bound",negative.accumulator===-16516096);
 let shapeRejected=false;try{dot([1],[1,2],1,1)}catch{shapeRejected=true}test("shape mismatch rejected",shapeRejected);
 const layer={input_features:1024,outputs:64,frames_per_sec:40,mac_frame:1024*64,mac_sec:1024*64*40,fp32_weight_bytes:1024*64*4,int8_weight_bytes:1024*64,streamed_int8_weight_bytes_sec:1024*64*40};
 test("layer MAC count",layer.mac_sec===2621440);test("integer weight footprint",layer.fp32_weight_bytes===4*layer.int8_weight_bytes);
 const roof={peak_mmac_s:100,bandwidth_mb_s:2,intensity_mac_per_byte:10,bound_mmac_s:Math.min(100,2*10)};
 test("memory-limited roofline",roof.bound_mmac_s===20);
 function r2(y,p){if(!y.length||y.length!==p.length)return null;const m=y.reduce((a,b)=>a+b,0)/y.length;const sst=y.reduce((s,v)=>s+(v-m)**2,0);return sst===0?null:1-y.reduce((s,v,i)=>s+(v-p[i])**2,0)/sst;}
 const y=[0,1,2,3],metrics={perfect:r2(y,y),mean_baseline:r2(y,[1.5,1.5,1.5,1.5]),reverse:r2(y,[3,2,1,0]),constant_target:r2([1,1],[1,1])};
 test("R2 perfect",metrics.perfect===1);test("R2 mean baseline",metrics.mean_baseline===0);test("R2 may be negative",metrics.reverse===-3);test("R2 undefined for constant target",metrics.constant_target===null);
 const truth=[[0,0],[0,1],[1,0],[1,1]].map(([a,b])=>({a,b,y:a&b}));
 const faultModels={stuck0_detected:truth.filter(r=>r.y!==0).length,stuck1_detected:truth.filter(r=>r.y!==1).length,all_faults:100,detected:90,untestable:5,all_model_fraction:.9,testable_fraction:90/95};
 test("toy AND truth table",truth.map(r=>r.y).join("")==="0001");
 test("toy output fault observability",faultModels.stuck0_detected===1&&faultModels.stuck1_detected===3);
 test("coverage denominator distinction",faultModels.testable_fraction>faultModels.all_model_fraction);
 // Cycle-accurate *software* reference of a generic 4-entry synchronous queue.
 // No AXI compliance claim, hardware simulation, medical data, or device connection.
 const depth=4,steps=8,traces=4**steps;let cycles=0,accepted=0,consumed=0,full=0,empty=0,stall=0,simultaneous=0;
 for(let tr=0;tr<traces;tr++){
   const mem=new Array(depth);let rd=0,wr=0,count=0,expected=[],sent=0,received=0,priorStalled=false,priorData=null,pending=null,token=0;
   let v=tr;
   for(let i=0;i<steps;i++){
    const mode=v%4;v=Math.floor(v/4);
    if(pending===null&&(mode&1))pending=token++;
    const inValid=pending!==null,outReady=!!(mode&2);
    const outValid=count>0,output=outValid?mem[rd]:null;
    const pop=outValid&&outReady,ready=count<depth||pop,push=inValid&&ready;
    if(priorStalled&&(!outValid||output!==priorData))throw Error("stall stability");
    if(count!==expected.length||outValid!==(expected.length>0)||output!==(expected.length?expected[0]:null))throw Error("FIFO reference mismatch");
    if(ready!==(expected.length<depth||(expected.length>0&&outReady)))throw Error("ready mismatch");
    if(count===depth)full++;
    if(count===0)empty++;
    if(outValid&&!outReady)stall++;
    if(push&&pop)simultaneous++;
    priorStalled=outValid&&!outReady;priorData=output;
    if(pop){if(expected.shift()!==output)throw Error("order");rd=(rd+1)%depth;count--;received++;consumed++;}
    if(push){mem[wr]=pending;wr=(wr+1)%depth;count++;expected.push(pending);pending=null;sent++;accepted++;}
    if(count!==expected.length||count<0||count>depth||sent!==received+count)throw Error("conservation");
    cycles++;
   }
 }
 test("exhaustive trace cycle count",cycles===traces*steps);
 test("full empty stall and simultaneous cases covered",full>0&&empty>0&&stall>0&&simultaneous>0);
 test("bounded FIFO ordering and conservation across all traces",accepted>=consumed&&cycles===524288);
 const tactile={time_without_seconds:20.9,time_with_seconds:10.2,reduction_fraction:(20.9-10.2)/20.9};
 test("published single case reduction arithmetic",eq(tactile.reduction_fraction,10.7/20.9));
 return {scope:"Generic offline educational software models, no actual RTL simulation, implant, patient data, neural dataset, device control, or clinical validation.",checks,passed:checks.length,quantization:{...q,exact_dot:exact,max_dot:bounded,min_dot:negative},layer,roofline:roof,metrics,fault_models:faultModels,fifo:{depth,steps,traces,cycles,accepted,consumed,full,empty,stall,simultaneous},published_study_arithmetic:tactile};
}
console.log(JSON.stringify(run(),null,2));
