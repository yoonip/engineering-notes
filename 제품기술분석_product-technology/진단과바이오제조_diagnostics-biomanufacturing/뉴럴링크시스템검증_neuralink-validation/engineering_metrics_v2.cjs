"use strict";
// Offline educational tests; node engineering_metrics_v2.cjs
function run(){
 const checks=[]; const near=(a,b)=>Math.abs(a-b)<1e-9;function test(name,ok){if(!ok)throw Error(name);checks.push({name,status:"PASS"});}
 function capability(lsl,usl,mean,sd){if(![lsl,usl,mean,sd].every(Number.isFinite)||usl<=lsl||sd<=0)return null;return {cp:(usl-lsl)/(6*sd),cpk:Math.min(usl-mean,mean-lsl)/(3*sd)};}
 const centered=capability(90,110,100,2),shifted=capability(90,110,106,2);
 test("centered capability",near(centered.cp,5/3)&&near(centered.cpk,5/3));
 test("same Cp different Cpk",near(shifted.cp,centered.cp)&&near(shifted.cpk,2/3));
 test("undefined zero variance",capability(90,110,100,0)===null);
 const yieldProbability=0.95**3*0.98;test("three die conditional yield",near(yieldProbability,.8402275));
 function km(rows){
   if(rows.some(r=>!Number.isFinite(r.time)||r.time<0||typeof r.event!=="boolean"))throw Error("invalid observation");
   let atRisk=rows.length,s=1;const curve=[];
   for(const t of [...new Set(rows.map(r=>r.time))].sort((a,b)=>a-b)){
     const group=rows.filter(r=>r.time===t),d=group.filter(r=>r.event).length,c=group.length-d;
     if(d)s*=1-d/atRisk;
     curve.push({time:t,at_risk:atRisk,events:d,censored:c,survival:s});
     atRisk-=group.length;
   }
   return curve;
 }
 const records=[{time:2,event:true},{time:3,event:false},{time:4,event:true},{time:4,event:true},{time:4,event:false},{time:6,event:false}];
 const survival=km(records);
 test("first event uses full risk set",near(survival[0].survival,5/6));
 test("censor does not count as event",survival[1].events===0&&near(survival[1].survival,5/6));
 test("tied events and censor",survival[2].at_risk===4&&survival[2].events===2&&near(survival[2].survival,5/12));
 test("all censored leaves curve at one",km([{time:3,event:false},{time:4,event:false}]).every(r=>r.survival===1));
 test("survival nonincreasing",survival.every((r,i)=>i===0||r.survival<=survival[i-1].survival));
 function queue(arrivals,capacity,service){
  let q=0,completed=0,dropped=0,peak=0,produced=0;const trace=[];
  for(const n of arrivals){produced+=n;const accepted=Math.min(capacity-q,n);dropped+=n-accepted;q+=accepted;peak=Math.max(q,peak);const done=Math.min(q,service);q-=done;completed+=done;trace.push(q);}
  return {produced,completed,dropped,remaining:q,peak,trace};
 }
 const stable=queue([2,2,2,2],5,2),burst=queue([9,0,0,0],5,2),overload=queue(Array(10).fill(5),8,4);
 test("balanced queue complete",stable.completed===8&&stable.dropped===0&&stable.remaining===0);
 test("burst overflow despite low average",burst.produced===9&&burst.completed===5&&burst.dropped===4);
 test("sustained overload accounting",overload.completed===40&&overload.dropped===6&&overload.remaining===4);
 test("conservation for all queues",[stable,burst,overload].every(r=>r.produced===r.completed+r.dropped+r.remaining));
 const fs=1000;const maxDiff=Math.max(...Array.from({length:100},(_,i)=>Math.abs(Math.cos(2*Math.PI*700*i/fs)-Math.cos(2*Math.PI*300*i/fs))));
 test("aliasing example",maxDiff<1e-10);
 function classification(tp,fp,fn){const precision=tp+fp?tp/(tp+fp):null,recall=tp+fn?tp/(tp+fn):null;return {precision,recall,f1:precision===null||recall===null?null:precision+recall===0?0:2*precision*recall/(precision+recall)};}
 const metrics=classification(90,30,10);test("precision recall F1",near(metrics.precision,.75)&&near(metrics.recall,.9)&&near(metrics.f1,9/11));test("empty classification denominator",classification(0,0,0).f1===null);
 const power={baseline_normalized:1,scaled_voltage_normalized:.9**2};test("ideal dynamic power voltage squared",near(power.scaled_voltage_normalized,.81));
 const utilization=1/10+2/20+5/50;test("periodic job utilization",near(utilization,.3));
 return {scope:"Offline generic industrial statistics and synthetic digital signals; no Neuralink device, neural data, medical decisions or patient data.",checks,passed:checks.length,capability:{centered,shifted},three_die_conditional_yield:yieldProbability,kaplan_meier:{records,curve:survival},queue:{stable,burst,overload},aliasing:{sample_rate_hz:fs,frequency_a_hz:700,frequency_b_hz:300,max_sample_difference:maxDiff},classification:metrics,power,utilization};
}
console.log(JSON.stringify(run(),null,2));
