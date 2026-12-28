// Independent SpaceX industrial connectivity evidence exercise.
// Node.js 18+, no network requests, hardware access, account data, or third-party dependencies.
// Synthetic downtime/observation data are NOT Starlink's actual outage logs or SLA terms.
const snapshot = {
  "date": "2026-12-28T03:03:00-06:00",
  "source": "https://starlinktracker.united.com/program/starlink",
  "reportedTotal": 809,
  "regional": 358,
  "narrowbody": 437,
  "widebody": 14,
  "reportedFleetCompletionPct": 53,
  "reportedDailyFlightPct": 57
};

function requireValid(ok,message){if(!ok)throw new Error(message);}

function finite(x){return typeof x==="number"&&Number.isFinite(x);}

function close(a,b){return Math.abs(a-b)<1e-9;}

function fleetSummary(s){const keys=["regional","narrowbody","widebody"];requireValid([s.reportedTotal,...keys.map(k=>s[k])].every(x=>Number.isSafeInteger(x)&&x>=0)&&s.reportedTotal>0,"invalid fleet count");const sum=keys.reduce((a,k)=>a+s[k],0);requireValid(sum===s.reportedTotal,"fleet total mismatch");return {total:sum,shares:Object.fromEntries(keys.map(k=>[k,s[k]/sum])),reportedFleetCompletionPct:s.reportedFleetCompletionPct,reportedDailyFlightPct:s.reportedDailyFlightPct};}

function budgetMinutes(days,target){requireValid(finite(days)&&days>0&&finite(target)&&target>=0&&target<=100,"invalid period or target");return days*1440*(100-target)/100;}

function unionIntervals(intervals,start,end){requireValid(finite(start)&&finite(end)&&end>start&&Array.isArray(intervals),"invalid observation window");const clipped=[];for(const iv of intervals){requireValid(Array.isArray(iv)&&iv.length===2&&iv.every(finite)&&iv[1]>=iv[0],"invalid interval");const left=Math.max(start,iv[0]),right=Math.min(end,iv[1]);if(right>left)clipped.push([left,right]);}clipped.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);const merged=[];for(const iv of clipped){const last=merged[merged.length-1];if(last&&iv[0]<=last[1])last[1]=Math.max(last[1],iv[1]);else merged.push([...iv]);}return {merged,duration:merged.reduce((a,iv)=>a+iv[1]-iv[0],0),window:end-start};}

function availabilityBounds(records){requireValid(Array.isArray(records)&&records.length>0,"no observations");const counts={up:0,down:0,unknown:0};let total=0;const ids=new Set();for(const r of records){requireValid(r&&typeof r.id==="string"&&r.id.length>0&&!ids.has(r.id)&&Object.hasOwn(counts,r.state)&&finite(r.minutes)&&r.minutes>0,"invalid observation");ids.add(r.id);counts[r.state]+=r.minutes;total+=r.minutes;}const observed=counts.up+counts.down;return {counts,total,coverage:observed/total,observedAvailability:observed?counts.up/observed:null,lowerBound:counts.up/total,upperBound:(counts.up+counts.unknown)/total};}

function run(s){
 const fleet=fleetSummary(s),budgets=[99,99.9,99.99,99.999].map(target=>({target,minutes:budgetMinutes(30,target)}));
 const intervals=[[10,20],[18,25]],union=unionIntervals(intervals,0,60),obs=availabilityBounds([{id:"A",state:"up",minutes:50},{id:"B",state:"down",minutes:5},{id:"C",state:"unknown",minutes:5}]);
 let passed=0;function check(ok,n){requireValid(ok,"FAIL: "+n);passed++;}function rejects(fn,n){let fail=false;try{fn();}catch(e){fail=true;}check(fail,n);}
 check(fleet.total===809,"verified public count");check(close(Object.values(fleet.shares).reduce((a,b)=>a+b,0),1),"shares");check(close(fleet.shares.regional,358/809),"regional share");check(close(fleet.shares.narrowbody,437/809),"narrowbody share");check(close(fleet.shares.widebody,14/809),"widebody share");rejects(()=>fleetSummary({...s,reportedTotal:808}),"mismatched count");rejects(()=>fleetSummary({...s,regional:-1}),"negative count");
 check(close(budgets[0].minutes,432),"99%");check(close(budgets[1].minutes,43.2),"99.9%");check(close(budgets[2].minutes,4.32),"99.99%");check(close(budgets[3].minutes,.432),"99.999%");check(budgetMinutes(30,100)===0,"100%");rejects(()=>budgetMinutes(30,100.1),"invalid target");rejects(()=>budgetMinutes(-1,99),"invalid duration");
 check(union.duration===15,"overlap union");check(union.merged.length===1&&union.merged[0][0]===10&&union.merged[0][1]===25,"merged range");check(unionIntervals([[-5,5],[58,70]],0,60).duration===7,"clipping");check(unionIntervals([[2,4],[2,4]],0,10).duration===2,"duplicates");check(unionIntervals([[1,2],[2,3]],0,4).duration===2,"adjacent");check(unionIntervals([],0,10).duration===0,"empty incidents");check(unionIntervals([[20,21]],0,10).duration===0,"outside window");rejects(()=>unionIntervals([[5,4]],0,10),"reversed interval");rejects(()=>unionIntervals([[1,2]],1,1),"zero observation window");
 check(obs.total===60&&obs.counts.unknown===5,"missing is distinct");check(close(obs.coverage,55/60),"coverage");check(close(obs.observedAvailability,50/55),"conditional observed availability");check(close(obs.lowerBound,50/60)&&close(obs.upperBound,55/60),"missing bounds");check(availabilityBounds([{id:"x",state:"unknown",minutes:10}]).observedAvailability===null,"no known observations");rejects(()=>availabilityBounds([{id:"x",state:"up",minutes:1},{id:"x",state:"up",minutes:2}]),"duplicate observation");rejects(()=>availabilityBounds([{id:"x",state:"normal",minutes:1}]),"unknown state");rejects(()=>availabilityBounds([{id:"x",state:"up",minutes:0}]),"zero duration");
 return {scope:"Public airline fleet count arithmetic; synthetic local interval and observation data. Not actual airline or Starlink service, or a contractual SLA determination.",snapshot:s,fleet,synthetic:{budgets,overlap:union,observation:obs},selfTests:{passed,failed:0}};
}

console.log(JSON.stringify(run(snapshot),null,2));
