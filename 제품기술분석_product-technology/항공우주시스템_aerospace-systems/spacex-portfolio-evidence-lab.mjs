// Independent public specification arithmetic and fictional data-quality exercises.
// Node.js 18+, no external libraries, hardware, network or flight models.
// Sources: official SpaceX vehicle pages and Starlink V3 update (see portfolio report).
// Counts and nominal device ratings are not actual customer throughput.
const specs = {
  "date": "2026-12-28",
  "falcon9": {
    "leoKg": 22800,
    "gtoKg": 8300
  },
  "falconHeavy": {
    "leoKg": 63800,
    "gtoKg": 26700
  },
  "dragon": {
    "pressurizedM3": 9.3,
    "trunkM3": 37,
    "launchKg": 6000,
    "returnKg": 3000
  },
  "starlinkV2": {
    "downBeams": 192,
    "upBeams": 144
  },
  "starlinkV3": {
    "downGbps": 1000,
    "upGbps": 160,
    "downBeams": 2048,
    "upBeams": 2048,
    "opticalUnits": 6,
    "opticalUnitGbps": 400,
    "rfBackhaulGbps": 1200
  }
};

function ensure(ok,msg){if(!ok)throw new Error(msg);}

function nonnegative(x){return Number.isFinite(x)&&x>=0;}

function ratio(n,d){ensure(nonnegative(n)&&Number.isFinite(d)&&d>0,"invalid ratio");return n/d;}

function kwh(watts,hours){ensure(nonnegative(watts)&&nonnegative(hours),"invalid energy input");return watts*hours/1000;}

function nominalAggregate(count,perUnit){ensure(Number.isSafeInteger(count)&&count>=0&&nonnegative(perUnit),"invalid nominal units");return count*perUnit;}

function quantile(sorted,p){ensure(Array.isArray(sorted)&&sorted.length>0&&sorted.every(nonnegative)&&sorted.every((x,i)=>i===0||x>=sorted[i-1])&&Number.isFinite(p)&&p>=0&&p<=1,"invalid quantile input");const pos=(sorted.length-1)*p,i=Math.floor(pos),fraction=pos-i;return sorted[i]+fraction*(sorted[Math.min(i+1,sorted.length-1)]-sorted[i]);}

function summarizeRtt(records){ensure(Array.isArray(records)&&records.length>0,"observations required");const data=[];let missing=0;for(const value of records){if(value===null){missing++;continue;}ensure(nonnegative(value),"invalid RTT");data.push(value);}data.sort((a,b)=>a-b);return {observations:records.length,valid:data.length,missing,missingFraction:missing/records.length,meanMs:data.length?data.reduce((a,b)=>a+b,0)/data.length:null,p50Ms:data.length?quantile(data,.5):null,p95Ms:data.length?quantile(data,.95):null,p99Ms:data.length?quantile(data,.99):null,method:"linear interpolation (R type 7); null = unobserved, not packet loss"};}

function effectiveData(payloadBytes,elapsedSec){ensure(Number.isSafeInteger(payloadBytes)&&payloadBytes>=0&&Number.isFinite(elapsedSec)&&elapsedSec>0,"invalid data/time");return payloadBytes*8/elapsedSec/1e6;}

function close(a,b){return Math.abs(a-b)<1e-9;}

function run(s){
 const r={publicArithmetic:{falconLeoRatio:ratio(s.falconHeavy.leoKg,s.falcon9.leoKg),falconGtoRatio:ratio(s.falconHeavy.gtoKg,s.falcon9.gtoKg),dragonVolumeRatio:ratio(s.dragon.trunkM3,s.dragon.pressurizedM3),downBeamRatio:ratio(s.starlinkV3.downBeams,s.starlinkV2.downBeams),upBeamRatio:ratio(s.starlinkV3.upBeams,s.starlinkV2.upBeams),nominalOpticalRatingSumGbps:nominalAggregate(s.starlinkV3.opticalUnits,s.starlinkV3.opticalUnitGbps)},fictionalExamples:{energy75W720hKWh:kwh(75,720),energy100W720hKWh:kwh(100,720),rtt:summarizeRtt([21,23,24,25,27,27,28,29,30,31,32,33,34,35,36,38,40,42,45,150,null,null]),goodputMbps:effectiveData(12_500_000,2)}};
 let passed=0;
 function check(ok,name){ensure(ok,"FAIL: "+name);passed++;}
 function reject(fn,name){let threw=false;try{fn();}catch(e){threw=true;}check(threw,name);}
 check(close(r.publicArithmetic.falconLeoRatio,63800/22800),"LEO ratio");
 check(close(r.publicArithmetic.falconGtoRatio,26700/8300),"GTO ratio");
 check(close(r.publicArithmetic.dragonVolumeRatio,37/9.3),"volume ratio");
 check(close(r.publicArithmetic.downBeamRatio,2048/192),"down beam ratio");
 check(close(r.publicArithmetic.upBeamRatio,2048/144),"up beam ratio");
 check(r.publicArithmetic.nominalOpticalRatingSumGbps===2400,"sum of ratings only");
 reject(()=>ratio(1,0),"zero denominator");
 reject(()=>ratio(-1,2),"negative quantity");
 reject(()=>nominalAggregate(1.5,2),"fractional device count");
 check(r.fictionalExamples.energy75W720hKWh===54,"75W kWh");
 check(r.fictionalExamples.energy100W720hKWh===72,"100W kWh");
 reject(()=>kwh(-1,2),"negative power");
 const rt=r.fictionalExamples.rtt;
 check(rt.valid===20&&rt.missing===2&&rt.observations===22,"missing separate");
 check(close(rt.missingFraction,2/22),"missing denominator");
 check(close(rt.p50Ms,31.5),"median");
 check(close(rt.p95Ms,50.25),"p95");
 check(close(rt.p99Ms,130.05),"p99");
 check(rt.p99Ms>=rt.p95Ms&&rt.p95Ms>=rt.p50Ms,"ordered percentiles");
 check(summarizeRtt([null,null]).p50Ms===null,"all missing");
 check(summarizeRtt([7]).p99Ms===7,"single point");
 check(summarizeRtt([4,2,1]).p50Ms===2,"sort input");
 reject(()=>summarizeRtt([NaN]),"invalid number");
 reject(()=>summarizeRtt([-1]),"negative latency");
 reject(()=>summarizeRtt([]),"empty input");
 reject(()=>quantile([1,2],1.1),"invalid percentile");
 reject(()=>quantile([2,1],.5),"unsorted quantile input");
 check(r.fictionalExamples.goodputMbps===50,"decimal Mbps");
 reject(()=>effectiveData(100,0),"zero elapsed");
 r.selfTests={passed,failed:0};
 r.scope="Arithmetic on public ratings; fictional service observations only. No actual satellite or network testing.";
 return r;
}

console.log(JSON.stringify(run(specs),null,2));
