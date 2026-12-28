function legalVl(avl,max){
 if(avl===0)return [0];
 if(avl<=max)return [avl];
 if(avl>=2*max)return [max];
 return Array.from({length:max-Math.ceil(avl/2)+1},(_,i)=>Math.ceil(avl/2)+i)
}

function checkVectorPartitions(){
 let configurations=0,rvTransitions=0,sveChunks=0,rvTerminal=0;
 for(const max of [4,8,16,32,64]){
  for(let n=0;n<=257;n++){
   configurations++;
   // SVE uses fixed vector length and a predicate on the remaining elements.
   const visits=new Uint8Array(n);
   for(let offset=0;offset<n;offset+=max){
    const active=Math.min(max,n-offset);sveChunks++;
    for(let j=0;j<active;j++){if(offset+j>=n)throw Error("SVE OOB");visits[offset+j]++}
   }
   if(visits.some(v=>v!==1))throw Error("SVE coverage");
   // Enumerate reachable remaining lengths and all legal progress edges.
   const todo=[n],seen=new Set();
   while(todo.length){
    const remaining=todo.pop();
    if(seen.has(remaining))continue;seen.add(remaining);
    if(!remaining){rvTerminal++;continue}
    for(const vl of legalVl(remaining,max)){
     if(vl<=0||vl>max||vl>remaining)throw Error("RVV illegal progress");
     const start=n-remaining,end=start+vl;
     if(start<0||end>n||end<=start)throw Error("RVV OOB");
     rvTransitions++;todo.push(remaining-vl)
    }
   }
   if(!seen.has(0))throw Error("RVV no termination");
  }
 }
 return {configurations,rvTransitions,sveChunks,rvTerminal}
}
console.log(JSON.stringify(checkVectorPartitions(),null,2));
