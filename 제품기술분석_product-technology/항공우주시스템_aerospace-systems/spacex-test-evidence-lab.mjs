// Offline fictional consumer-electronics inspection and data quality exercise.
// Node.js 18+, no dependencies, device I/O, network, or external services.
// Toy decision rule only; NOT an industrial acceptance or SpaceX test tool.
const inputs = {
  "scope": "Fictional terrestrial consumer-electronics inspection and offline manufacturing records; not SpaceX device or operational data.",
  "tolerance": {
    "lowUm": 9900,
    "highUm": 10100
  },
  "measurements": [
    {
      "id": "C01",
      "valueUm": 10000,
      "uUm": 30
    },
    {
      "id": "C02",
      "valueUm": 9900,
      "uUm": 0
    },
    {
      "id": "C03",
      "valueUm": 10050,
      "uUm": 25
    },
    {
      "id": "C04",
      "valueUm": 9980,
      "uUm": 40
    },
    {
      "id": "C05",
      "valueUm": 10150,
      "uUm": 30
    },
    {
      "id": "C06",
      "valueUm": 10090,
      "uUm": 30
    },
    {
      "id": "C07",
      "valueUm": null,
      "uUm": null
    }
  ],
  "plan": [
    "C01",
    "C02",
    "C03",
    "C04",
    "C05",
    "C06",
    "C07",
    "C08"
  ],
  "registeredUnits": [
    "U01",
    "U02"
  ],
  "events": [
    {
      "id": "E01",
      "unit": "U01",
      "stage": "inspection",
      "status": "observed"
    },
    {
      "id": "E01",
      "unit": "U01",
      "stage": "inspection",
      "status": "observed"
    },
    {
      "id": "E02",
      "unit": "U02",
      "stage": "inspection",
      "status": "observed"
    }
  ],
  "oee": {
    "availability": 0.9,
    "performance": 0.95,
    "quality": 0.98
  }
};

function requireValid(ok,msg){if(!ok)throw new Error(msg);}

function validId(x){return typeof x==="string"&&x.trim().length>0;}

function safeInt(x){return Number.isSafeInteger(x);}

function close(a,b){return Math.abs(a-b)<1e-10;}

function classify(m,t){
 requireValid(t&&safeInt(t.lowUm)&&safeInt(t.highUm)&&t.lowUm<=t.highUm,"invalid tolerance");
 requireValid(m&&validId(m.id),"invalid case ID");
 if(m.valueUm===null){requireValid(m.uUm===null,"missing reading requires missing uncertainty");return {id:m.id,state:"UNKNOWN",intervalUm:null};}
 requireValid(safeInt(m.valueUm)&&safeInt(m.uUm)&&m.uUm>=0,"integer measurement and nonnegative uncertainty required");
 const low=m.valueUm-m.uUm,high=m.valueUm+m.uUm;
 requireValid(safeInt(low)&&safeInt(high),"measurement interval overflow");
 const state=low>=t.lowUm&&high<=t.highUm?"PASS":high<t.lowUm||low>t.highUm?"FAIL":"HOLD";
 return {id:m.id,state,intervalUm:[low,high]};
}

function coverage(plan,results){
 requireValid(Array.isArray(plan)&&plan.length>0&&plan.every(validId)&&new Set(plan).size===plan.length,"invalid plan");
 requireValid(Array.isArray(results),"results must be array");
 const counts={PASS:0,FAIL:0,HOLD:0,UNKNOWN:0,NOT_RUN:0},byId=new Map(),allowed=new Set(plan);
 for(const r of results){
  requireValid(r&&allowed.has(r.id)&&!byId.has(r.id)&&["PASS","FAIL","HOLD","UNKNOWN"].includes(r.state),"invalid, duplicate or unplanned result");
  byId.set(r.id,r.state);counts[r.state]++;
 }
 counts.NOT_RUN=plan.length-results.length;
 const observed=counts.PASS+counts.FAIL+counts.HOLD,decided=counts.PASS+counts.FAIL;
 return {planned:plan.length,counts,observationCoverage:observed/plan.length,decisionCoverage:decided/plan.length,passAmongPlanned:counts.PASS/plan.length,passAmongDecided:decided?counts.PASS/decided:null};
}

function reconcile(units,events){
 requireValid(Array.isArray(units)&&units.every(validId)&&new Set(units).size===units.length,"invalid registered unit IDs");
 requireValid(Array.isArray(events),"events must be array");
 const known=new Set(units),seen=new Map();
 let duplicates=0;
 for(const e of events){
  requireValid(e&&validId(e.id)&&known.has(e.unit)&&validId(e.stage)&&validId(e.status),"invalid event or unregistered unit");
  const key=JSON.stringify([e.unit,e.stage,e.status]);
  if(seen.has(e.id)){requireValid(seen.get(e.id)===key,"conflicting event ID: "+e.id);duplicates++;}
  else seen.set(e.id,key);
 }
 return {inputEvents:events.length,uniqueEvents:seen.size,identicalDuplicates:duplicates};
}

function oee(x){requireValid(x&&[x.availability,x.performance,x.quality].every(v=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=1),"OEE factors must be in [0,1]");return x.availability*x.performance*x.quality;}

function run(data){
 const classified=data.measurements.map(m=>classify(m,data.tolerance));
 const c=coverage(data.plan,classified),r=reconcile(data.registeredUnits,data.events),o=oee(data.oee);
 let passed=0;
 function check(ok,name){requireValid(ok,"FAIL: "+name);passed++;}
 function rejects(fn,name){let rejected=false;try{fn();}catch(e){rejected=true;}check(rejected,name);}
 check(classified[0].state==="PASS","interval wholly inside");
 check(classified[1].state==="PASS","inclusive exact limit");
 check(classified[4].state==="FAIL","disjoint high interval");
 check(classified[5].state==="HOLD","overlap upper limit");
 check(classified[6].state==="UNKNOWN","missing observation");
 check(classify({id:"x",valueUm:9850,uUm:30},data.tolerance).state==="FAIL","disjoint low interval");
 check(classify({id:"x",valueUm:9870,uUm:30},data.tolerance).state==="HOLD","touching boundary");
 check(classify({id:"x",valueUm:10000,uUm:100},data.tolerance).state==="PASS","entire tolerance");
 rejects(()=>classify({id:"x",valueUm:10000,uUm:-1},data.tolerance),"negative uncertainty");
 rejects(()=>classify({id:"x",valueUm:null,uUm:0},data.tolerance),"inconsistent missing measurement");
 rejects(()=>classify({id:"x",valueUm:1.1,uUm:0},data.tolerance),"fractional micrometre invalid");
 rejects(()=>classify({id:"x",valueUm:NaN,uUm:0},data.tolerance),"nonfinite input");
 rejects(()=>classify({id:"x",valueUm:1,uUm:0},{lowUm:2,highUm:1}),"reversed limits");
 rejects(()=>classify({id:"x",valueUm:Number.MAX_SAFE_INTEGER,uUm:1},data.tolerance),"overflow");
 check(c.counts.PASS===4&&c.counts.FAIL===1&&c.counts.HOLD===1,"classified results");
 check(c.counts.UNKNOWN===1&&c.counts.NOT_RUN===1,"missing and not run distinct");
 check(c.observationCoverage===.75,"observation denominator");
 check(c.decisionCoverage===.625,"decision denominator");
 check(c.passAmongPlanned===.5,"planned pass denominator");
 check(c.passAmongDecided===.8,"decided pass denominator");
 check(coverage(["x"],[]).passAmongDecided===null,"undefined rate not zero");
 rejects(()=>coverage(["x","x"],[]),"duplicate planned IDs");
 rejects(()=>coverage(["x"],[{id:"z",state:"PASS"}]),"unplanned case");
 rejects(()=>coverage(["x"],[{id:"x",state:"PASS"},{id:"x",state:"FAIL"}]),"duplicate case results");
 rejects(()=>coverage(["x"],[{id:"x",state:"APPROVED"}]),"unrecognized state");
 check(r.inputEvents===3&&r.uniqueEvents===2&&r.identicalDuplicates===1,"identical duplicate");
 check(reconcile(["x"],[]).uniqueEvents===0,"empty event list");
 rejects(()=>reconcile(["x"],[{id:"e",unit:"y",stage:"s",status:"v"}]),"unregistered unit");
 rejects(()=>reconcile(["x"],[{id:"e",unit:"x",stage:"s",status:"v"},{id:"e",unit:"x",stage:"s",status:"w"}]),"conflicting duplicate");
 rejects(()=>reconcile(["x"],[{id:"e",unit:"x",stage:"s"}]),"missing event field");
 rejects(()=>reconcile(["x","x"],[]),"duplicate registered unit");
 check(close(o,.8379),"OEE product");
 check(oee({availability:1,performance:1,quality:0})===0,"zero quality");
 rejects(()=>oee({availability:1.1,performance:1,quality:1}),"invalid OEE factor");
 rejects(()=>oee({availability:1,performance:1,quality:NaN}),"nonfinite factor");
 return {scope:data.scope,classified,coverage:c,reconciliation:r,oee:o,selfTests:{passed,failed:0}};
}

console.log(JSON.stringify(run(inputs),null,2));
