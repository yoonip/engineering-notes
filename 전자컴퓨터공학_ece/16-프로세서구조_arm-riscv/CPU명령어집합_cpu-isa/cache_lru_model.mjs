function listLRU(trace,sets,ways,lineSize) {
 const cache=Array.from({length:sets},()=>[]),result=[];
 for(const address of trace){
  const block=Math.floor(address/lineSize),set=block%sets,tag=Math.floor(block/sets),row=cache[set],i=row.indexOf(tag),hit=i>=0;
  if(hit)row.splice(i,1);else if(row.length===ways)row.pop();
  row.unshift(tag);result.push(hit);
 }
 return result;
}

function timestampLRU(trace,sets,ways,lineSize){
 const cache=Array.from({length:sets},()=>new Map()),result=[];
 trace.forEach((addr,t)=>{
  const b=Math.floor(addr/lineSize),row=cache[b%sets],hit=row.has(b);
  if(!hit&&row.size===ways){let oldest=null,age=Infinity;for(const [k,v] of row)if(v<age){oldest=k;age=v}row.delete(oldest)}
  row.set(b,t);result.push(hit)
 });return result;
}

function testCache(){
 let seed=0x51a42cd9;const next=()=>seed=(Math.imul(seed,1664525)+1013904223)>>>0;
 const cases=[];let compared=0;
 for(const sets of [1,2,4,8,16])for(const ways of [1,2,4,8]){
  const trace=Array.from({length:2048},()=>next()%8192),a=listLRU(trace,sets,ways,16),b=timestampLRU(trace,sets,ways,16);
  if(a.some((v,i)=>v!==b[i]))throw Error("LRU mismatch");compared+=a.length;
  cases.push({sets,ways,accesses:a.length,hits:a.filter(Boolean).length,misses:a.filter(v=>!v).length})
 }
 const sequence=[0,64,0,64,0,64,0,64];
 const direct=listLRU(sequence,4,1,16),twoWay=listLRU(sequence,4,2,16);
 if(direct.some(Boolean)||twoWay.filter(Boolean).length!==6)throw Error("conflict example");
 return {compared,configurations:cases.length,cases,conflict_example:{addresses:sequence,direct_hits:direct.filter(Boolean).length,two_way_hits:twoWay.filter(Boolean).length}}
}
console.log(JSON.stringify(testCache(),null,2));
