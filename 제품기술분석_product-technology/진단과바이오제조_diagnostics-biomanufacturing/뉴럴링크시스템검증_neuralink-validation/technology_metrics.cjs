"use strict";
// Offline numerical examples. Run: node technology_metrics.cjs
function run(){
  const checks=[]; function test(n,b){if(!b)throw new Error(n);checks.push({name:n,status:"PASS"});}
  function editDistance(a,b){let p=Array.from({length:b.length+1},(_,i)=>i);for(let i=1;i<=a.length;i++){const q=[i];for(let j=1;j<=b.length;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=q;}return p[b.length];}
  function wer(ref,hyp){return ref.length?editDistance(ref,hyp)/ref.length:null;}
  const words=s=>s.trim()?s.trim().split(/\s+/):[];
  const language={exact:wer(words("one two"),words("one two")),delete_negation:wer(words("I do not agree"),words("I do agree")),insertion_over_100:wer(words("yes"),words("yes extra extra")),empty_reference:wer([],words("hello"))};
  test("exact match",language.exact===0);test("negation deletion",language.delete_negation===0.25);test("WER can exceed 100 percent",language.insertion_over_100===2);test("zero reference undefined",language.empty_reference===null);
  const x=[[-10,-1],[-10,1],[10,-1],[10,1]];
  const variance=k=>x.reduce((s,r)=>s+r[k]**2,0)/x.length;
  const explained=variance(0)/(variance(0)+variance(1));
  const rmse=(fn)=>Math.sqrt(x.reduce((s,r)=>s+(fn(r)-r[1])**2,0)/x.length);
  const dimension={variance_axis_1:variance(0),variance_axis_2:variance(1),first_axis_explained:explained,constant_target_rmse:rmse(()=>0),second_axis_target_rmse:rmse(r=>r[1])};
  test("covariance zero",x.reduce((s,r)=>s+r[0]*r[1],0)===0);
  test("dominant variance not task information",explained>.99&&dimension.constant_target_rmse===1&&dimension.second_axis_target_rmse===0);
  const imaging={raw_bps:640*480*8*30,display_downsample_bps:32*32*8*30};test("image rate units",imaging.raw_bps===73728000&&imaging.display_downsample_bps===245760);
  // Three catalog tables with synthetic equipment records, no medical or personal data.
  const runs=[{id:"r1",lot:"A",revision:"v1"},{id:"r2",lot:"A",revision:"v1"},{id:"r3",lot:"B",revision:"v2"},{id:"r4",lot:"B",revision:"v2"}];
  const telemetry=[{id:"r1",valid:true,metric:1.1},{id:"r2",valid:false,metric:null},{id:"r3",valid:true,metric:0.9},{id:"r4",valid:true,metric:1.0}];
  const byId=new Map(telemetry.map(r=>[r.id,r]));
  const joined=runs.map(r=>({...r,measurement:byId.get(r.id)||null}));
  const catalog={joined_count:joined.length,valid_count:joined.filter(r=>r.measurement?.valid).length,invalid_count:joined.filter(r=>r.measurement&&!r.measurement.valid).length,missing_count:joined.filter(r=>!r.measurement).length,valid_mean:joined.filter(r=>r.measurement?.valid).reduce((a,r)=>a+r.measurement.metric,0)/3};
  test("left join preserves denominator",catalog.joined_count===4&&catalog.invalid_count===1);
  test("invalid is not zero",catalog.valid_count===3&&Math.abs(catalog.valid_mean-1)<1e-12);
  return {scope:"Generic synthetic offline examples only; no real neural signals, clinical data, devices or datarepo runtime.",checks,passed:checks.length,language,dimension,imaging,catalog};
}
console.log(JSON.stringify(run(), null, 2));
