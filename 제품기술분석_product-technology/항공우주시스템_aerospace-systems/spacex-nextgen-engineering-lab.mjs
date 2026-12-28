// SpaceX next-generation engineering study: offline consumer product arithmetic and fictional terrestrial electronics data.
// Node.js 18+; no device access, network, dependencies, or spacecraft simulation.
// Power range midpoints are not measured mean consumption. Synthetic quality/record data are not SpaceX results.
const specs = {
  "observedDate": "2026-12-28",
  "source": "https://starlink.com/us/support/article/5465736f-fa8d-3ac1-dd3a-7a259d12fa8d",
  "v4": {
    "dishKg": 2.9,
    "avgWRange": [
      75,
      100
    ]
  },
  "v5": {
    "dishKg": 1.1,
    "avgWRange": [
      35,
      50
    ]
  }
};

function assert(ok,msg){if(!ok)throw new Error(msg);}

function nonnegative(x){return typeof x==="number"&&Number.isFinite(x)&&x>=0;}

function midpoint(range){assert(Array.isArray(range)&&range.length===2&&range.every(nonnegative)&&range[0]<=range[1],"invalid range");return (range[0]+range[1])/2;}

function decrease(oldValue,newValue){assert(nonnegative(oldValue)&&oldValue>0&&nonnegative(newValue),"invalid comparison");return 1-newValue/oldValue;}

function energyKWh(watts,hours){assert(nonnegative(watts)&&nonnegative(hours),"invalid power or time");return watts*hours/1000;}

function packageQuality(total,firstPass,recovered){assert([total,firstPass,recovered].every(Number.isSafeInteger)&&total>0&&firstPass>=0&&recovered>=0&&firstPass+recovered<=total,"invalid package counts");return {firstPassYield:firstPass/total,finalYield:(firstPass+recovered)/total,goodUnits:firstPass+recovered,rejected:total-firstPass-recovered};}

function costPerGood(totalCost,goodUnits){assert(nonnegative(totalCost)&&Number.isSafeInteger(goodUnits)&&goodUnits>0,"invalid cost denominator");return totalCost/goodUnits;}

function rooflineExample(gflops,gbps,flopPerByte){assert([gflops,gbps,flopPerByte].every(nonnegative),"invalid rating");return Math.min(gflops,gbps*flopPerByte);}

function summarizeRecords(records){assert(Array.isArray(records)&&records.length>0,"records required");const counts={valid:0,corrected:0,detectedUncorrectable:0,verifiedMismatch:0,unobserved:0};const ids=new Set();for(const r of records){assert(r&&typeof r.id==="string"&&r.id.length>0&&!ids.has(r.id),"duplicate or invalid record id");ids.add(r.id);assert(Object.hasOwn(counts,r.status),"invalid status");counts[r.status]++;}const observed=records.length-counts.unobserved;return {total:records.length,observed,counts,observedFraction:observed/records.length,verifiedMismatchFractionAmongObserved:observed===0?null:counts.verifiedMismatch/observed};}

function near(a,b){return Math.abs(a-b)<1e-9;}

function run(s){
 const v4=midpoint(s.v4.avgWRange),v5=midpoint(s.v5.avgWRange);
 const q=packageQuality(1000,920,30);
 const examples={energyKWh:energyKWh(175,2),package:q,costPerGood:costPerGood(1900,q.goodUnits),rooflineGflops:rooflineExample(100,10,2),recordSummary:summarizeRecords([{id:"L1",status:"valid"},{id:"L2",status:"valid"},{id:"L3",status:"corrected"},{id:"L4",status:"detectedUncorrectable"},{id:"L5",status:"verifiedMismatch"},{id:"L6",status:"unobserved"}])};
 const comparison={dishMassDecrease:decrease(s.v4.dishKg,s.v5.dishKg),v4PowerRangeMidpointW:v4,v5PowerRangeMidpointW:v5,powerMidpointDecrease:decrease(v4,v5)};
 let passed=0;
 function check(x,name){assert(x,"FAIL: "+name);passed++;}
 function reject(fn,name){let threw=false;try{fn();}catch(e){threw=true;}check(threw,name);}
 check(near(comparison.dishMassDecrease,1-1.1/2.9),"mass ratio");check(v4===87.5&&v5===42.5,"range midpoints");check(near(comparison.powerMidpointDecrease,45/87.5),"midpoint reduction");
 reject(()=>midpoint([100,75]),"reversed range");reject(()=>midpoint([0,Infinity]),"infinite range");reject(()=>decrease(0,1),"zero base");
 check(near(examples.energyKWh,.35),"W to kWh");reject(()=>energyKWh(-1,1),"negative input");
 check(near(q.firstPassYield,.92),"FPY");check(near(q.finalYield,.95),"final yield");check(q.goodUnits===950&&q.rejected===50,"count balance");reject(()=>packageQuality(1000,920,100),"invalid counts");reject(()=>packageQuality(0,0,0),"no units");
 check(examples.costPerGood===2,"cost per good unit");reject(()=>costPerGood(1900,0),"zero good units");
 check(examples.rooflineGflops===20,"memory-limited toy model");check(rooflineExample(100,10,20)===100,"compute-limited toy model");reject(()=>rooflineExample(100,-1,2),"invalid bandwidth");
 const r=examples.recordSummary;check(r.total===6&&r.observed===5,"unobserved distinct");check(r.counts.verifiedMismatch===1&&r.counts.corrected===1,"outcome classes");check(near(r.verifiedMismatchFractionAmongObserved,.2),"observed denominator");check(summarizeRecords([{id:"X",status:"unobserved"}]).verifiedMismatchFractionAmongObserved===null,"no denominator");reject(()=>summarizeRecords([{id:"X",status:"valid"},{id:"X",status:"valid"}]),"duplicate records");reject(()=>summarizeRecords([{id:"X",status:"unknown"}]),"undefined status");reject(()=>summarizeRecords([]),"empty records");
 return {scope:"Public consumer terminal rating arithmetic and fictional terrestrial electronics data only; no spacecraft or network testing.",comparison,examples,selfTests:{passed,failed:0}};
}

console.log(JSON.stringify(run(specs),null,2));
