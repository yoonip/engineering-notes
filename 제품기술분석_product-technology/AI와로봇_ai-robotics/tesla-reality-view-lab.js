// Tesla Reality View independent educational lab. Run: node tesla-reality-view-lab.js
// Deterministic synthetic models; never use as evidence of actual vehicle safety.
"use strict";
function runRealityViewLab() {
  // Synthetic event-driven scheduling model. No Tesla vehicle, network, model weights,
  // camera feed, hardware interfaces, or measured service times are used.
  const T=1000/18,F=1000/36,N=3600,deadline=45;
  const seed=20261228;
  let state=seed>>>0;
  const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
  const round=x=>x===null?null:Math.round(x*1e6)/1e6;
  const assert=(ok,label)=>{if(!ok)throw Error(label); tests.push(label);};
  const tests=[];
  const percentile=(values,p)=>{
    if(!values.length)return null;
    const s=[...values].sort((a,b)=>a-b);
    return round(s[Math.max(0,Math.ceil(p*s.length)-1)]);
  };
  const stats=x=>({n:x.length,p50:percentile(x,.5),p95:percentile(x,.95),p99:percentile(x,.99),p999:percentile(x,.999),max:x.length?round(Math.max(...x)):null});
  const trace=[];
  // Fixed shared workload across all experiments. Periodic stress is invented,
  // not Tesla telemetry. Each tick has one driving job and one optional UI slice.
  for(let k=0;k<N;k++){
    const stress=k%120>=80&&k%120<104;
    const drive=22+7*rand()+(stress?10:0);
    const ui=13+9*rand()+(stress?16:0)+(k%37===0?12:0);
    trace.push({stress,drive,ui});
  }
  function simulate(mode,late) {
    let driveFree=0,uiFree=0,sharedFree=0,nextPresent=0,partial=[],aborted=0,skipped=0,complete=0;
    const dr=[],stressDr=[],normalDr=[],wait=[],ages=[],oldAges=[],gaps=[];
    let previousPresent=null,displayed=0,scheduled=0,acceptedSlices=0,misses=0;
    const horizon=N*T;
    for(let k=0;k<N;k++){
      const t=k*T,{drive,ui,stress}=trace[k];
      // Conceptual UVE snapshot at t, not camera capture time.
      const shared=mode==="shared"||mode==="guarded";
      const start=Math.max(t,shared?sharedFree:driveFree),end=start+drive;
      if(shared)sharedFree=end; else driveFree=end;
      const response=end-t;
      dr.push(response);(stress?stressDr:normalDr).push(response);wait.push(start-t);
      if(response>deadline+1e-9)misses++;
      if(mode==="off")continue;
      const uiStart=shared?end:Math.max(t,uiFree);
      // A conservative bound on this model's UI service (13..22 + 16 stress + 12 burst).
      // The periodic burst is known to this toy scheduler; real workload bounds need measurement.
      // This model assumes the bound is correct; no real scheduler guarantee follows.
      const bound=22+(stress?16:0)+(k%37===0?12:0);
      if(mode==="guarded"&&uiStart+bound>(k+1)*T+1e-9){
        skipped++;
        if(partial.length){aborted++;partial=[];}
        continue;
      }
      const uiEnd=uiStart+ui;
      if(shared)sharedFree=uiEnd;else uiFree=uiEnd;
      acceptedSlices++;
      partial.push({feature:t,done:uiEnd});
      if(partial.length!==4)continue;
      complete++;
      const first=partial[0].feature,last=partial[3].feature;
      const chosen=late?last:first;
      const ready=partial[3].done;
      // Display slots aligned to a common ideal 36 Hz clock; do not fabricate
      // repeat frames during gaps. No prediction or pixel synthesis is modeled.
      const firstPresent=Math.max(nextPresent,Math.ceil((ready-1e-8)/F)*F);
      for(let j=0;j<8;j++){
        const present=firstPresent+j*F;
        scheduled++;
        if(present>=horizon-1e-8)continue;
        displayed++;
        ages.push(present-chosen);
        oldAges.push(present-first);
        if(previousPresent!==null)gaps.push(present-previousPresent);
        previousPresent=present;
      }
      nextPresent=firstPresent+8*F;
      partial=[];
    }
    return {mode,conditioning:mode==="off"?null:late?"latest_snapshot_tag":"first_snapshot_tag",
      ticks:N,horizon_s:round(horizon/1000),deadline_ms:deadline,drive_response_ms:stats(dr),
      stress_drive_response_ms:stats(stressDr),normal_drive_response_ms:stats(normalDr),
      drive_queue_wait_ms:stats(wait),drive_deadline_misses:misses,drive_deadline_miss_rate:round(misses/N),
      accepted_ui_slices:acceptedSlices,skipped_ui_slices:skipped,aborted_partial_chunks:aborted,
      incomplete_slices_at_end:partial.length,completed_chunks:complete,scheduled_frames:scheduled,
      displayed_new_frames_in_window:displayed,displayed_new_fps:round(displayed/(horizon/1000)),
      reference_feature_age_ms:stats(ages),oldest_chunk_feature_age_ms:stats(oldAges),display_gap_ms:stats(gaps),
      max_reference_travel_at_50kmh_m:ages.length?round(Math.max(...ages)*50/3600):null};
  }
  const scenarios=[simulate("off",false),simulate("isolated",false),simulate("shared",false),simulate("shared",true),simulate("guarded",true)];
  const [off,isolated,fixed,late,guarded]=scenarios;
  assert(Math.abs(4*T-8*F)<1e-9,"four feature periods equal eight frame slots");
  assert(off.drive_deadline_misses===0,"invented drive-only baseline meets deadline");
  assert(JSON.stringify(off.drive_response_ms)===JSON.stringify(isolated.drive_response_ms),"ideal isolated engine does not alter drive response");
  assert(fixed.drive_deadline_misses>0,"invented contended trace produces deadline misses");
  assert(JSON.stringify(fixed.drive_response_ms)===JSON.stringify(late.drive_response_ms),"changing tag alone cannot accelerate driving");
  assert(fixed.displayed_new_frames_in_window===late.displayed_new_frames_in_window,"tag changes do not increase frame output");
  assert(Math.abs(fixed.reference_feature_age_ms.p50-late.reference_feature_age_ms.p50-3*T)<1e-5,"late tag reduces reference age by three periods in model");
  assert(JSON.stringify(fixed.oldest_chunk_feature_age_ms)===JSON.stringify(late.oldest_chunk_feature_age_ms),"late tag does not remove oldest input age");
  assert(guarded.drive_deadline_misses===0,"bounded admission protects synthetic baseline in this trace");
  assert(guarded.skipped_ui_slices>0,"bounded admission sometimes defers visualization");
  assert(guarded.displayed_new_fps>0 && guarded.displayed_new_fps<fixed.displayed_new_fps,"guarded policy retains some frame coverage while trading throughput for isolation");
  assert(guarded.aborted_partial_chunks>0,"guarded policy records aborted chunks");
  for(const s of scenarios){
    assert(s.displayed_new_frames_in_window<=s.scheduled_frames,"display accounting "+s.mode+" "+s.conditioning);
    assert(s.accepted_ui_slices+s.skipped_ui_slices===(s.mode==="off"?0:N),"slice accounting "+s.mode+" "+s.conditioning);
    assert(s.completed_chunks*8===s.scheduled_frames,"chunk accounting "+s.mode+" "+s.conditioning);
    if(s.displayed_new_frames_in_window)assert(s.reference_feature_age_ms.p50>=0,"nonnegative feature age "+s.mode+" "+s.conditioning);
  }
  // Independent toy quantization experiment: quantize/dequantize logits, then
  // compute floating-point reference softmax. This is NOT TRIP's softmax.
  function softmax(a){const m=Math.max(...a),e=a.map(x=>Math.exp(x-m)),s=e.reduce((x,y)=>x+y,0);return e.map(x=>x/s);}
  function argmax(a){return a.reduce((best,x,i)=>x>a[best]?i:best,0);}
  const logits=[];
  for(let k=0;k<1500;k++){
    const amplitude=k%3===0?2:k%3===1?12:48;
    const a=Array.from({length:16},()=>amplitude*(2*rand()-1));
    if(k%5===0){a[0]=amplitude+.01;a[1]=amplitude;}
    logits.push(a);
  }
  function quant(scaleMode){
    let topFlips=0,clipped=0,values=0;
    const errors=[],kls=[];
    for(const a of logits){
      const scale=scaleMode==="adaptive"?Math.max(...a.map(Math.abs))/127||1:scaleMode;
      const q=a.map(x=>{const raw=Math.round(x/scale);values++;if(raw<-127||raw>127)clipped++;return Math.max(-127,Math.min(127,raw))*scale;});
      const p=softmax(a),h=softmax(q);
      if(argmax(a)!==argmax(q))topFlips++;
      errors.push(Math.max(...p.map((v,i)=>Math.abs(v-h[i]))));
      kls.push(Math.max(0,p.reduce((s,v,i)=>s+(v===0?0:v*Math.log(v/h[i])),0)));
    }
    return {scale:scaleMode,vectors:logits.length,logits:values,clipped,clip_rate:round(clipped/values),top1_changes:topFlips,top1_change_rate:round(topFlips/logits.length),max_probability_error:stats(errors),kl_p_to_q:stats(kls)};
  }
  const quantization=[quant(.0625),quant(.125),quant(.25),quant("adaptive")];
  assert(Math.abs(softmax([1000,1000,1000]).reduce((a,b)=>a+b,0)-1)<1e-12,"stable softmax sum");
  assert(softmax([1000,999])[0]>softmax([1000,999])[1],"stable softmax rank");
  assert(quantization[0].clipped>quantization[2].clipped,"larger fixed scale reduces clipping on invented logits");
  assert(quantization[3].clipped===0,"per-vector max-abs scale avoids clipping on this trace");
  assert(quantization.every(q=>q.max_probability_error.max<=1),"probability error bounded");
  // Independent timing arithmetic / geometry; these are not measured values.
  const externalMedians=[501,501,484,409];
  const externalMath={reported_medians_ms:externalMedians,absolute_drop_ms:92,relative_drop_pct:round(100*(501-409)/501),hypothetical_35pct_from_501_ms:round(501*.65),travel_m:[10,25,50,100].map(speed=>({speed_kmh:speed,at_501ms:round(speed*501/3600),at_409ms:round(speed*409/3600)}))};
  const geometry=[.1,.25,.5,1].map(degrees=>({yaw_error_deg:degrees,offset_m:[2,5,20,50].map(distance=>({distance_m:distance,lateral_m:round(distance*Math.tan(degrees*Math.PI/180))}))}));
  const computeGrid=[];
  for(const tokens of [256,1024,4096])for(const nfe of [1,2,4]){
    // Only hypothetical dense weights, 2 ops per MAC, all P active per token.
    // Not a model sizing estimate for Tesla. Attention and decoder costs excluded.
    const parameters=1e9,chunks_per_s=36/8;
    computeGrid.push({tokens,nfe,dense_weight_tops:round(2*parameters*tokens*nfe*chunks_per_s/1e12)});
  }
  assert(externalMath.relative_drop_pct>18&&externalMath.relative_drop_pct<19,"reported median arithmetic");
  assert(geometry[2].offset_m[2].lateral_m>0.17&&geometry[2].offset_m[2].lateral_m<0.18,"projection example");
  assert(computeGrid.length===9,"compute sensitivity grid");
  return {schema:"reality-view-educational-lab-v2",date:"2026-12-28",status:"synthetic assertions passed; not product validation",seed,assumptions:{ticks:N,feature_hz:18,display_hz:36,slices_per_chunk:4,frames_per_chunk:8,drive_deadline_ms:deadline,drive_ms:"22..29 plus 10 during periodic stress",ui_ms:"13..22 plus 16 during stress, plus 12 every 37 ticks",stress:"ticks 80..103 in each group of 120",percentile:"nearest rank",display:"ideal 36 Hz aligned slots, excludes frames beyond observation window",age:"reference UVE snapshot tag to display, NOT sensor-to-display or measured content age",guard:"admit only if a known mode-dependent synthetic bound (including the known periodic burst) fits before next tick",limitations:"no real model, rendering, SRAM/DRAM, power, hardware, vehicle, operating system, capture, real scheduler, or Tesla telemetry; late tag is not proof that information was incorporated"},scenarios,quantization,externalMath,geometry,computeGrid,tests:{count:tests.length,passed:tests.length,labels:tests}};
}
if (typeof module !== 'undefined') { module.exports = { runRealityViewLab }; if (require.main === module) console.log(JSON.stringify(runRealityViewLab(), null, 2)); }
