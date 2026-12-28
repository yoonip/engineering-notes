// Intel portfolio V: deterministic educational arithmetic; no hardware control or dependencies.
// Run using Node.js: node intel-portfolio-v-20261228-model.mjs
// null PSNR means perfect match (+infinity); null precision means undefined.
function positive(...xs){if(xs.some(x=>!Number.isFinite(x)||x<=0))throw new RangeError("positive finite values required")}

function fraction(x){if(!Number.isFinite(x)||x<0||x>1)throw new RangeError("fraction outside [0,1]")}

function nonnegative(...xs){if(xs.some(x=>!Number.isFinite(x)||x<0))throw new RangeError("nonnegative finite values required")}

function memoryBW(channels,dataBits,mtps){positive(channels,dataBits,mtps);return channels*dataBits/8*mtps/1000}

function casNs(cl,mtps){positive(cl,mtps);return cl*2000/mtps}

function tierLatency(near,far,h){positive(near,far);fraction(h);if(far<near)throw new RangeError("model assumes far >= near");return {meanNs:near*h+far*(1-h),p99Ns:h>=.99?near:far}}

function tierBW(near,far,farFraction){positive(near,far);fraction(farFraction);return Math.min(farFraction===1?Infinity:near/(1-farFraction),farFraction===0?Infinity:far/farFraction)}

function cpi(base,branchFraction,missFraction,penalty){positive(base);fraction(branchFraction);fraction(missFraction);nonnegative(penalty);return base+branchFraction*missFraction*penalty}

function amat(hit,missFraction,extra){positive(hit);fraction(missFraction);nonnegative(extra);return hit+missFraction*extra}

function frameBytes(w,h,bytesPerPixel){positive(w,h,bytesPerPixel);return w*h*bytesPerPixel}

function frameTraffic(w,h,bpp,fps,streams,passes){positive(fps,streams,passes);return frameBytes(w,h,bpp)*fps*streams*passes/1e9}

function psnr(maxValue,mse){positive(maxValue);nonnegative(mse);return mse===0?null:10*Math.log10(maxValue*maxValue/mse)}

function pipe(stagesMs){if(!Array.isArray(stagesMs)||stagesMs.length===0)throw new RangeError("need stages");positive(...stagesMs);return {serialLatencyMs:stagesMs.reduce((a,b)=>a+b,0),idealPipelineFps:1000/Math.max(...stagesMs)}}

function energy(kw,h,pue){positive(kw,h,pue);if(pue<1)throw new RangeError("PUE >=1");return {itKwh:kw*h,facilityKwh:kw*h*pue}}

function thermalRise(w,theta,t,tau){positive(w,theta,tau);nonnegative(t);return w*theta*(-Math.expm1(-t/tau))}

function flowLpm(w,cp,deltaT,densityKgL=1){positive(w,cp,deltaT,densityKgL);return w/(cp*deltaT)/densityKgL*60}

function goodputPerJ(requestsPerSec,watts){nonnegative(requestsPerSec);positive(watts);return requestsPerSec/watts}

function confusion(tp,fp,tn,fn){nonnegative(tp,fp,tn,fn);if(![tp,fp,tn,fn].every(Number.isInteger)||tp+fp+tn+fn===0)throw new RangeError("invalid counts");return {tp,fp,tn,fn,accuracy:(tp+tn)/(tp+fp+tn+fn),precision:tp+fp===0?null:tp/(tp+fp),recall:tp+fn===0?null:tp/(tp+fn),specificity:tn+fp===0?null:tn/(tn+fp)}}

function queueGrowth(offered,capacity){nonnegative(offered,capacity);return Math.max(0,offered-capacity)}

function missesPpm(misses,attempts){positive(attempts);nonnegative(misses);if(!Number.isInteger(misses)||!Number.isInteger(attempts)||misses>attempts)throw new RangeError("invalid counts");return 1e6*misses/attempts}

function run(){
 let checks=0;const close=(a,b)=>Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(b));function check(name,condition){if(!condition)throw Error("FAIL "+name);checks++}
 check("8-channel 6400",close(memoryBW(8,64,6400),409.6));
 check("12-channel 8800",close(memoryBW(12,64,8800),844.8));
 check("CAS arithmetic",close(casNs(46,6400),14.375));
 check("near 90 percent mean",close(tierLatency(100,250,.9).meanNs,115));
 check("near 98 percent p99",tierLatency(100,250,.98).p99Ns===250);
 check("all near",tierLatency(100,250,1).p99Ns===100);
 check("near 50 percent bandwidth",close(tierBW(400,40,.5),80));
 check("near only bandwidth",tierBW(400,40,0)===400);
 check("far only bandwidth",tierBW(400,40,1)===40);
 check("branch CPI",close(cpi(.7,.2,.05,15),.85));
 check("AMAT",close(amat(4,.05,40),6));
 check("4K NV12 bytes",frameBytes(3840,2160,1.5)===12441600);
 check("4K P010 bytes",frameBytes(3840,2160,3)===24883200);
 check("16-stream one pass",close(frameTraffic(1920,1080,1.5,30,16,1),1.492992));
 check("16-stream two passes",close(frameTraffic(1920,1080,1.5,30,16,2),2.985984));
 check("PSNR",close(psnr(255,10),38.1308036086791));
 check("PSNR perfect encoded as null",psnr(255,0)===null);
 check("serial pipeline",pipe([3,2,10,4]).serialLatencyMs===19);
 check("ideal pipeline rate",pipe([3,2,10,4]).idealPipelineFps===100);
 check("PUE 1.2",close(energy(100,24,1.2).facilityKwh,2880));
 check("PUE 1.4",close(energy(100,24,1.4).facilityKwh,3360));
 check("thermal initial",thermalRise(350,.08,0,60)===0);
 check("thermal tau",close(thermalRise(350,.08,60,60),28*(1-Math.exp(-1))));
 check("water heat balance",close(flowLpm(80000,4180,10),114.83253588516747));
 check("service efficiency",close(goodputPerJ(18000,80000),.225));
 const cm=confusion(95,99,9801,5);
 check("accuracy",close(cm.accuracy,.9896));
 check("precision",close(cm.precision,95/194));
 check("recall",close(cm.recall,.95));
 check("undefined precision",confusion(0,0,5,2).precision===null);
 check("backlog",queueGrowth(120,100)===20);
 check("no backlog",queueGrowth(100,120)===0);
 check("deadline ppm",missesPpm(5,1000000)===5);
 let err=false;try{tierLatency(100,250,1.1)}catch(e){err=e instanceof RangeError}check("reject invalid hit fraction",err);
 err=false;try{energy(100,24,.9)}catch(e){err=e instanceof RangeError}check("reject invalid PUE",err);
 return {classification:"EDUCATIONAL_MODELS_NOT_INTEL_HARDWARE_MEASUREMENTS",selfTest:{status:"PASS",checks,execution:"JavaScript execution environment; standalone Node.js not separately run"},memory:{bandwidth:[6400,8000,8800].map(mtps=>({mtps,eightChannelsGBps:memoryBW(8,64,mtps),twelveChannelsGBps:memoryBW(12,64,mtps)})),casExamples:[{cl:46,mtps:6400,ns:casNs(46,6400)},{cl:64,mtps:8800,ns:casNs(64,8800)}],tierLatencyAssumptions:{nearNs:100,farNs:250},tierLatency:[.5,.9,.98,1].map(h=>({nearFraction:h,...tierLatency(100,250,h)})),tierBWAssumptions:{nearGBps:400,farGBps:40},tierBW:[0,.1,.5,1].map(f=>({farFraction:f,GBps:tierBW(400,40,f)}))},microarchitecture:{cpi:cpi(.7,.2,.05,15),amatCycles:amat(4,.05,40)},media:{frame4KNV12Bytes:frameBytes(3840,2160,1.5),frame4KP010Bytes:frameBytes(3840,2160,3),streams1080p30NV12OnePassGBps:frameTraffic(1920,1080,1.5,30,16,1),twoPassGBps:frameTraffic(1920,1080,1.5,30,16,2),psnrDb:psnr(255,10),pipeline:pipe([3,2,10,4])},rack:{pue12:energy(100,24,1.2),pue14:energy(100,24,1.4),thermalRiseK:[0,60,180].map(t=>({seconds:t,rise:thermalRise(350,.08,t,60)})),assumedWaterFlowLpm:flowLpm(80000,4180,10),goodputPerJ:[goodputPerJ(20000,100000),goodputPerJ(18000,80000)]},industrial:{confusion:cm,backlogFramesPerSecond:queueGrowth(120,100),deadlineMissPpm:missesPpm(5,1000000)}}
}

console.log(JSON.stringify(run(),null,2));
