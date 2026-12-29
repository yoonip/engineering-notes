// Intel portfolio VII: deterministic local numerical examples; no hardware or networking access.
// Run: node intel-portfolio-vii-20261229-model.mjs
// Models use explicit illustrative inputs, not Intel performance measurements.
function pos(...a){if(a.some(x=>!Number.isFinite(x)||x<=0))throw new RangeError("positive finite numbers required")}

function nonneg(...a){if(a.some(x=>!Number.isFinite(x)||x<0))throw new RangeError("nonnegative finite numbers required")}

function count(n){if(!Number.isSafeInteger(n)||n<0)throw new RangeError("nonnegative safe integer required")}

function fraction(p){if(!Number.isFinite(p)||p<0||p>1)throw new RangeError("fraction out of range")}

function wayCapacity(totalMiB,totalWays,assigned){pos(totalMiB,totalWays);count(totalWays);count(assigned);if(assigned>totalWays)throw new RangeError("invalid way count");return totalMiB*assigned/totalWays}

function demandModel(capacity,a,b,bound){pos(capacity);nonneg(a,b,bound);const offered=a+Math.min(b,bound);return {offered,excess:Math.max(0,offered-capacity),unused:Math.max(0,capacity-offered)}}

function mm1Us(mu,lambda){pos(mu);nonneg(lambda);return lambda>=mu?null:1e6/(mu-lambda)}

function percentile(a,p){if(!Array.isArray(a)||!a.length||a.some(x=>!Number.isFinite(x)))throw new RangeError("finite nonempty samples required");fraction(p);if(p===0)return Math.min(...a);const s=[...a].sort((x,y)=>x-y);return s[Math.ceil(p*s.length)-1]}

function registerPressure(live,usable){count(live);count(usable);return Math.max(0,live-usable)}

function vectorLanes(bits,elementBits){pos(bits,elementBits);count(bits);count(elementBits);if(bits%elementBits)throw new RangeError("nonintegral lanes");return bits/elementBits}

function speedupCount(before,after){pos(before,after);return before/after}

function wireMpps(gbps,frameBytes){pos(gbps);count(frameBytes);if(frameBytes<64)throw new RangeError("frame length below model minimum");return gbps*1e3/(8*(frameBytes+20))}

function cyclesPerPacket(cores,ghz,mpps){pos(cores,ghz,mpps);count(cores);return cores*ghz*1000/mpps}

function batchCost(perBatch,perPacket,batch){nonneg(perBatch,perPacket);pos(batch);count(batch);return perPacket+perBatch/batch}

function shape(A){if(!Array.isArray(A)||!A.length||!Array.isArray(A[0])||!A[0].length||A.some(r=>!Array.isArray(r)||r.length!==A[0].length||r.some(x=>!Number.isFinite(x))))throw new RangeError("rectangular finite nonempty matrix required");return [A.length,A[0].length]}

function matmul(A,B){const [m,k]=shape(A),[bk,n]=shape(B);if(k!==bk)throw new RangeError("shape mismatch");return Array.from({length:m},(_,i)=>Array.from({length:n},(_,j)=>A[i].reduce((sum,v,t)=>sum+v*B[t][j],0)))}

function blockedMatmul(A,B,tile){const [m,k]=shape(A),[bk,n]=shape(B);if(k!==bk)throw new RangeError("shape mismatch");pos(tile);count(tile);const C=Array.from({length:m},()=>Array(n).fill(0));for(let ii=0;ii<m;ii+=tile)for(let kk=0;kk<k;kk+=tile)for(let jj=0;jj<n;jj+=tile)for(let i=ii;i<Math.min(ii+tile,m);i++)for(let t=kk;t<Math.min(kk+tile,k);t++)for(let j=jj;j<Math.min(jj+tile,n);j++)C[i][j]+=A[i][t]*B[t][j];return C}

function gemmModel(n){pos(n);count(n);return {flopConvention:2*n**3,minimumBytes:12*n*n,idealFlopsPerByte:n/6}}

function quantInt8(x,s){if(!Number.isFinite(x))throw new RangeError("finite input required");pos(s);const v=x/s;const nearest=Math.sign(v)*Math.floor(Math.abs(v)+.5);return Math.max(-127,Math.min(127,nearest))}

function softmax(a){if(!Array.isArray(a)||!a.length||a.some(x=>!Number.isFinite(x)))throw new RangeError("finite nonempty vector required");const m=Math.max(...a),e=a.map(x=>Math.exp(x-m)),s=e.reduce((a,b)=>a+b,0);return e.map(x=>x/s)}

function csrBytes(rows,nnz){count(rows);count(nnz);return 12*nnz+4*(rows+1)}

function complexInput(a){if(!Array.isArray(a)||!a.length||a.some(z=>!Array.isArray(z)||z.length!==2||z.some(x=>!Number.isFinite(x))))throw new RangeError("finite nonempty complex pairs required")}

function dft(a,inverse=false){complexInput(a);const n=a.length,sign=inverse?1:-1;return Array.from({length:n},(_,k)=>{let re=0,im=0;for(let t=0;t<n;t++){const th=sign*2*Math.PI*k*t/n,c=Math.cos(th),s=Math.sin(th);re+=a[t][0]*c-a[t][1]*s;im+=a[t][0]*s+a[t][1]*c}return [re/(inverse?n:1),im/(inverse?n:1)]})}

function fft(a,inverse=false){complexInput(a);const n=a.length;if(!Number.isInteger(Math.log2(n)))throw new RangeError("radix-2 needs power-of-two size");const sign=inverse?1:-1;function rec(x){if(x.length===1)return [[...x[0]]];const ev=rec(x.filter((_,i)=>i%2===0)),od=rec(x.filter((_,i)=>i%2===1)),out=Array(x.length);for(let k=0;k<ev.length;k++){const th=sign*2*Math.PI*k/x.length,c=Math.cos(th),s=Math.sin(th),r=od[k][0]*c-od[k][1]*s,j=od[k][0]*s+od[k][1]*c;out[k]=[ev[k][0]+r,ev[k][1]+j];out[k+ev.length]=[ev[k][0]-r,ev[k][1]-j]}return out}return rec(a).map(([r,i])=>[r/(inverse?n:1),i/(inverse?n:1)])}

function amdahl(serial,workers){fraction(serial);pos(workers);count(workers);return 1/(serial+(1-serial)/workers)}

function mixedArea(logic,other,scale){nonneg(logic,other,scale);pos(logic+other);return logic*scale+other}

function poissonYield(areaMm2,densityCm2){nonneg(areaMm2,densityCm2);return Math.exp(-areaMm2/100*densityCm2)}

function independentProduct(p){if(!Array.isArray(p)||!p.length)throw new RangeError("nonempty probability list");p.forEach(fraction);return p.reduce((a,b)=>a*b,1)}

function goodDieCost(cost,gross,yieldFraction){nonneg(cost);pos(gross);count(gross);fraction(yieldFraction);if(yieldFraction===0)return null;return cost/(gross*yieldFraction)}

function breakEven(nreA,nreB,varA,varB){nonneg(nreA,nreB,varA,varB);return nreB>=nreA&&varA>varB?(nreB-nreA)/(varA-varB):null}

function run(){
 const checks=[];function check(name,ok){if(!ok)throw Error("FAIL "+name);checks.push(name)}
 const close=(a,b)=>Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(b));
 const arraysClose=(a,b)=>Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>Array.isArray(x)?arraysClose(x,b[i]):close(x,b[i]));
 function rejects(fn){try{fn();return false}catch(e){return e instanceof RangeError}}
 check("RDT 12 ways",wayCapacity(32,16,12)===24);
 check("RDT 4 ways",wayCapacity(32,16,4)===8);
 check("RDT zero allocation model",wayCapacity(32,16,0)===0);
 check("RDT oversubscribed demand",demandModel(100,30,90,90).excess===20);
 check("RDT bounded demand",demandModel(100,30,90,60).unused===10);
 check("queue 80 percent",close(mm1Us(1e5,8e4),50));
 check("queue 95 percent",close(mm1Us(1e5,95e3),200));
 check("queue 99 percent",close(mm1Us(1e5,99e3),1000));
 check("queue saturation undefined",mm1Us(1e5,1e5)===null);
 check("nearest-rank p99",percentile([5,1,2,3,4],.99)===5);
 check("nearest-rank p50",percentile([5,1,2,3,4],.5)===3);
 check("APX baseline pressure",registerPressure(24,12)===12);
 check("APX enlarged pressure",registerPressure(24,28)===0);
 check("SIMD 128",vectorLanes(128,32)===4);
 check("SIMD 256",vectorLanes(256,32)===8);
 check("SIMD 512",vectorLanes(512,32)===16);
 check("instruction count speedup",close(speedupCount(100,90),10/9));
 check("wire 100G minimum",close(wireMpps(100,64),148.8095238095238));
 check("wire 200G large",close(wireMpps(200,1518),16.254876462938883));
 check("cycles per packet",close(cyclesPerPacket(16,3,wireMpps(100,64)),322.56));
 check("batch one",batchCost(160,100,1)===260);
 check("batch eight",batchCost(160,100,8)===120);
 check("batch thirty-two",batchCost(160,100,32)===105);
 const A=[[1,2,3],[4,5,6]],B=[[7,8],[9,10],[11,12]],expected=[[58,64],[139,154]];
 check("GEMM fixed oracle",arraysClose(matmul(A,B),expected));
 check("blocked GEMM fixed oracle",arraysClose(blockedMatmul(A,B,2),expected));
 const C=Array.from({length:5},(_,i)=>Array.from({length:7},(_,j)=>(i*7+j)%9-4)),D=Array.from({length:7},(_,i)=>Array.from({length:3},(_,j)=>(i*3+j)%7-3));
 for(const t of [1,2,3,4,8])check("rectangular GEMM tile "+t,arraysClose(blockedMatmul(C,D,t),matmul(C,D)));
 check("GEMM operation convention",gemmModel(1024).flopConvention===2147483648);
 check("GEMM minimum bytes",gemmModel(1024).minimumBytes===12582912);
 check("quant saturation positive",quantInt8(5,1/127)===127);
 check("quant saturation negative",quantInt8(-5,1/127)===-127);
 check("quant tie away from zero",quantInt8(-.5,1)===-1&&quantInt8(.5,1)===1);
 const qValues=[-1,-.5,0,.5,1],scale=1/127,q=qValues.map(x=>quantInt8(x,scale)),errors=qValues.map((x,i)=>Math.abs(x-q[i]*scale));
 check("quant error bound",Math.max(...errors)<=scale/2+1e-12);
 check("int8 dot bound",127**2*4096===66064384);
 const sm=softmax([1000,1001,1002]);
 check("softmax finite",sm.every(Number.isFinite));
 check("softmax normalized",close(sm.reduce((a,b)=>a+b,0),1));
 check("softmax shift invariant",arraysClose(sm,softmax([0,1,2])));
 check("softmax order",sm[0]<sm[1]&&sm[1]<sm[2]);
 check("CSR storage",csrBytes(1000,10000)===124004);
 const sig=Array.from({length:8},(_,i)=>[Math.cos(2*Math.PI*i/8),0]),imp=Array.from({length:8},(_,i)=>[i===0?1:0,0]),spec=fft(sig);
 check("DFT impulse",arraysClose(dft(imp),Array.from({length:8},()=>[1,0])));
 check("FFT equals independent DFT",arraysClose(spec,dft(sig)));
 check("FFT known cosine bins",close(spec[1][0],4)&&close(spec[7][0],4)&&spec.every((z,i)=>i===1||i===7||Math.hypot(...z)<1e-9));
 check("FFT inverse round trip",arraysClose(fft(spec,true),sig));
 check("FFT singleton",arraysClose(fft([[2,-1]]),[[2,-1]]));
 check("Amdahl law",close(amdahl(.1,16),6.4));
 check("mixed area",mixedArea(50,50,.6)===80);
 check("independent assembly yield",close(independentProduct([.9,.95,.98]),.8379));
 check("Poisson 100mm2",close(poissonYield(100,.2),Math.exp(-.2)));
 check("Poisson 80mm2",close(poissonYield(80,.2),Math.exp(-.16)));
 check("good die cost X",close(goodDieCost(8000,600,.8),50/3));
 check("good die cost Y",close(goodDieCost(12000,850,.85),12000/722.5));
 check("NRE break-even",breakEven(1e7,25e6,30,20)===1.5e6);
 check("no break-even under model",breakEven(1e7,25e6,20,30)===null);
 check("reject invalid ways",rejects(()=>wayCapacity(32,16,17)));
 check("reject short frame",rejects(()=>wireMpps(100,32)));
 check("reject malformed matrix",rejects(()=>matmul([[1,2]],[[1,2]])));
 check("reject unsupported FFT size",rejects(()=>fft([[1,0],[2,0],[3,0]])));
 check("reject nonfinite softmax",rejects(()=>softmax([0,Infinity])));
 check("zero yield undefined cost",goodDieCost(8000,600,0)===null);
 return {classification:"EDUCATIONAL_SOFTWARE_AND_ARITHMETIC_NOT_INTEL_HARDWARE_OR_LIBRARY_MEASUREMENT",selfTest:{status:"PASS",checks:checks.length,names:checks,execution:"JavaScript execution environment; standalone Node.js not separately run"},rdt:{wayCapacityMiB:[wayCapacity(32,16,12),wayCapacity(32,16,4)],shared:demandModel(100,30,90,90),bounded:demandModel(100,30,90,60),queue:[80000,95000,99000].map(lambda=>({lambda,meanUs:mm1Us(100000,lambda)}))},isa:{pressure:[registerPressure(24,12),registerPressure(24,28)],lanes:[128,256,512].map(bits=>({bits,lanes32bit:vectorLanes(bits,32)})),sameCpiClockSpeedup:speedupCount(100,90)},network:{wireRates:[25,100,200].map(gbps=>({gbps,minFrameMpps:wireMpps(gbps,64),largeFrameMpps:wireMpps(gbps,1518)})),assumed16CoreCyclesPerPacket:cyclesPerPacket(16,3,wireMpps(100,64)),batch:[1,8,32].map(size=>({size,cycles:batchCost(160,100,size)}))},numerical:{gemmOracle:expected,gemm1024:gemmModel(1024),quant:{values:qValues,scale,encoded:q,maxError:Math.max(...errors)},softmax:sm,csrBytes:csrBytes(1000,10000),fftCosine:spec,amdahl16:amdahl(.1,16)},foundry:{mixedAreaMm2:mixedArea(50,50,.6),independentAssemblyProbability:independentProduct([.9,.95,.98]),poisson:[100,80].map(area=>({areaMm2:area,yield:poissonYield(area,.2)})),assumedGoodDieCost:[goodDieCost(8000,600,.8),goodDieCost(12000,850,.85)],assumedNreBreakEvenUnits:breakEven(1e7,25e6,30,20)}}
}

console.log(JSON.stringify(run(),null,2));
