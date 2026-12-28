"use strict";
// Run: node synthetic_bci_validation.cjs
// Offline educational simulation. No hardware, network or patient data.
function runSuite() {
  // Synthetic offline telemetry; no real device, network, or patient data.
  const seed=20261228;
  let state=seed>>>0;
  function random(){state=(Math.imul(state,1664525)+1013904223)>>>0; return state/4294967296;}
  function assert(ok,msg){if(!ok)throw Error(msg);}
  function round(x){return Math.round(x*1e6)/1e6;}
  const checks=[];
  function test(name,fn){fn();checks.push({name,status:"PASS"});}
  function median(xs){const a=[...xs].sort((a,b)=>a-b);const m=Math.floor(a.length/2);return a.length%2?a[m]:(a[m-1]+a[m])/2;}
  function percentile(xs,p){const a=[...xs].sort((a,b)=>a-b);return a[Math.max(0,Math.ceil(p*a.length)-1)];}
  function summarizeFrames(expected,observed){
    // Explicit sequence identity: no inference that missing data equal zero.
    const seen=new Set(),valid=new Map();let duplicates=0,orderViolations=0,invalid=0,last=-1;
    for(const f of observed){
      if(!Number.isInteger(f.seq)||f.seq<0||f.seq>=expected||!Number.isFinite(f.t0)||!Number.isFinite(f.t1)||f.t1<f.t0||!Array.isArray(f.counts)||f.counts.length!==32||!f.counts.every(x=>Number.isInteger(x)&&x>=0&&x<=15)){invalid++;continue;}
      if(seen.has(f.seq)){duplicates++;continue;}
      seen.add(f.seq);
      if(f.seq<last)orderViolations++;
      last=Math.max(last,f.seq);
      valid.set(f.seq,f);
    }
    const missing=[];
    for(let i=0;i<expected;i++)if(!valid.has(i))missing.push(i);
    const delays=[...valid.values()].map(f=>f.t1-f.t0);
    return {expected,valid:valid.size,missing:missing.length,missing_ids:missing,duplicates,order_violations:orderViolations,invalid,p50_ms:round(median(delays)),p95_ms:round(percentile(delays,.95)),p99_ms:round(percentile(delays,.99)),max_ms:round(Math.max(...delays))};
  }
  const frames=Array.from({length:400},(_,seq)=>{
    const t0=seq*25;
    const delay=8+Math.floor(random()*5)+(seq%79===0?40:0);
    return {seq,t0,t1:t0+delay,counts:Array.from({length:32},()=>Math.floor(random()*5))};
  });
  const clean=summarizeFrames(400,frames);
  const altered=frames.filter(f=>![17,18,90].includes(f.seq)).map(f=>({...f,counts:[...f.counts]}));
  [altered[40],altered[41]]=[altered[41],altered[40]];
  altered.splice(100,0,{...altered[99]});
  altered.find(f=>f.seq===222).counts[0]=16;
  const mixed=summarizeFrames(400,altered);
  test("baseline complete",()=>assert(clean.valid===400&&clean.missing===0&&clean.invalid===0,"baseline"));
  test("known sequence gaps",()=>assert(JSON.stringify(mixed.missing_ids)===JSON.stringify([17,18,90,222]),"gaps"));
  test("duplicate isolation",()=>assert(mixed.duplicates===1,"duplicate"));
  test("reordering detection",()=>assert(mixed.order_violations===1,"order"));
  test("invalid count rejected",()=>assert(mixed.invalid===1&&mixed.valid===396,"range"));
  test("tail latency ordering",()=>assert(clean.p50_ms<=clean.p95_ms&&clean.p95_ms<=clean.p99_ms&&clean.p99_ms<=clean.max_ms,"quantiles"));
  // Offline learning example: artificial scalar label and 32 redundant channels.
  // Fit weights only on training session; compare held-out sessions.
  function makeSession(n,scale,offset,disabled){
    const rows=[];
    for(let i=0;i<n;i++){
      const y=2*random()-1;
      const x=Array.from({length:32},(_,c)=>disabled.has(c)?null:scale*y*(c%2===0?1:-1)+offset+0.45*(2*random()-1));
      rows.push({x,y});
    }
    return rows;
  }
  function fit(rows){
    const means=Array.from({length:32},(_,c)=>rows.reduce((s,r)=>s+r.x[c],0)/rows.length);
    const slopes=means.map((m,c)=>{
      const ymean=rows.reduce((s,r)=>s+r.y,0)/rows.length;
      const v=rows.reduce((s,r)=>s+(r.x[c]-m)**2,0);
      return v===0?0:rows.reduce((s,r)=>s+(r.x[c]-m)*(r.y-ymean),0)/v;
    });
    return {means,slopes,ymean:rows.reduce((s,r)=>s+r.y,0)/rows.length};
  }
  function predict(model,x,maskAware){
    let sum=0,n=0;
    for(let c=0;c<32;c++){
      if(x[c]===null&&maskAware)continue;
      const value=x[c]===null?model.means[c]:x[c];
      sum+=model.slopes[c]*(value-model.means[c]);
      n++;
    }
    return n===0?null:model.ymean+sum/n;
  }
  function score(model,rows,maskAware){
    let e=0,n=0;
    for(const r of rows){const y=predict(model,r.x,maskAware);if(y!==null){e+=(y-r.y)**2;n++;}}
    return {n,rmse:n?round(Math.sqrt(e/n)):null,coverage:round(n/rows.length)};
  }
  const train=makeSession(1000,1,0,new Set());
  const model=fit(train);
  const baseline=makeSession(500,1,0,new Set());
  const drift=makeSession(500,.5,.2,new Set());
  const masks=makeSession(500,1,0,new Set(Array.from({length:24},(_,i)=>i)));
  const absent=makeSession(100,1,0,new Set(Array.from({length:32},(_,i)=>i)));
  const scores={baseline:score(model,baseline,true),future_scale_shift:score(model,drift,true),masked_mean_fill:score(model,masks,false),masked_aware:score(model,masks,true),all_missing_abstain:score(model,absent,true)};
  test("held-out evaluation coverage",()=>assert(scores.baseline.n===500,"holdout"));
  test("distribution shift exposed",()=>assert(scores.future_scale_shift.rmse>scores.baseline.rmse,"drift"));
  test("mask-aware benefit in redundant toy data",()=>assert(scores.masked_aware.rmse<scores.masked_mean_fill.rmse,"mask"));
  test("all missing yields abstention, not prediction",()=>assert(scores.all_missing_abstain.coverage===0&&scores.all_missing_abstain.rmse===null,"abstain"));
  const calculations={historical_2019_asic_payload_mbps:256*19300*10/1e6,historical_2019_asic_average_uw_per_channel:round(6000/256),historical_2021_soc_average_uw_per_channel:round(24700/1024),historical_2019_system_a_recording_payload_mbps:1344*19300*10/1e6,historical_2019_system_b_recording_payload_mbps:3072*18600*10/1e6,synthetic_raw_payload_mbps:1024*20000*10/1e6,synthetic_feature_payload_kbps:1024*40*4/1e3,zero_events_20_people_upper_95_percent:round(100*(1-Math.pow(.05,1/20)))};
  test("unit and dimensional checks",()=>assert(calculations.historical_2019_asic_payload_mbps===49.408&&calculations.synthetic_feature_payload_kbps===163.84&&calculations.zero_events_20_people_upper_95_percent>13.9,"arithmetic"));
  return {scope:"Synthetic educational offline test; no Neuralink device or patient data; not clinical validation.",seed,checks,passed:checks.length,failed:0,calculations,telemetry:{clean,mixed},decoder:scores};
}
console.log(JSON.stringify(runSuite(), null, 2));
