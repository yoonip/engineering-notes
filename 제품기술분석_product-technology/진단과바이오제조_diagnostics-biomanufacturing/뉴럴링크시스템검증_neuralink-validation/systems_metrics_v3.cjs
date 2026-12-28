"use strict";
// Offline educational calculations. Run: node systems_metrics_v3.cjs
function run(){
 const checks=[];const close=(a,b,tol=1e-10)=>Math.abs(a-b)<tol;
 function test(name,ok){if(!ok)throw Error(name);checks.push({name,status:"PASS"});}
 // All examples concern imaginary screen tasks, industrial parts or generic numeric samples.
 function fitts(distance,width){return Number.isFinite(distance)&&Number.isFinite(width)&&distance>=0&&width>0?Math.log2(1+distance/width):null;}
 const pointing={wide:fitts(400,40),narrow:fitts(400,20),zero_distance:fitts(0,40),invalid_width:fitts(400,0)};
 test("narrower target increases nominal index",pointing.narrow>pointing.wide);
 test("zero distance nominal index",pointing.zero_distance===0);
 test("invalid width rejected",pointing.invalid_width===null);
 const reflection={gamma:0.1,s11_db:20*Math.log10(.1),reflected_power_fraction:.1**2,return_loss_db:-20*Math.log10(.1)};
 test("amplitude dB",close(reflection.s11_db,-20));
 test("reflected power fraction",close(reflection.reflected_power_fraction,.01));
 test("return loss positive",reflection.return_loss_db===20);
 const manufacturing={available_minutes:420,requested_parts:210,stages_minutes:[1.2,2.5,1.6],takt:420/210,ideal_steady_state_bottleneck_per_day:Math.floor(420/2.5),oee:.9*.95*.98};
 test("takt time",manufacturing.takt===2);
 test("steady state bottleneck bound",manufacturing.ideal_steady_state_bottleneck_per_day===168);
 test("OEE multiplicative example",close(manufacturing.oee,.8379));
 const confusion={true_bad_rejected:9,true_bad_accepted:1,true_good_rejected:3,true_good_accepted:87};
 const qc={...confusion,sensitivity:9/10,specificity:87/90,accepted_bad_fraction:1/88,accepted:88,total:100};
 test("inspection total accounting",Object.values(confusion).reduce((a,b)=>a+b,0)===100);
 test("accepted denominator",qc.accepted===confusion.true_bad_accepted+confusion.true_good_accepted);
 test("inspection sensitivity",close(qc.sensitivity,.9));
 test("residual defect fraction",close(qc.accepted_bad_fraction,1/88));
 const mean=a=>a.length?a.reduce((s,v)=>s+v,0)/a.length:null;
 const sessionRows=[{subject:"A",values:Array(100).fill(1)},{subject:"B",values:[0]},{subject:"C",values:[0]}];
 const weighted={observations:102,units:3,pooled:mean(sessionRows.flatMap(r=>r.values)),unit_mean:mean(sessionRows.map(r=>mean(r.values)))};
 test("pooled session weighting",close(weighted.pooled,100/102));
 test("equal subject weighting",close(weighted.unit_mean,1/3));
 test("observation count not unit count",weighted.observations!==weighted.units);
 // Ten planned synthetic tasks: 6 observed successes, 2 failures, 2 missing.
 const planned=10,observed=8,success=6,missing=planned-observed;
 const completion={planned,observed,success,missing,observed_only:success/observed,lower_bound:success/planned,upper_bound:(success+missing)/planned};
 test("observed success denominator",close(completion.observed_only,.75));
 test("worst case missing bounds",close(completion.lower_bound,.6)&&close(completion.upper_bound,.8));
 test("observed estimate within bounds",completion.lower_bound<=completion.observed_only&&completion.observed_only<=completion.upper_bound);
 // Latency stages: nonoverlapping rare slow samples.
 const samples=Array.from({length:100},(_,i)=>({a:i===0?100:1,b:i===1?100:1}));
 function percentile(xs,p){const ordered=[...xs].sort((a,b)=>a-b);return ordered[Math.ceil(ordered.length*p)-1];}
 const lat={n:100,stage_a_p99:percentile(samples.map(r=>r.a),.99),stage_b_p99:percentile(samples.map(r=>r.b),.99),end_to_end_p99:percentile(samples.map(r=>r.a+r.b),.99)};
 test("non-additive p99 counterexample",lat.stage_a_p99+lat.stage_b_p99===2&&lat.end_to_end_p99===101);
 const jobs={count:8,minutes_each:10,software_workers:4,software_ideal_minutes:Math.ceil(8/4)*10,one_station_minutes:8*10};
 test("resource bound",jobs.software_ideal_minutes===20&&jobs.one_station_minutes===80);
 const builds=[{id:"first",status:"FAIL"},{id:"retest",status:"PASS"},{id:"invalid",status:"INVALID"}];
 const execution={first_pass:0,retest_pass:1,attempts:builds.length,invalid:builds.filter(r=>r.status==="INVALID").length};
 test("initial failure preserved",builds[0].status==="FAIL"&&execution.first_pass===0&&execution.retest_pass===1);
 test("invalid not counted as success",execution.invalid===1);
 return {scope:"Offline generic engineering and synthetic statistical examples. No real BCI, medical device, patient data, RF test or clinical efficacy.",checks,passed:checks.length,pointing,reflection,manufacturing,qc,weighted,completion,lat,jobs,execution};
}
console.log(JSON.stringify(run(),null,2));
