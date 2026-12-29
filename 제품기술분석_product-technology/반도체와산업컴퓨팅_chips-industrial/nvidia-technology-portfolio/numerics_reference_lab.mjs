// NVIDIA numerics reference laboratory — independent educational CPU models.
// Run with Node.js 18+: node numerics_reference_lab.mjs
function referenceLab() {
  "use strict";
  const tests=[], results={};
  function check(name, condition){tests.push({name,pass:!!condition});}
  const close=(a,b,tol=1e-9)=>Math.abs(a-b)<=tol;
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  function expectError(fn){try{fn();return false;}catch{return true;}}
  function dft(x,inverse=false){
    if(!x.length)throw Error("empty input");
    const n=x.length,s=inverse?1:-1;
    return Array.from({length:n},(_,k)=>{
      let re=0,im=0;
      for(let t=0;t<n;t++){
        const [a,b]=x[t],theta=s*2*Math.PI*k*t/n,c=Math.cos(theta),q=Math.sin(theta);
        re+=a*c-b*q;im+=a*q+b*c;
      }
      return inverse?[re/n,im/n]:[re,im];
    });
  }
  const signal=[[1,0],[2,0],[3,0],[4,0]],freq=dft(signal),back=dft(freq,true);
  const impulse=dft([[1,0],[0,0],[0,0],[0,0]]);
  check("MathDx DFT impulse",impulse.every(([a,b])=>close(a,1)&&close(b,0)));
  check("MathDx DFT roundtrip",back.every(([a,b],i)=>close(a,signal[i][0])&&close(b,0)));
  check("MathDx DFT DC",close(freq[0][0],10)&&close(freq[0][1],0));
  results.dft=freq.map(z=>z.map(a=>Math.abs(a)<1e-10?0:Number(a.toFixed(6))));
  function applyA(x){return x.map((v,i)=>2*v-(x[i-1]??0)-(x[i+1]??0));}
  function residual(x,b){return b.map((v,i)=>v-applyA(x)[i]);}
  const norm=x=>Math.hypot(...x);
  function relax(x,b,steps){
    for(let k=0;k<steps;k++){const r=residual(x,b);x=x.map((v,i)=>v+r[i]/3);}
    return x;
  }
  function restrict(r){
    return Array.from({length:(r.length-1)/2},(_,j)=>(r[2*j]+2*r[2*j+1]+r[2*j+2])/4);
  }
  function prolong(c){
    const out=Array(2*c.length+1).fill(0);
    for(let i=0;i<out.length;i++){
      if(i%2)out[i]=c[(i-1)/2];
      else out[i]=((c[i/2-1]??0)+(c[i/2]??0))/2;
    }return out;
  }
  function cycle(x,b){
    if(b.length===1)return [b[0]/2];
    x=relax(x,b,2);
    const rc=restrict(residual(x,b)).map(v=>4*v);
    const e=prolong(cycle(Array(rc.length).fill(0),rc));
    return relax(x.map((v,i)=>v+e[i]),b,2);
  }
  const b=Array(15).fill(1),z=Array(15).fill(0);
  const jac=relax(z,b,12);
  let mg=z;
  for(let i=0;i<3;i++)mg=cycle(mg,b);
  const jrel=norm(residual(jac,b))/norm(b),mrel=norm(residual(mg,b))/norm(b);
  check("AmgX Jacobi decreases residual",jrel<1);
  check("AmgX illustrative V-cycle residual",mrel<.01);
  check("AmgX prolong/restrict size",prolong(restrict(b)).length===b.length);
  results.poisson={n:15,jacobi12:jrel,vcycle3:mrel};
  function kmeans1d(xs,centers,steps){
    let c=centers.slice(),assign=[];
    for(let t=0;t<steps;t++){
      assign=xs.map(x=>c.reduce((best,v,i)=>Math.abs(x-v)<Math.abs(x-c[best])?i:best,0));
      c=c.map((v,i)=>{const g=xs.filter((_,j)=>assign[j]===i);return g.length?g.reduce((s,x)=>s+x,0)/g.length:v;});
    }
    assign=xs.map(x=>c.reduce((best,v,i)=>Math.abs(x-v)<Math.abs(x-c[best])?i:best,0));
    return {centers:c,inertia:xs.reduce((s,x,i)=>s+(x-c[assign[i]])**2,0)};
  }
  const km=kmeans1d([0,2,8,10],[0,10],5);
  check("cuML centroid reference",eq(km.centers,[1,9]));
  check("cuML objective",km.inertia===4);
  results.kmeans=km;
  function classifyPoint(point,polygon,eps=1e-12){
    const [x,y]=point;let inside=false;
    for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
      const [ax,ay]=polygon[j],[bx,by]=polygon[i];
      const cross=(x-ax)*(by-ay)-(y-ay)*(bx-ax);
      if(Math.abs(cross)<=eps&&x>=Math.min(ax,bx)-eps&&x<=Math.max(ax,bx)+eps&&y>=Math.min(ay,by)-eps&&y<=Math.max(ay,by)+eps)return "boundary";
      if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)inside=!inside;
    }return inside?"inside":"outside";
  }
  const polygon=[[0,0],[4,0],[4,3],[0,3]];
  const points=[[2,1],[5,1],[4,2]].map(p=>classifyPoint(p,polygon));
  check("cuSpatial point classes",eq(points,["inside","outside","boundary"]));
  function haversine(a,b,r=6371){
    const d=Math.PI/180,dp=(b[0]-a[0])*d,dl=(b[1]-a[1])*d;
    const q=Math.sin(dp/2)**2+Math.cos(a[0]*d)*Math.cos(b[0]*d)*Math.sin(dl/2)**2;
    return 2*r*Math.asin(Math.sqrt(Math.max(0,Math.min(1,q))));
  }
  const km1=haversine([0,0],[0,1]);
  check("cuSpatial one-degree equator",close(km1,111.19492664455873,1e-7));
  check("cuSpatial zero distance",haversine([20,20],[20,20])===0);
  results.gis={points,equatorialDegreeKm:km1};
  function dice(a,b){
    if(a.length!==b.length)throw Error("shape mismatch");
    let both=0,na=0,nb=0;
    for(let i=0;i<a.length;i++){na+=+!!a[i];nb+=+!!b[i];both+=+(!!a[i]&&!!b[i]);}
    return na+nb===0?1:2*both/(na+nb);
  }
  function coverage(n,w,step){
    if(n<w||step<1||step>w)throw Error("invalid window");
    const starts=[];
    for(let i=0;i<=n-w;i+=step)starts.push(i);
    if(starts.at(-1)!==n-w)starts.push(n-w);
    return Array.from({length:n},(_,i)=>starts.filter(s=>s<=i&&i<s+w).length);
  }
  const dc=dice([1,1,0,0],[1,0,1,0]),cov=coverage(11,4,3);
  check("MONAI Dice reference",dc===.5);
  check("MONAI empty masks documented convention",dice([0],[0])===1);
  check("MONAI shape rejection",expectError(()=>dice([1],[1,0])));
  check("MONAI window coverage",cov.every(v=>v>0));
  results.imaging={dice:dc,coverage:cov};
  function rayBox(o,d,lo,hi){
    let near=0,far=Infinity;
    for(let i=0;i<3;i++){
      if(d[i]===0){if(o[i]<lo[i]||o[i]>hi[i])return null;continue;}
      const a=(lo[i]-o[i])/d[i],b=(hi[i]-o[i])/d[i];
      near=Math.max(near,Math.min(a,b));far=Math.min(far,Math.max(a,b));
      if(near>far)return null;
    }return [near,far];
  }
  const hit=rayBox([-2,.5,.5],[1,0,0],[0,0,0],[1,1,1]);
  check("OptiX reference ray box hit",eq(hit,[2,3]));
  check("OptiX reference parallel miss",rayBox([-2,2,.5],[1,0,0],[0,0,0],[1,1,1])===null);
  check("OptiX reference ray inside",eq(rayBox([.5,.5,.5],[1,0,0],[0,0,0],[1,1,1]),[0,.5]));
  results.ray=hit;
  class Pool{
    constructor(n){this.free=[[0,n]];this.live=new Map();}
    allocate(n){
      if(!Number.isInteger(n)||n<=0)throw Error("invalid size");
      const i=this.free.findIndex(([,s])=>s>=n);if(i<0)return null;
      const [p,s]=this.free[i];
      if(s===n)this.free.splice(i,1);else this.free[i]=[p+n,s-n];
      this.live.set(p,n);return p;
    }
    release(p){
      if(!this.live.has(p))throw Error("unknown allocation");
      this.free.push([p,this.live.get(p)]);this.live.delete(p);this.free.sort((a,b)=>a[0]-b[0]);
      const merged=[];for(const [x,n] of this.free){
        const prev=merged.at(-1);if(prev&&prev[0]+prev[1]===x)prev[1]+=n;else merged.push([x,n]);
      }this.free=merged;
    }
  }
  const pool=new Pool(100),pa=pool.allocate(30),pb=pool.allocate(40),pc=pool.allocate(30);
  pool.release(pa);pool.release(pc);
  const frag=pool.free.map(x=>x.slice()),blocked=pool.allocate(50);
  check("RMM fragmentation model",blocked===null&&frag.reduce((s,x)=>s+x[1],0)===60);
  pool.release(pb);
  check("RMM coalescing",eq(pool.free,[[0,100]]));
  check("RMM double-release rejection",expectError(()=>pool.release(pb)));
  results.memory={fragmented:frag,freeBytes:60,largestFree:30,afterCoalesce:pool.free};
  function chainCosts(a,b,c,d){return {left:a*b*c+a*c*d,right:b*c*d+a*b*d};}
  function matmul(a,b){return a.map(r=>Array.from({length:b[0].length},(_,j)=>r.reduce((s,v,k)=>s+v*b[k][j],0)));}
  const costs=chainCosts(2,50,3,100),A=[[1,2],[3,4]],B=[[2,0],[1,2]],C=[[1,1],[0,1]];
  check("cuTensorNet chain path equivalence",eq(matmul(matmul(A,B),C),matmul(A,matmul(B,C))));
  check("cuTensorNet path cost",costs.left===900&&costs.right===25000);
  const bell=[1/Math.sqrt(2),0,0,1/Math.sqrt(2)];
  const reduced=[bell[0]**2+bell[1]**2,bell[2]**2+bell[3]**2];
  check("cuTensorNet Bell marginal",reduced.every(x=>close(x,.5)));
  results.tensor={macCosts:costs,marginal:reduced};
  function fedavg(updates){
    if(!updates.length||updates.some(x=>x.n<=0||x.values.length!==updates[0].values.length))throw Error("invalid updates");
    const n=updates.reduce((s,x)=>s+x.n,0);
    return updates[0].values.map((_,i)=>updates.reduce((s,x)=>s+x.n*x.values[i],0)/n);
  }
  const fa=fedavg([{n:100,values:[2,4]},{n:300,values:[6,8]}]);
  check("FLARE weighted aggregation",eq(fa,[5,7]));
  check("FLARE reject shape mismatch",expectError(()=>fedavg([{n:1,values:[1]},{n:1,values:[2,3]}])));
  results.federated={weighted:fa,unweighted:[4,6]};
  function canonical(x){
    if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
    if(x&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
    return JSON.stringify(x);
  }
  const conf={source:"synthetic kernel A",arch:"sm_90",flags:["-O2","-DTEST=1"],compiler:"example-1",headers:["sha-example"]};
  const key=canonical(conf);
  check("NVRTC cache canonical object order",key===canonical({headers:conf.headers,compiler:conf.compiler,flags:conf.flags,arch:conf.arch,source:conf.source}));
  check("NVRTC cache target change",key!==canonical({...conf,arch:"sm_100"}));
  check("NVRTC cache flag order retained",key!==canonical({...conf,flags:conf.flags.slice().reverse()}));
  check("NVRTC cache header change",key!==canonical({...conf,headers:["changed"]}));
  results.jit={canonicalKeyExample:key};
  return {scope:"CPU-only JavaScript reference models; no GPU, SDK, private data, hardware or external system",passed:tests.filter(t=>t.pass).length,total:tests.length,tests,results};
}

const report = referenceLab();
console.log(JSON.stringify(report, null, 2));
if (report.passed !== report.total) process.exitCode = 1;
