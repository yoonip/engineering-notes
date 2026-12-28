// Starship public evidence audit and generic quality/statistics lab.
// Node.js 18+; no dependencies, hardware, network or flight simulation.
// F12 includes 20 simulators + 2 modified satellites; F13 includes 20 short-lived test satellites.
// Zero catch counts mean no tower catch achieved, NOT an attempted catch failure rate.
// Date field uses local launch date; F15 and F16 return on following day.
const flights = [
  {
    "id": 12,
    "date": "2026-05-22",
    "orbital": false,
    "orbitalSatellites": 0,
    "suborbitalObjects": 22,
    "boosterCatch": false,
    "shipCatch": false,
    "source": "https://www.spacex.com/launches/starship-flight-12"
  },
  {
    "id": 13,
    "date": "2026-07-24",
    "orbital": false,
    "orbitalSatellites": 0,
    "suborbitalObjects": 20,
    "boosterCatch": false,
    "shipCatch": false,
    "source": "https://www.spacex.com/launches/starship-flight-13"
  },
  {
    "id": 14,
    "date": "2026-09-28",
    "orbital": true,
    "orbitalSatellites": 26,
    "suborbitalObjects": 0,
    "boosterCatch": false,
    "shipCatch": false,
    "source": "https://www.spacex.com/launches/starship-flight-14"
  },
  {
    "id": 15,
    "date": "2026-11-13",
    "orbital": true,
    "orbitalSatellites": 26,
    "suborbitalObjects": 0,
    "boosterCatch": false,
    "shipCatch": true,
    "source": "https://www.spacex.com/launches/starship-flight-15/"
  },
  {
    "id": 16,
    "date": "2026-12-21",
    "orbital": true,
    "orbitalSatellites": 24,
    "suborbitalObjects": 0,
    "boosterCatch": true,
    "shipCatch": true,
    "source": "https://www.spacex.com/launches/starship-flight-16/"
  }
];

function requireCondition(ok,message){if(!ok)throw new Error(message);}

function validNumber(x){return typeof x==="number"&&Number.isFinite(x)&&x>=0;}

function sumKnown(rows,key){let known=0,missing=0;for(const row of rows){const x=row[key];if(x===null||x===undefined){missing++;continue;}requireCondition(Number.isInteger(x)&&x>=0,"invalid count: "+key);known+=x;}return {known,missing,complete:missing===0};}

function flightSummary(rows){requireCondition(Array.isArray(rows)&&rows.length>0,"records required");const ids=new Set();for(const row of rows){requireCondition(Number.isInteger(row.id)&&!ids.has(row.id),"invalid/duplicate ID");ids.add(row.id);for(const key of ["orbital","boosterCatch","shipCatch"])requireCondition(typeof row[key]==="boolean","unknown/nonboolean event: "+key);requireCondition(typeof row.source==="string"&&row.source.startsWith("https://"),"source required");requireCondition(row.orbital||row.orbitalSatellites===0||row.orbitalSatellites===null,"suborbital record has orbital payload");}
return {records:rows.length,orbitalFlights:rows.filter(x=>x.orbital).length,orbitalSatellites:sumKnown(rows,"orbitalSatellites"),suborbitalObjects:sumKnown(rows,"suborbitalObjects"),boosterCatches:rows.filter(x=>x.boosterCatch).length,shipCatches:rows.filter(x=>x.shipCatch).length,dualCatches:rows.filter(x=>x.shipCatch&&x.boosterCatch).length};}

function uncertainty(components,k=2){requireCondition(Array.isArray(components)&&components.length>0&&components.every(validNumber),"invalid components");requireCondition(validNumber(k)&&k>0,"invalid coverage factor");const standard=Math.hypot(...components);return {standard,expanded:k*standard};}

function quality(total,first,reworked){requireCondition([total,first,reworked].every(Number.isInteger)&&total>0&&first>=0&&reworked>=0&&first+reworked<=total,"inconsistent counts");return {firstPass:first/total,finalYield:(first+reworked)/total,rejected:total-first-reworked};}

function rolledYield(rates){requireCondition(Array.isArray(rates)&&rates.length>0&&rates.every(x=>validNumber(x)&&x<=1),"invalid conditional yields");return rates.reduce((a,b)=>a*b,1);}

function availability(available,required){requireCondition(validNumber(available)&&validNumber(required)&&required>0&&available<=required,"invalid time");return available/required;}

function survival(records){requireCondition(Array.isArray(records)&&records.length>0&&records.every(x=>validNumber(x.time)&&typeof x.event==="boolean"),"invalid survival data");const times=[...new Set(records.map(x=>x.time))].sort((a,b)=>a-b);let atRisk=records.length,s=1;return times.map(time=>{const group=records.filter(x=>x.time===time);const events=group.filter(x=>x.event).length;const censored=group.length-events;requireCondition(atRisk>=group.length,"invalid risk set");s*=1-events/atRisk;const row={time,atRisk,events,censored,survival:s};atRisk-=group.length;return row;});}

function close(a,b){return Math.abs(a-b)<1e-10;}

function run(flights){
 const lifetime=[{time:2,event:true},{time:3,event:false},{time:4,event:true},{time:5,event:true},{time:6,event:false}];
 const f=flightSummary(flights), u=uncertainty([.3,.4,.12]), q=quality(100,90,8), r=rolledYield([.95,.97,.98]), a=availability(91,100), km=survival(lifetime);
 let passed=0;
 function check(x,name){requireCondition(x,"FAIL: "+name);passed++;}
 function rejects(fn,name){let threw=false;try{fn();}catch(e){threw=true;}check(threw,name);}
 check(f.records===5,"five V3 records");check(f.orbitalFlights===3,"three orbital flights");check(f.orbitalSatellites.known===76,"orbital payload count");check(f.suborbitalObjects.known===42,"suborbital count");check(f.orbitalSatellites.complete&&f.suborbitalObjects.complete,"complete payload count records");check(f.boosterCatches===1,"booster count");check(f.shipCatches===2,"ship count");check(f.dualCatches===1,"dual count");
 check(sumKnown([{x:3},{x:null}],"x").missing===1,"missing is not zero");check(!sumKnown([{x:null}],"x").complete,"missing flag");rejects(()=>flightSummary([flights[0],flights[0]]),"duplicate rejected");rejects(()=>flightSummary([{...flights[0],orbitalSatellites:1}]),"orbital inconsistency");rejects(()=>sumKnown([{x:-1}],"x"),"negative count rejected");
 check(close(u.standard,Math.sqrt(.2644)),"RSS");check(close(u.expanded,2*u.standard),"expanded uncertainty");rejects(()=>uncertainty([-.1]),"invalid uncertainty");check(close(q.firstPass,.90)&&close(q.finalYield,.98)&&q.rejected===2,"yield distinction");rejects(()=>quality(10,9,2),"invalid production counts");check(close(r,.90307),"rolled yield");rejects(()=>rolledYield([1.1]),"invalid rate");check(close(a,.91),"availability");rejects(()=>availability(101,100),"invalid duration");check(close(km[0].survival,.8),"first event");check(close(km[1].survival,.8)&&km[1].censored===1,"censoring no decrement");check(close(km[2].survival,8/15),"risk after censor");check(close(km[4].survival,4/15),"final survival");check(km.every((x,i)=>i===0||x.survival<=km[i-1].survival),"monotonic");check(close(survival([{time:1,event:true},{time:1,event:false}])[0].survival,.5),"tied event and censor");rejects(()=>survival([{time:1,event:null}]),"invalid event status");
 return {dataVersion:"2026-12-28",scope:"Public event counts only. All quality and lifetime data are fictional; no vehicle predictions.",flightSummary:f,synthetic:{uncertainty:u,quality:q,rolledYield:r,availability:a,survival:km},selfTests:{passed,failed:0}};
}

console.log(JSON.stringify(run(flights), null, 2));
