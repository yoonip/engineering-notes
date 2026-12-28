// Reality View offline evidence lab — no Tesla hardware or data.
// Run: node tesla-reality-view-evidence-lab.js
function runRealityViewEvidenceLab() {
  "use strict";
  // Offline synthetic records only. This program does not interact with vehicles,
  // external networks, proprietary software, or actual Tesla devices.
  const seed = 20261228;
  let rng = seed >>> 0;
  const random = () => { rng = (Math.imul(1664525,rng)+1013904223)>>>0; return rng/4294967296; };
  const tests = [];
  const check = (condition,name) => { if (!condition) throw new Error(name); tests.push(name); };
  const rnd = x => x === null ? null : Math.round(x*1e6)/1e6;
  function summary(values) {
    if (!values.length) return {n:0,p50:null,p95:null,p99:null,p999:null,max:null};
    const s = values.slice().sort((a,b)=>a-b);
    const q = p => rnd(s[Math.ceil(p*s.length)-1]);
    return {n:s.length,p50:q(.5),p95:q(.95),p99:q(.99),p999:q(.999),max:rnd(s[s.length-1])};
  }

  // A: Clock alignment across a modeled reset.
  // Values are milliseconds. No measured oscillator characteristics.
  const clocks=[
    {camera:"A",epoch:0,origin:0,offset:12,ppm:100},
    {camera:"B",epoch:0,origin:0,offset:-8,ppm:-80},
    {camera:"A",epoch:1,origin:300000,offset:4,ppm:120},
    {camera:"B",epoch:1,origin:300000,offset:-5,ppm:-60}
  ];
  const local=(cfg,t)=>cfg.offset+(t-cfg.origin)*(1+cfg.ppm/1e6);
  function fit(samples){
    let x=0,y=0;
    for(const [a,b] of samples){x+=a;y+=b;}
    x/=samples.length;y/=samples.length;
    let xx=0,xy=0;
    for(const [a,b] of samples){xx+=(a-x)**2;xy+=(a-x)*(b-y);}
    const slope=xy/xx;
    return {slope,intercept:y-slope*x};
  }
  const fits=new Map(),clockReports=[];
  for(const cfg of clocks){
    const anchors=[];
    for(let t=cfg.origin;t<cfg.origin+300000;t+=10000)
      anchors.push([local(cfg,t)+(random()-.5)*.4,t]);
    const model=fit(anchors);
    fits.set(cfg.camera+":"+cfg.epoch,model);
    const rawErrors=[],offsetOnlyErrors=[],correctedErrors=[];
    // Disjoint interstitial evaluation times; this is an offline calibrated model,
    // not a streaming synchronization algorithm or an IEEE protocol test.
    for(let t=cfg.origin+500;t<cfg.origin+300000;t+=1000){
      const stamp=local(cfg,t);
      rawErrors.push(Math.abs(cfg.origin+stamp-t));
      offsetOnlyErrors.push(Math.abs(cfg.origin+stamp-anchors[0][0]-t));
      correctedErrors.push(Math.abs(model.intercept+model.slope*stamp-t));
    }
    clockReports.push({camera:cfg.camera,epoch:cfg.epoch,assumed_ppm:cfg.ppm,assumed_offset_ms:cfg.offset,
      anchors:anchors.length,holdout:correctedErrors.length,
      estimated_ppm:rnd((1/model.slope-1)*1e6),
      raw_abs_error_ms:summary(rawErrors),offset_only_abs_error_ms:summary(offsetOnlyErrors),
      calibrated_abs_error_ms:summary(correctedErrors)});
    check(Math.max(...correctedErrors)<.5,`clock ${cfg.camera}/${cfg.epoch}: holdout max < synthetic 0.5ms`);
    check(summary(offsetOnlyErrors).p99>summary(correctedErrors).p99,`clock ${cfg.camera}/${cfg.epoch}: drift model improves p99`);
  }
  const wrongEpoch=clocks[2],exampleT=310000,wrongFit=fits.get("A:0"),rightFit=fits.get("A:1");
  const stamp=local(wrongEpoch,exampleT);
  const epochExample={reference_ms:exampleT,local_stamp_ms:rnd(stamp),
    wrong_epoch_abs_error_ms:rnd(Math.abs(wrongFit.intercept+wrongFit.slope*stamp-exampleT)),
    correct_epoch_abs_error_ms:rnd(Math.abs(rightFit.intercept+rightFit.slope*stamp-exampleT))};
  check(epochExample.wrong_epoch_abs_error_ms>290000,"old clock fit is invalid after modeled reset");
  check(epochExample.correct_epoch_abs_error_ms<.5,"epoch-aware fit resolves modeled reset");

  // B: Record transport integrity with CRC-32/ISO-HDLC of canonical little-endian data.
  // Educational software record format, not Tesla DMA or wire protocol.
  function crc32(bytes) {
    let crc=0xffffffff;
    for(const byte of bytes){
      crc=(crc^byte)>>>0;
      for(let bit=0;bit<8;bit++)crc=((crc>>>1)^((crc&1)?0xedb88320:0))>>>0;
    }
    return (crc^0xffffffff)>>>0;
  }
  function payloadBytes(p){
    return p.flatMap(v=>[v&255,(v>>>8)&255,(v>>>16)&255,(v>>>24)&255]);
  }
  check(crc32(Array.from("123456789",c=>c.charCodeAt(0)))===0xcbf43926,"CRC-32 standard check vector");
  const requiredVersion=3,requiredEpoch=2,ageLimit=500; // teaching values, not Tesla requirements.
  function record(seq) {
    const captured=seq*25;
    const payload=[seq>>>0,(seq^0xa5a5a5a5)>>>0,Math.imul(seq,2654435761)>>>0,0x11223344];
    return {seq,epoch:requiredEpoch,version:requiredVersion,capture_ms:captured,display_ms:captured+120,payload,crc:crc32(payloadBytes(payload))};
  }
  function verifyRecord(r,expectedSeq){
    const reasons=[];
    if(r.epoch!==requiredEpoch)reasons.push("epoch");
    if(r.version!==requiredVersion)reasons.push("version");
    if(r.seq!==expectedSeq)reasons.push("sequence");
    if(!Array.isArray(r.payload)||r.payload.length!==4||r.payload.some(v=>!Number.isInteger(v)||v<0||v>0xffffffff))
      reasons.push("payload_shape");
    else if(crc32(payloadBytes(r.payload))!==r.crc)reasons.push("crc");
    if(!Number.isFinite(r.capture_ms)||!Number.isFinite(r.display_ms)||r.display_ms<r.capture_ms)
      reasons.push("timestamp_order");
    else if(r.display_ms-r.capture_ms>ageLimit)reasons.push("stale");
    return reasons;
  }
  const mutations=[
    {name:"epoch",apply:r=>{r.epoch=1;}},
    {name:"version",apply:r=>{r.version=4;}},
    {name:"sequence",apply:r=>{r.seq-=1;}},
    {name:"crc",apply:r=>{r.payload[2]=(r.payload[2]^1)>>>0;}},
    {name:"payload_shape",apply:r=>{r.payload.pop();}},
    {name:"timestamp_order",apply:r=>{r.display_ms=r.capture_ms-1;}},
    {name:"stale",apply:r=>{r.display_ms=r.capture_ms+501;}}
  ];
  const count=129600; // 1h * 36 slots/s, no actual wall-clock soak.
  const byFault=Object.fromEntries(mutations.map(x=>[x.name,{injected:0,detected:0,unexpected_reasons:0}]));
  let good=0,falsePositive=0,injected=0,missed=0;
  for(let seq=0;seq<count;seq++){
    const r=record(seq);
    if(seq%997===0){
      const fault=mutations[(seq/997)%mutations.length];
      fault.apply(r);
      const found=verifyRecord(r,seq);
      const stats=byFault[fault.name];
      injected++;stats.injected++;
      if(found.includes(fault.name))stats.detected++;else missed++;
      stats.unexpected_reasons+=found.filter(x=>x!==fault.name).length;
    }else{
      good++;
      if(verifyRecord(r,seq).length)falsePositive++;
    }
  }
  for(const [name,s] of Object.entries(byFault))
    check(s.injected>0&&s.detected===s.injected&&s.unexpected_reasons===0,`transport ${name}: all single-fault fixtures identified`);
  check(good+injected===count,"transport count conservation");
  check(missed===0&&falsePositive===0,"transport zero misses/false positives for listed fixture classes");
  // Stream-level sequence checks distinguish duplicates, reordering and gaps.
  // Observe simple ordered stream; no recovery, retransmission or live I/O.
  function auditSequence(items){
    let high=-1,missing=0,duplicates=0,reordered=0;
    const seen=new Set();
    for(const seq of items){
      if(seen.has(seq)){duplicates++;continue;}
      seen.add(seq);
      if(seq<high){reordered++;continue;}
      if(seq>high+1)missing+=seq-high-1;
      high=seq;
    }
    return {missing_at_arrival:missing,duplicate:duplicates,reordered,final_missing:high+1-seen.size};
  }
  const sequenceFixture=auditSequence([0,1,3,3,2,5]);
  check(sequenceFixture.missing_at_arrival===2&&sequenceFixture.duplicate===1&&sequenceFixture.reordered===1&&sequenceFixture.final_missing===1,
    "stream distinguishes temporary gap, recovered order, duplicate, final missing");
  // A checksum detects accidental corruption, not semantic truth or authenticity.
  const wrongButConsistent=record(88);
  wrongButConsistent.payload[1]=0;
  wrongButConsistent.crc=crc32(payloadBytes(wrongButConsistent.payload));
  check(verifyRecord(wrongButConsistent,88).length===0,
    "valid checksum alone does not prove payload semantics");

  // C: Semantic freshness versus timestamp freshness.
  // Synthetic two-state object, ground truth at every display slot.
  const fps=36,featureHz=18,horizonS=200,dt=1000/fps,T=1000/featureHz;
  const eventOn=ms=>ms>=0&&(Math.floor(ms)%5000>=1000)&&(Math.floor(ms)%5000<3000);
  function experiment(name,contentDelay,tagDelay,drop){
    const ages=[],tagAges=[],onsetDelays=[];
    let tp=0,fp=0,fn=0,tn=0,unknown=0,unknownPositive=0,valid=0,longest=0,run=0;
    const responded=new Set();
    for(let i=0;i<horizonS*fps;i++){
      const t=i*dt,truth=eventOn(t+1e-6);
      const source=Math.floor((t-contentDelay+1e-7)/T)*T;
      const tag=Math.floor((t-tagDelay+1e-7)/T)*T;
      const unavailable=source<0||(drop&&((Math.floor(t+1e-6)%5000)>=1000&&(Math.floor(t+1e-6)%5000)<2000));
      if(unavailable){
        unknown++;if(truth)unknownPositive++;
        run++;longest=Math.max(longest,run);continue;
      }
      valid++;run=0;
      ages.push(t-source);tagAges.push(t-tag);
      const prediction=eventOn(source+1e-6);
      if(truth&&prediction){
        tp++;
        const id=Math.floor(t/5000);
        if(!responded.has(id)){responded.add(id);onsetDelays.push(t-(id*5000+1000));}
      }else if(truth){fn++;}
      else if(prediction){fp++;}
      else{tn++;}
    }
    const total=horizonS*fps;
    return {name,content_delay_assumption_ms:contentDelay,tag_delay_assumption_ms:tagDelay,
      slots:total,valid,unknown,unknown_positive:unknownPositive,coverage:rnd(valid/total),
      tp,fp,fn,tn,conditional_recall:rnd(tp/(tp+fn)),availability_adjusted_recall:rnd(tp/(tp+fn+unknownPositive)),
      precision:rnd(tp/(tp+fp)),longest_unavailable_ms:rnd(longest*dt),
      actual_source_age_ms:summary(ages),reported_tag_age_ms:summary(tagAges),
      event_onset_response_ms:summary(onsetDelays),events_responded:responded.size,total_events:40};
  }
  const semantic=[
    experiment("old_content_old_tag",500,500,false),
    experiment("old_content_new_tag",500,200,false),
    experiment("newer_content_new_tag",400,400,false),
    experiment("old_content_with_periodic_gaps",500,500,true)
  ];
  const [old,retag,newer,gapped]=semantic;
  check(old.tp===retag.tp&&old.fp===retag.fp&&old.fn===retag.fn&&old.tn===retag.tn,"retagging does not improve semantic confusion counts");
  check(retag.reported_tag_age_ms.p50<old.reported_tag_age_ms.p50,"retagging alone improves apparent metadata age");
  check(retag.actual_source_age_ms.p50===old.actual_source_age_ms.p50,"retagging does not improve content age");
  check(newer.event_onset_response_ms.p50<old.event_onset_response_ms.p50,"actual source update improves synthetic event response");
  check(gapped.coverage<old.coverage&&gapped.availability_adjusted_recall<gapped.conditional_recall,
    "conditional recall masks unavailable positive observations");
  for(const s of semantic){
    check(s.tp+s.fp+s.fn+s.tn+s.unknown===s.slots,`semantic ${s.name}: slot count conservation`);
    check(s.events_responded===40,`semantic ${s.name}: responds to all synthetic events`);
  }

  // D: Stereo geometry sensitivity, independent pinhole example.
  const focalPx=900,baselineM=.2;
  const depthGrid=[];
  for(const distance of [2,5,10,20,40,60]){
    const disparity=focalPx*baselineM/distance;
    const row={distance_m:distance,ideal_disparity_px:rnd(disparity),errors:[]};
    for(const delta of [.25,.5,1]){
      const near=focalPx*baselineM/(disparity+delta),far=focalPx*baselineM/(disparity-delta);
      row.errors.push({abs_disparity_error_px:delta,near_depth_m:rnd(near),far_depth_m:rnd(far),
        worst_abs_depth_error_m:rnd(Math.max(distance-near,far-distance)),linearized_abs_depth_error_m:rnd(distance**2*delta/(focalPx*baselineM))});
    }
    depthGrid.push(row);
  }
  check(depthGrid[5].errors[1].worst_abs_depth_error_m>depthGrid[0].errors[1].worst_abs_depth_error_m,
    "disparity error grows with distance in pinhole model");
  check(depthGrid.every(r=>r.errors.every(x=>x.near_depth_m<r.distance_m&&x.far_depth_m>r.distance_m)),
    "depth interval brackets reference for positive disparities");
  // E: confidence bounds for zero failures and planning required trial counts.
  function zeroFailUpper(n,alpha=.05){return -Math.expm1(Math.log(alpha)/n);}
  const reliability=[100,1000,10000,100000,1000000].map(n=>({trials:n,zero_fail_95pct_upper:rnd(zeroFailUpper(n)),upper_ppm:rnd(zeroFailUpper(n)*1e6)}));
  const trialPlan=[1e-3,1e-4,1e-5,1e-6].map(p=>({target_failure_probability:p,min_independent_zero_failure_trials:Math.ceil(Math.log(.05)/Math.log1p(-p))}));
  for(const x of trialPlan){
    check(zeroFailUpper(x.min_independent_zero_failure_trials)<=x.target_failure_probability+1e-15,
      `zero failure planning bound ${x.target_failure_probability}`);
    check(zeroFailUpper(x.min_independent_zero_failure_trials-1)>x.target_failure_probability,
      `zero failure planning minimal N ${x.target_failure_probability}`);
  }

  return {schema:"reality-view-evidence-lab-v1",date:"2026-12-28",seed,
    status:"offline synthetic assertions passed; no Tesla product or safety validation",
    limitations:[
      "All clock parameters, faults, data, display content and limits are invented teaching inputs.",
      "Clock fits use offline anchors, not a real synchronization protocol or online estimator.",
      "The transport run is 129600 sequential records, not a wall-clock one-hour soak; it excludes concurrent DMA, cache, hardware, and actual payload semantics.",
      "The semantic model is a binary event, not real images or a neural model; tag age is not pixel provenance.",
      "The stereo model is an ideal pinhole example and does not assert Tesla uses stereo disparity.",
      "Binomial confidence bounds assume independent identically distributed trials; synthetic counts cannot be used as fleet exposure."
    ],
    clock:{anchor_noise_assumption_ms:"uniform +/-0.2",reports:clockReports,epochExample},
    transport:{records:count,nominal_equivalent_slots_at_36fps_s:count/36,good,injected,missed,falsePositive,
      byFault,sequenceFixture,semantic_counterexample:"CRC and metadata consistency can pass even when payload meaning is wrong"},
    semantic:{duration_s:horizonS,feature_hz:featureHz,display_hz:fps,cases:semantic},
    geometry:{focal_px:focalPx,baseline_m:baselineM,depthGrid},
    reliability:{zeroFailureConfidence:.95,table:reliability,trialPlan},
    tests:{count:tests.length,passed:tests.length,labels:tests}
  };
}
if (typeof module !== 'undefined') { module.exports = {runRealityViewEvidenceLab}; if (require.main === module) console.log(JSON.stringify(runRealityViewEvidenceLab(),null,2)); }
