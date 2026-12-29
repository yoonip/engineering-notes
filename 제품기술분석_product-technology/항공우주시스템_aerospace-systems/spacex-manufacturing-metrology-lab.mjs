// Offline educational lab: desktop plastic cases, office labels, packaging photos, and classroom PV data.
// Node.js 18+, no dependencies, no hardware or network access. NOT a SpaceX manufacturing or acceptance tool.
const data = {
  "scope": "Fictional desktop plastic case dimensions, office label readability, package image classification, and terrestrial classroom solar panel observations. No SpaceX hardware, production settings, optical link or flight data.",
  "dimensions": {
    "values": [
      49940,
      49960,
      49980,
      50000,
      50020,
      50040,
      50060,
      50080,
      50100,
      50120
    ],
    "lsl": 49800,
    "usl": 50200,
    "unit": "um"
  },
  "labels": [
    {
      "a": -1,
      "b": -1,
      "values": [
        55,
        57
      ]
    },
    {
      "a": 1,
      "b": -1,
      "values": [
        65,
        67
      ]
    },
    {
      "a": -1,
      "b": 1,
      "values": [
        71,
        73
      ]
    },
    {
      "a": 1,
      "b": 1,
      "values": [
        89,
        91
      ]
    }
  ],
  "classifier": {
    "tp": 4,
    "fp": 3,
    "tn": 92,
    "fn": 1
  },
  "solar": {
    "incidentW": 0.5,
    "points": [
      {
        "v": 0,
        "i": 0.3
      },
      {
        "v": 0.2,
        "i": 0.29
      },
      {
        "v": 0.4,
        "i": 0.26
      },
      {
        "v": 0.5,
        "i": 0.2
      },
      {
        "v": 0.6,
        "i": 0
      }
    ]
  }
};

function ensure(ok,message){if(!ok)throw new Error(message);}

function finite(v){return typeof v==="number"&&Number.isFinite(v);}

function nonnegative(v){return finite(v)&&v>=0;}

function near(a,b){return Math.abs(a-b)<1e-9;}

function average(xs){ensure(Array.isArray(xs)&&xs.length>0&&xs.every(finite),"invalid observations");return xs.reduce((a,b)=>a+b,0)/xs.length;}

function sampleCapability(d){ensure(d&&Array.isArray(d.values)&&d.values.length>=2&&d.values.every(finite)&&finite(d.lsl)&&finite(d.usl)&&d.usl>d.lsl,"invalid capability inputs");const n=d.values.length,mean=average(d.values),sd=Math.sqrt(d.values.reduce((s,x)=>s+(x-mean)**2,0)/(n-1));ensure(finite(mean)&&finite(sd)&&sd>0,"nonpositive or invalid sample standard deviation");const cp=(d.usl-d.lsl)/(6*sd),cpu=(d.usl-mean)/(3*sd),cpl=(mean-d.lsl)/(3*sd);return {n,mean,sampleSD:sd,cp,cpk:Math.min(cpu,cpl),cpu,cpl,observedOutOfSpec:d.values.filter(x=>x<d.lsl||x>d.usl).length,limitation:"Descriptive sample indices only; process stability and distribution not established."};}

function factorial2x2(cells){ensure(Array.isArray(cells)&&cells.length===4,"four cells required");const seen=new Set();let rep=null;const means=[];for(const c of cells){ensure(c&&[-1,1].includes(c.a)&&[-1,1].includes(c.b)&&Array.isArray(c.values)&&c.values.length>=2&&c.values.every(finite),"invalid balanced cell");const id=c.a+","+c.b;ensure(!seen.has(id),"duplicate factor combination");seen.add(id);if(rep===null)rep=c.values.length;ensure(c.values.length===rep,"unbalanced replications");means.push({a:c.a,b:c.b,mean:average(c.values)});}return {replicatesPerCell:rep,observations:rep*4,grandMean:average(means.map(c=>c.mean)),aEffect:means.reduce((s,c)=>s+c.a*c.mean,0)/2,bEffect:means.reduce((s,c)=>s+c.b*c.mean,0)/2,interactionEffect:means.reduce((s,c)=>s+c.a*c.b*c.mean,0)/2,cellMeans:means};}

function classifierMetrics(c){ensure(c&&[c.tp,c.fp,c.tn,c.fn].every(x=>Number.isSafeInteger(x)&&x>=0),"invalid confusion counts");const {tp,fp,tn,fn}=c,n=tp+fp+tn+fn;ensure(Number.isSafeInteger(n)&&n>0,"invalid total");const divide=(a,b)=>b?a/b:null;return {n,accuracy:(tp+tn)/n,precision:divide(tp,tp+fp),recall:divide(tp,tp+fn),falsePositiveRate:divide(fp,fp+tn),defectPrevalence:(tp+fn)/n};}

function sampledPv(d){ensure(d&&finite(d.incidentW)&&d.incidentW>0&&Array.isArray(d.points)&&d.points.length>=3,"invalid sampled PV data");const ps=d.points;ensure(ps.every(x=>x&&nonnegative(x.v)&&nonnegative(x.i))&&ps.every((x,i)=>i===0||x.v>ps[i-1].v),"voltage must increase; currents must be nonnegative");ensure(ps[0].v===0&&ps[ps.length-1].i===0,"explicit measured endpoints required");const isc=ps[0].i,voc=ps[ps.length-1].v;ensure(isc>0&&voc>0,"invalid endpoint");let best={v:0,i:isc,p:0};for(const q of ps){const p=q.v*q.i;ensure(finite(p),"invalid power");if(p>best.p)best={...q,p};}ensure(best.p<=d.incidentW&&best.p<=voc*isc,"inconsistent fictional PV power");return {isc,voc,sampledMaxPowerW:best.p,at:best,sampledFillFactor:best.p/(isc*voc),sampledConversionEfficiency:best.p/d.incidentW,limitation:"Largest observed discrete point only, not a continuous MPP or a product prediction."};}

function run(d){const cap=sampleCapability(d.dimensions),doe=factorial2x2(d.labels),classification=classifierMetrics(d.classifier),pv=sampledPv(d.solar);let passed=0;
function check(ok,n){ensure(ok,"FAIL: "+n);passed++;}
function reject(f,n){let thrown=false;try{f();}catch(e){thrown=true;}check(thrown,n);}
check(cap.n===10,"sample size");check(cap.mean===50030,"mean");check(near(cap.sampleSD,Math.sqrt(3666.6666666666665)),"sample sd");check(near(cap.cp,400/(6*cap.sampleSD)),"Cp");check(near(cap.cpk,170/(3*cap.sampleSD)),"Cpk");check(cap.cpk<=cap.cp&&cap.observedOutOfSpec===0,"centering and observed defects");check(sampleCapability({values:[2,3,4],lsl:0,usl:1}).cpk<0,"off-spec mean negative Cpk");reject(()=>sampleCapability({values:[1,1],lsl:0,usl:2}),"zero variance");reject(()=>sampleCapability({values:[1],lsl:0,usl:2}),"insufficient sample");reject(()=>sampleCapability({values:[1,2],lsl:2,usl:1}),"inverted limits");reject(()=>sampleCapability({values:[NaN,2],lsl:0,usl:1}),"invalid reading");
check(doe.observations===8&&doe.replicatesPerCell===2,"balanced count");check(doe.grandMean===71,"grand mean");check(doe.aEffect===14,"factor A");check(doe.bEffect===20,"factor B");check(doe.interactionEffect===4,"interaction");reject(()=>factorial2x2(d.labels.slice(0,3)),"missing cell");reject(()=>factorial2x2([d.labels[0],d.labels[0],d.labels[2],d.labels[3]]),"duplicate cell");reject(()=>factorial2x2([...d.labels.slice(0,3),{...d.labels[3],values:[1,2,3]}]),"unbalanced design");
check(classification.n===100&&near(classification.accuracy,.96),"accuracy");check(near(classification.precision,4/7),"precision");check(near(classification.recall,.8),"recall");check(near(classification.falsePositiveRate,3/95),"false positives");check(near(classification.defectPrevalence,.05),"prevalence");check(classifierMetrics({tp:0,fp:0,tn:3,fn:0}).precision===null,"undefined precision");check(classifierMetrics({tp:0,fp:0,tn:3,fn:0}).recall===null,"undefined recall");reject(()=>classifierMetrics({tp:0,fp:0,tn:0,fn:0}),"empty classifier");reject(()=>classifierMetrics({tp:1,fp:-1,tn:1,fn:1}),"negative count");
check(near(pv.isc,.3)&&near(pv.voc,.6),"PV endpoints");check(near(pv.sampledMaxPowerW,.104),"discrete sampled max");check(near(pv.sampledFillFactor,.104/.18),"sampled fill factor");check(near(pv.sampledConversionEfficiency,.208),"sampled efficiency");reject(()=>sampledPv({incidentW:0,points:d.solar.points}),"invalid incident power");reject(()=>sampledPv({incidentW:.01,points:d.solar.points}),"impossible toy conversion");reject(()=>sampledPv({incidentW:.5,points:[d.solar.points[1],d.solar.points[0],d.solar.points[4]]}),"unordered voltage");reject(()=>sampledPv({incidentW:.5,points:d.solar.points.slice(0,-1)}),"missing endpoint");
return {scope:d.scope,capability:cap,labelExperiment:doe,classification,sampledPV:pv,selfTests:{passed,failed:0}};}

console.log(JSON.stringify(run(data),null,2));
