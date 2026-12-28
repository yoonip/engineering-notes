// Intel public-spec educational model; no hardware access, no external dependencies.
// Run: node intel-engineering-review-20261228-model.mjs
// All synthetic conditions are hypothetical; never substitute for silicon measurements.
function validatePositive(...v){if(v.some(x=>!Number.isFinite(x)||x<=0))throw Error("positive finite inputs required")}

function kvGiB(layers,heads,dim,bytes,tokens,sessions){validatePositive(layers,heads,dim,bytes,tokens,sessions);return 2*layers*heads*dim*bytes*tokens*sessions/2**30}

function weightGB(paramsB,bits){validatePositive(paramsB,bits);return paramsB*bits/8}

function fitSessions(capacityGiB,weightsGB,reserveGiB,kvOneGiB){validatePositive(capacityGiB,weightsGB,kvOneGiB);if(!Number.isFinite(reserveGiB)||reserveGiB<0)throw Error("invalid reserve");return Math.max(0,Math.floor((capacityGiB-weightsGB*1e9/2**30-reserveGiB)/kvOneGiB))}

function transferMs(gib,gbps){validatePositive(gib,gbps);return gib*2**30/(gbps*1e9)*1000}

function roofTF(ai,bandwidthTB,peakTF){validatePositive(ai,bandwidthTB,peakTF);return Math.min(ai*bandwidthTB,peakTF)}

function qNearest(values,p){if(!values.length||!Number.isFinite(p)||p<=0||p>1||values.some(v=>!Number.isFinite(v)||v<0))throw Error("invalid quantile inputs");const s=[...values].sort((a,b)=>a-b);return s[Math.ceil(p*s.length)-1]}

function serving(rows,windowSeconds,ttftLimit,tpotLimit){validatePositive(windowSeconds,ttftLimit,tpotLimit);if(!rows.length||rows.some(r=>!Number.isFinite(r.tokens)||r.tokens<0||!Number.isFinite(r.ttft)||r.ttft<0||!Number.isFinite(r.tpot)||r.tpot<0))throw Error("invalid rows");const complete=rows.filter(r=>r.status==="ok"),qualified=complete.filter(r=>r.ttft<=ttftLimit&&r.tpot<=tpotLimit);const sum=x=>x.reduce((a,b)=>a+b.tokens,0);return {attempts:rows.length,complete:complete.length,qualified:qualified.length,qualifiedFraction:qualified.length/rows.length,completedTokensPerSecond:sum(complete)/windowSeconds,qualifiedTokensPerSecond:sum(qualified)/windowSeconds,completedP95TTFTms:complete.length?qNearest(complete.map(r=>r.ttft),.95):null,completedP95TPOTms:complete.length?qNearest(complete.map(r=>r.tpot),.95):null}}

function zeroUpper(n,alpha=.05){validatePositive(n);if(!Number.isInteger(n)||alpha<=0||alpha>=1)throw Error("invalid confidence inputs");return -Math.expm1(Math.log(alpha)/n)}

function amdal(f,s){if(f<0||f>1||!Number.isFinite(f))throw Error("invalid fraction");validatePositive(s);return 1/(1-f+f/s)}

function pdnDropmV(amps,milliohm,picohenry,ampsPerNs){if([amps,milliohm,picohenry,ampsPerNs].some(v=>!Number.isFinite(v)||v<0))throw Error("invalid pdn inputs");return amps*milliohm+picohenry*ampsPerNs}

function yieldIndependent(dieYield,dieCount,assembly){if(!Number.isInteger(dieCount)||dieCount<1||[dieYield,assembly].some(v=>!Number.isFinite(v)||v<0||v>1))throw Error("invalid yield inputs");return dieYield**dieCount*assembly}

function exampleShmoo(){const result=[];for(const temp of [25,75,95])for(const mv of [650,700,750,800])for(const mhz of [1800,2200,2600,3000]){const maxMhz=1800+8*(mv-650)-4*(temp-25);result.push({tempC:temp,voltageMv:mv,freqMhz:mhz,status:mhz<=maxMhz?"MODEL_PASS":"MODEL_FAIL"});}return result}

function makeResults(rows){
 const capacity=[160,480].map(gb=>({marketingGB:gb,convertedGiB:gb*1e9/2**30,sessions:fitSessions(gb*1e9/2**30,weightGB(35,4),16,kvGiB(32,8,128,2,32768,1))}));
 const shmoo=exampleShmoo();
 return {classification:"SYNTHETIC_MODEL_ONLY",sourceInputs:{D270PeakFP8TF:1300,D270MemoryTBps:1.5,capacityMarketingGB:[160,480]},assumptions:{denseGQA:{layers:32,kvHeads:8,headDim:128,bytes:2,tokens:32768},weightParametersB:35,weightBits:4,reserveGiB:16,linkEffectiveGBps:50,servingWindowSeconds:2,ttftLimitMs:150,tpotLimitMs:15},capacity,transferMs:[1,4,16].map(gib=>({gib,ms:transferMs(gib,50)})),roofline:[10,100,500,1000].map(ai=>({ai,ceilingTF:roofTF(ai,1.5,1300)})),serving:serving(rows,2,150,15),confidence:[100,10000,1000000].map(n=>({n,upper95:zeroUpper(n)})),amdahl:[.5,.9,.99].map(f=>({acceleratedFraction:f,speedup:amdal(f,4)})),pdnExampleMv:pdnDropmV(100,.5,100,.5),packageYieldModel:yieldIndependent(.95,4,.98),shmoo:{total:shmoo.length,pass:shmoo.filter(x=>x.status==="MODEL_PASS").length,fail:shmoo.filter(x=>x.status==="MODEL_FAIL").length,points:shmoo}};
}

function selfTest(rows){let count=0;function check(name,condition){if(!condition)throw Error("FAIL "+name);count++}const near=(x,y)=>Math.abs(x-y)<1e-8;check("weights",near(weightGB(35,4),17.5));check("kv",near(kvGiB(32,8,128,2,32768,1),4));check("capacity",fitSessions(160,17.5,16,4)===31);check("capacity short",fitSessions(8,17.5,16,4)===0);check("transfer",near(transferMs(1,50),21.47483648));check("roofline memory",near(roofTF(100,1.5,1300),150));check("roofline peak",roofTF(1000,1.5,1300)===1300);check("nearest rank",qNearest([4,2,1,3],.75)===3);const s=serving(rows,2,150,15);check("goodput",s.qualifiedTokensPerSecond===250&&s.completedTokensPerSecond===350);check("attempt denominator",s.qualifiedFraction===5/8);check("zero confidence",zeroUpper(10000)>.000299&&zeroUpper(10000)<.000300);check("amdahl",near(amdal(.9,4),1/.325));check("pdn",pdnDropmV(100,.5,100,.5)===100);check("yield",near(yieldIndependent(.95,4,.98),.798216125));check("shmoo shape",exampleShmoo().length===48);let caught=false;try{transferMs(1,0)}catch(e){caught=true}check("reject zero bandwidth",caught);return {status:"PASS",checks:count}}

const rows = [
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 80,
    "tpot": 6
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 90,
    "tpot": 7
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 100,
    "tpot": 8
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 110,
    "tpot": 9
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 120,
    "tpot": 10
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 220,
    "tpot": 12
  },
  {
    "status": "ok",
    "tokens": 100,
    "ttft": 80,
    "tpot": 26
  },
  {
    "status": "error",
    "tokens": 0,
    "ttft": 0,
    "tpot": 0
  }
];
const checks = selfTest(rows);
console.log(JSON.stringify({selfTest:checks,...makeResults(rows)},null,2));
