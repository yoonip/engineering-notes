// Standalone fictional terrestrial material-quality data lab. Node.js 18+.
// No networks, devices, medical procedures, personal data, or spacecraft operations.
// Paired statistics assume independent complete units; missing data may bias results.
const toy = {
  "description": "Fictional terrestrial material quality measurements; not Starfall, medical, or flight data.",
  "pairs": [
    {
      "id": "P01",
      "a": 80,
      "b": 82
    },
    {
      "id": "P02",
      "a": 81,
      "b": 85
    },
    {
      "id": "P03",
      "a": 78,
      "b": 81
    },
    {
      "id": "P04",
      "a": 83,
      "b": 84
    },
    {
      "id": "P05",
      "a": 79,
      "b": 84
    },
    {
      "id": "P06",
      "a": 82,
      "b": null
    }
  ],
  "quality": {
    "started": 100,
    "returned": 95,
    "accepted": 80
  },
  "costs": [
    1200,
    2000,
    900,
    700
  ],
  "optical": {
    "input": 100,
    "output": 50
  },
  "repeats": {
    "units": 4,
    "measurementsPerUnit": 5
  }
};

function ensure(ok,msg){if(!ok)throw new Error(msg);}

function finite(x){return typeof x==="number"&&Number.isFinite(x);}

function nonnegative(x){return finite(x)&&x>=0;}

function close(a,b){return Math.abs(a-b)<1e-9;}

function pairedSummary(rows){ensure(Array.isArray(rows)&&rows.length>0,"pairs required");const ids=new Set();let incomplete=0;const differences=[];for(const row of rows){ensure(row&&typeof row.id==="string"&&row.id.length>0&&!ids.has(row.id),"duplicate/invalid independent unit");ids.add(row.id);ensure([row.a,row.b].every(x=>x===null||finite(x)),"invalid reading");if(row.a===null||row.b===null){incomplete++;continue;}differences.push(row.b-row.a);}const n=differences.length;const mean=n?differences.reduce((a,b)=>a+b,0)/n:null;const sampleSD=n>1?Math.sqrt(differences.reduce((s,x)=>s+(x-mean)**2,0)/(n-1)):null;return {registered:rows.length,completePairs:n,incompletePairs:incomplete,meanDifference:mean,sampleSD,standardError:sampleSD===null?null:sampleSD/Math.sqrt(n)};}

function yields({started,returned,accepted}){ensure([started,returned,accepted].every(x=>Number.isSafeInteger(x)&&x>=0)&&started>0&&returned<=started&&accepted<=returned,"inconsistent counts");return {returnRate:returned/started,acceptanceAmongReturned:returned?accepted/returned:null,acceptanceAmongStarted:accepted/started};}

function goodUnitCost(costs,good){ensure(Array.isArray(costs)&&costs.length>0&&costs.every(nonnegative)&&Number.isSafeInteger(good)&&good>0,"invalid cost inputs");const total=costs.reduce((a,b)=>a+b,0);return {total,perGood:total/good};}

function lossDb(input,output){ensure(finite(input)&&finite(output)&&input>0&&output>0,"positive comparable power readings required");return 10*(Math.log10(input)-Math.log10(output));}

function observationCount(units,measurementsPerUnit){ensure([units,measurementsPerUnit].every(x=>Number.isSafeInteger(x)&&x>0)&&Number.isSafeInteger(units*measurementsPerUnit),"invalid counts");return {independentUnits:units,totalReadings:units*measurementsPerUnit};}

function run(data){
 const results={paired:pairedSummary(data.pairs),quality:yields(data.quality),cost:goodUnitCost(data.costs,data.quality.accepted),opticalLossDb:lossDb(data.optical.input,data.optical.output),repeats:observationCount(data.repeats.units,data.repeats.measurementsPerUnit)};
 let passed=0;function check(ok,n){ensure(ok,"FAIL: "+n);passed++;}function reject(fn,n){let threw=false;try{fn();}catch(e){threw=true;}check(threw,n);}
 const p=results.paired,q=results.quality;
 check(p.registered===6&&p.completePairs===5&&p.incompletePairs===1,"paired counts");check(close(p.meanDifference,3),"paired mean");check(close(p.sampleSD,Math.sqrt(2.5)),"sample SD");check(close(p.standardError,Math.sqrt(.5)),"standard error");
 check(pairedSummary([{id:"x",a:1,b:null}]).meanDifference===null,"all incomplete");check(pairedSummary([{id:"x",a:1,b:2}]).sampleSD===null,"single pair cannot estimate SD");check(pairedSummary([{id:"x",a:3,b:1}]).meanDifference===-2,"negative difference valid");
 reject(()=>pairedSummary([{id:"x",a:1,b:2},{id:"x",a:1,b:2}]),"duplicate unit");reject(()=>pairedSummary([{id:"x",a:1,b:NaN}]),"invalid number");reject(()=>pairedSummary([{id:"x",a:1}]),"missing value must explicit null");reject(()=>pairedSummary([]),"no rows");
 check(close(q.returnRate,.95),"return rate");check(close(q.acceptanceAmongReturned,80/95),"conditional yield");check(close(q.acceptanceAmongStarted,.8),"started yield");check(yields({started:1,returned:0,accepted:0}).acceptanceAmongReturned===null,"no returned units");reject(()=>yields({started:100,returned:90,accepted:91}),"acceptance exceeds returned");reject(()=>yields({started:0,returned:0,accepted:0}),"zero started");
 check(results.cost.total===4800&&results.cost.perGood===60,"cost per good");reject(()=>goodUnitCost([2],0),"zero good denominator");reject(()=>goodUnitCost([-2],1),"negative costs");
 check(close(results.opticalLossDb,10*Math.log10(2)),"power loss");check(lossDb(20,20)===0,"equal power");check(close(lossDb(50,100),-10*Math.log10(2)),"gain is negative loss");reject(()=>lossDb(1,0),"zero output");reject(()=>lossDb(-1,1),"negative input");
 check(results.repeats.independentUnits===4&&results.repeats.totalReadings===20,"independent units not readings");reject(()=>observationCount(0,5),"zero independent units");reject(()=>observationCount(4,1.5),"fractional reading count");
 return {scope:data.description,results,selfTests:{passed,failed:0}};
}

console.log(JSON.stringify(run(toy),null,2));
