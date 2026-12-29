// Independent educational Google full-stack lab. No cloud or physical device access.
// Run: node google-full-stack-lab.js > google-full-stack-lab-results.json
function runLab(){
 const results=[];const check=(id,actual,expected,tolerance=0)=>results.push({id,pass:typeof expected==="number"?typeof actual==="number"&&Math.abs(actual-expected)<=tolerance:JSON.stringify(actual)===JSON.stringify(expected),actual,expected,tolerance});
 const specs=[{name:"8t",peak:12.6e15,bw:6528e9,hbm:216e9,sram:128e6},{name:"8i",peak:10.1e15,bw:8601e9,hbm:288e9,sram:384e6}];
 const roof=(s,i)=>Math.min(s.peak,s.bw*i)/1e15;
 check("ROOF-8T-RIDGE",specs[0].peak/specs[0].bw,1930.1470588235295,1e-8);check("ROOF-8I-RIDGE",specs[1].peak/specs[1].bw,1174.28206,1e-6);
 const roofline=[10,100,1000,2000].map((i,j)=>({intensity:i,values:specs.map((s,k)=>{const v=roof(s,i);check(`ROOF-${s.name}-${i}`,v,[[.06528,.6528,6.528,12.6],[.08601,.8601,8.601,10.1]][k][j],1e-10);return{name:s.name,pflops:v}})}));
 check("ROOF-LOW-8I",roof(specs[1],100)>roof(specs[0],100),true);check("ROOF-HIGH-8T",roof(specs[0],2000)>roof(specs[1],2000),true);
 const kv=(l,h,d,s,b,n)=>2*l*h*d*s*b*n;const kvRows=[];
 for(const seq of [1024,16384,131072,1048576])for(const batch of [1,2,8]){const bytes=kv(80,8,128,seq,2,batch),gib=bytes/2**30;check(`KV-${seq}-${batch}`,gib,({1024:.3125,16384:5,131072:40,1048576:320})[seq]*batch);kvRows.push({seq,batch,bytes,gib});}
 check("KV-FIT-1M-288GB",kv(80,8,128,1048576,2,1)<=specs[1].hbm,false);check("KV-FIT-128K-288GB",kv(80,8,128,131072,2,1)<=specs[1].hbm,true);check("KV-FP8-HALF",kv(80,8,128,131072,1,1),kv(80,8,128,131072,2,1)/2);
 const torus=d=>d.reduce((s,n)=>s+Math.floor(n/2),0);
 for(const [d,e] of [[[8,8,16],16],[[4,4,4],6],[[3,5,7],6],[[1,1,1],0],[[2,2,2],3]])check(`TORUS-${d.join("x")}`,torus(d),e);
 check("TORUS-BOARD-FLY-DIAMETER-REDUCTION",1-7/16,.5625);
 for(const [n,e] of [[1,0],[2,1024],[4,1536],[8,1792],[16,1920]])check(`RING-${n}`,2*(n-1)/n*1024,e);
 check("LINK-UNIT-19.2-TBPS-TO-TBPS",19.2/8,2.4);
 const scaling=[[2048,4997,57],[4096,4790,55],[8192,3689,45]].map(([chips,tpc,emfu],i)=>{const aggregate=chips*tpc,relative=tpc/4997;check(`MOE-AGG-${chips}`,aggregate,[10233856,19619840,30220288][i]);check(`MOE-REL-${chips}`,relative,[1,.9585751450870522,.7382429457674605][i],1e-9);return{chips,tokens_per_second_per_chip:tpc,aggregate,relative_per_chip_throughput:relative,emfu_percent:emfu}});
 check("MOE-AGGREGATE-GAIN",scaling[2].aggregate/scaling[0].aggregate,2.952971783069842,1e-8);
 const ber=(r,s)=>-Math.log(.05)/(r*s);check("BER-6G25-600S",ber(6.25e9,600),7.988619396143975e-13,1e-24);check("BER-DOUBLE-TIME",ber(6.25e9,1200),ber(6.25e9,600)/2,1e-24);check("BER-TARGET-1E-12-SECS",-Math.log(.05)/(6.25e9*1e-12),479.31716376863856,1e-9);
 const cost=(c,p)=>c/p;check("COST-A",cost(.09,.6),.15,1e-12);check("COST-B",cost(.12,.9),.13333333333333333,1e-12);check("COST-CHEAPER-ATTEMPT-MORE-EXPENSIVE",cost(.09,.6)>cost(.12,.9),true);check("COST-CERTAIN",cost(.12,1),.12);
 const avail=(m,r)=>m/(m+r);check("AVAIL-BASE",avail(720,4),.9944751381215469,1e-12);check("AVAIL-ILLUSTRATIVE-LOWER-REPAIR",avail(720,2.916),.995966336,1e-8);check("AVAIL-MONOTONIC",avail(720,2.916)>avail(720,4),true);
 const cp=Math.sqrt(2*120*86400),over=(t,c,m)=>c/t+t/(2*m);check("CKPT-OPTIMUM",cp,4553.679830642466,1e-8);check("CKPT-MINUTES",cp/60,75.8946638440411,1e-8);check("CKPT-LOCAL-MIN-LEFT",over(cp,120,86400)<over(cp/2,120,86400),true);check("CKPT-LOCAL-MIN-RIGHT",over(cp,120,86400)<over(cp*2,120,86400),true);
 // Educational dropless dispatcher; no real device or TPU runtime.
 function dispatch(tokens,experts,capacity){if(!Number.isInteger(experts)||experts<1||!Number.isInteger(capacity)||capacity<1)throw Error("invalid configuration");const buckets=Array.from({length:experts},()=>[]);for(const t of tokens){if(!Number.isInteger(t.expert)||t.expert<0||t.expert>=experts)throw Error("invalid expert");buckets[t.expert].push(t)}const batches=buckets.flatMap(b=>Array.from({length:Math.ceil(b.length/capacity)},(_,i)=>b.slice(i*capacity,(i+1)*capacity)));return{batches,restored:batches.flat().sort((a,b)=>a.id-b.id)}}
 for(const n of [0,1,7,64,257])for(const cap of [1,4,16])for(const skew of [false,true]){const tokens=Array.from({length:n},(_,id)=>({id,expert:skew?0:id%4,payload:(id*17)%101})),d=dispatch(tokens,4,cap);check(`DROPLESS-${n}-${cap}-${skew}-restore`,d.restored,tokens);check(`DROPLESS-${n}-${cap}-${skew}-capacity`,d.batches.every(b=>b.length<=cap),true)}
 let rejected=false;try{dispatch([{id:1,expert:4}],4,2)}catch(e){rejected=true}check("MOE-INVALID-EXPERT",rejected,true);
 // Toy noncryptographic checksum and frame lifecycle; not device DMA.
 const digest=p=>p.reduce((h,b)=>((h*31+b)>>>0),2166136261),accept=(f,e,s)=>f.epoch===e&&f.seq===s&&f.len===f.payload.length&&f.sum===digest(f.payload);
 const payload=[1,2,3,4,255],f={epoch:2,seq:17,len:payload.length,sum:digest(payload),payload};
 check("FRAME-NORMAL",accept(f,2,17),true);check("FRAME-STALE-EPOCH",accept({...f,epoch:1},2,17),false);check("FRAME-DUPLICATE",accept(f,2,18),false);check("FRAME-BAD-LENGTH",accept({...f,len:6},2,17),false);check("FRAME-BAD-DATA",accept({...f,payload:[1,2,3,4,254]},2,17),false);
 const roots={GPU0:["GPU0","SW_A","HOST"],GPU1:["GPU1","SW_A","HOST"],GPU2:["GPU2","SW_B","HOST"]},shared=o=>roots[o[0]].filter(p=>o.every(x=>roots[x].includes(p)));
 check("TOPOLOGY-SAME-BRANCH",shared(["GPU0","GPU1"]),["SW_A","HOST"]);check("TOPOLOGY-DIFFERENT-BRANCH",shared(["GPU0","GPU2"]),["HOST"]);check("TOPOLOGY-SINGLE-AMBIGUOUS",shared(["GPU0"]),["GPU0","SW_A","HOST"]);check("RL-BURST-LOWER-BOUND",1e6/28,35714.28571428572,1e-9);
 const passed=results.filter(r=>r.pass).length;return{scope:"Independent educational calculations and synthetic checks; no Google products or physical devices tested.",engine:"JavaScript V8; reproduce with Node.js",summary:{total:results.length,passed,failed:results.length-passed},roofline,kvRows,scaling,checks:results.map(r=>r.id.startsWith("DROPLESS")&&Array.isArray(r.actual)?{...r,actual:{tokens:r.actual.length},expected:{tokens:r.expected.length},comparison:"full ordered token records before summarization"}:r)};
}
const result=runLab();console.log(JSON.stringify(result,null,2));if(result.summary.failed)process.exitCode=1;
