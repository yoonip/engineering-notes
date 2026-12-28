// Intel portfolio IV: educational arithmetic only; no hardware control.
// Run using Node.js: node intel-portfolio-iv-20261228-model.mjs
function positive(...xs){if(xs.some(x=>!Number.isFinite(x)||x<=0))throw new RangeError("positive finite values required")}

function rayleigh(lambdaNm,na,k1,k2){positive(lambdaNm,na,k1,k2);return {cdNm:k1*lambdaNm/na,dofNm:k2*lambdaNm/(na*na)}}

function poissonYield(defectsCm2,areaCm2){positive(areaCm2);if(!Number.isFinite(defectsCm2)||defectsCm2<0)throw new RangeError("invalid density");return Math.exp(-defectsCm2*areaCm2)}

function goodDieCost(cost,dies,yieldFraction){positive(cost,dies,yieldFraction);if(yieldFraction>1||!Number.isInteger(dies))throw new RangeError("invalid yield or die count");return cost/(dies*yieldFraction)}

function pipelineGBps(widthBits,mhz,ii){positive(widthBits,mhz,ii);return widthBits/8*mhz/1000/ii}

function stageModel(logicNs,overheadNs,stages){positive(logicNs,overheadNs,stages);if(!Number.isInteger(stages))throw new RangeError("invalid stages");const periodNs=logicNs/stages+overheadNs;return {periodNs,clockMHz:1000/periodNs,latencyNs:stages*periodNs}}

function nrzPayload(lineGbps){positive(lineGbps);return {encodedPayloadGbps:lineGbps*64/66,unitIntervalPs:1000/lineGbps}}

function offloadBreakEvenBytes(cpuGBps,accGBps,overheadUs){positive(cpuGBps,accGBps,overheadUs);return accGBps<=cpuGBps?null:(overheadUs*1e-6)/(1/(cpuGBps*1e9)-1/(accGBps*1e9))}

function copyTiming(bytes,cpuGBps,accGBps,overheadUs){positive(bytes,cpuGBps,accGBps,overheadUs);return {cpuUs:bytes/cpuGBps/1000,accUs:overheadUs+bytes/accGBps/1000}}

function queueUs(arrivalsPerSec,servicePerSec){positive(arrivalsPerSec,servicePerSec);return arrivalsPerSec>=servicePerSec?null:1e6/(servicePerSec-arrivalsPerSec)}

function availability(mtbfHours,mttrHours){positive(mtbfHours,mttrHours);return mtbfHours/(mtbfHours+mttrHours)}

function displayGbps(w,h,hz,bpp){positive(w,h,hz,bpp);return w*h*hz*bpp/1e9}

function qamBits(order){positive(order);const bits=Math.log2(order);if(!Number.isInteger(bits))throw new RangeError("expected power-of-two alphabet");return bits}

function wirelessBound(phyGbps,efficiency,backhaulGbps){positive(phyGbps,efficiency,backhaulGbps);if(efficiency>1)throw new RangeError("invalid efficiency");return Math.min(phyGbps*efficiency,backhaulGbps)}

function offloadVector(elements,bytesPerElement,deviceGBps,linkGBps){positive(elements,bytesPerElement,deviceGBps,linkGBps);const bytes=elements*bytesPerElement*3;return {minTrafficBytes:bytes,idealKernelMs:bytes/deviceGBps/1e6,assumedTransferMs:bytes/linkGBps/1e6}}

function run(){
 let count=0;const close=(x,y)=>Math.abs(x-y)<=1e-9*Math.max(1,Math.abs(y));function check(name,ok){if(!ok)throw new Error("FAIL "+name);count++}
 const nxe=rayleigh(13.5,.33,.4,.5),exe=rayleigh(13.5,.55,.4,.5);
 check("CD ratio",close(exe.cdNm/nxe.cdNm,.6));
 check("DOF ratio",close(exe.dofNm/nxe.dofNm,.36));
 check("NXE CD",close(nxe.cdNm,16.3636363636));
 check("EXE DOF",close(exe.dofNm,22.3140495868));
 check("zero density",poissonYield(0,2)===1);
 check("yield",close(poissonYield(.2,2),.6703200460356393));
 check("good die cost",close(goodDieCost(15000,500,.8),37.5));
 check("pipeline",close(pipelineGBps(256,200,1),6.4));
 check("pipeline II2",close(pipelineGBps(256,200,2),3.2));
 check("stage timing",close(stageModel(8,1,4).clockMHz,1000/3));
 check("NRZ interval",close(nrzPayload(28.1).unitIntervalPs,1000/28.1));
 check("encoding bound",close(nrzPayload(28.1).encodedPayloadGbps,27.24848484848));
 check("offload break even",close(offloadBreakEvenBytes(20,40,2),80000));
 check("no break even",offloadBreakEvenBytes(40,20,2)===null);
 check("4KiB copy",close(copyTiming(4096,20,40,2).cpuUs,.2048));
 check("1MiB offload",close(copyTiming(1048576,20,40,2).accUs,28.2144));
 check("queue low load",close(queueUs(80000,100000),50));
 check("queue saturation",queueUs(100000,100000)===null);
 check("queue high load",close(queueUs(99000,100000),1000));
 check("availability",close(availability(1000,2),1000/1002));
 check("4K60",close(displayGbps(3840,2160,60,24),11.943936));
 check("8K60",close(displayGbps(7680,4320,60,30),59.71968));
 check("QAM ratio",close(qamBits(4096)/qamBits(1024),1.2));
 check("backhaul bound",close(wirelessBound(5.8,.6,2.5),2.5));
 check("vector traffic",offloadVector(1e7,4,400,25).minTrafficBytes===120000000);
 check("vector kernel",close(offloadVector(1e7,4,400,25).idealKernelMs,.3));
 check("vector transfer",close(offloadVector(1e7,4,400,25).assumedTransferMs,4.8));
 let rejected=false;try{wirelessBound(5.8,1.1,2.5)}catch(e){rejected=e instanceof RangeError}check("reject invalid efficiency",rejected);
 return {classification:"EDUCATIONAL_MODEL_NOT_INTEL_HARDWARE_MEASUREMENT",selfTest:{status:"PASS",checks:count,execution:"JavaScript isolate; Node.js execution not separately performed"},assumptions:{rayleigh:{lambdaNm:13.5,k1:.4,k2:.5},offload:{cpuGBps:20,accGBps:40,overheadUs:2},wireless:{phyGbps:5.8,efficiency:.6,backhaulGbps:2.5},vector:{elements:1e7,bytesPerElement:4,deviceGBps:400,linkGBps:25}},lithography:{nxe,exe,cdRatio:exe.cdNm/nxe.cdNm,dofRatio:exe.dofNm/nxe.dofNm,yields:[.1,.2].map(density=>({density,yield:poissonYield(density,2)}))},fpga:{pipelineGBps:[1,2].map(ii=>({ii,gbps:pipelineGBps(256,200,ii)})),retiming:[1,2,4].map(stages=>({stages,...stageModel(8,1,stages)})),nrz:nrzPayload(28.1)},accelerators:{breakEvenBytes:offloadBreakEvenBytes(20,40,2),sizes:[4096,65536,1048576].map(bytes=>({bytes,...copyTiming(bytes,20,40,2)})),queue:[80000,95000,99000,100000].map(lambda=>({lambda,meanUs:queueUs(lambda,100000)})),availability:availability(1000,2)},connectivity:{display4K60Gbps:displayGbps(3840,2160,60,24),display4K144Gbps:displayGbps(3840,2160,144,30),dual8K60Gbps:2*displayGbps(7680,4320,60,30),qamRatio:qamBits(4096)/qamBits(1024),wifiBackhaulBoundGbps:wirelessBound(5.8,.6,2.5)},compiler:offloadVector(1e7,4,400,25)}
}

console.log(JSON.stringify(run(),null,2));
