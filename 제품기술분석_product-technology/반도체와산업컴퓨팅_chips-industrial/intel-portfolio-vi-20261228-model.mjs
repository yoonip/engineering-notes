// Intel portfolio VI: deterministic educational calculations, no hardware access.
// Run: node intel-portfolio-vi-20261228-model.mjs
// Independent-failure assumptions are not product measurements.
function positive(...xs){if(xs.some(x=>!Number.isFinite(x)||x<=0))throw new RangeError("positive finite inputs required")}

function nonnegative(...xs){if(xs.some(x=>!Number.isFinite(x)||x<0))throw new RangeError("nonnegative finite inputs required")}

function probability(p){if(!Number.isFinite(p)||p<0||p>1)throw new RangeError("probability must be in [0,1]")}

function integer(n){if(!Number.isSafeInteger(n)||n<0)throw new RangeError("nonnegative safe integer required")}

function rcRatio(r,c){positive(r,c);return r*c}

function noFailure(p,n){probability(p);integer(n);return n===0?1:Math.exp(n*Math.log1p(-p))}

function conversion(outputW,eff){positive(outputW,eff);probability(eff);const inputW=outputW/eff;return {inputW,lossW:inputW-outputW}}

function dvfs(vRatio,fRatio){positive(vRatio,fRatio);return {dynamicPowerRatio:vRatio**2*fRatio,timeRatio:1/fRatio,dynamicEnergyRatio:vRatio**2}}

function taskEnergy(activeW,activeS,idleW,windowS){nonnegative(activeW,activeS,idleW);positive(windowS);if(activeS>windowS)throw new RangeError("task exceeds observation window");return {taskJ:activeW*activeS,windowJ:activeW*activeS+idleW*(windowS-activeS)}}

function idleBreakEven(shallowW,deepW,extraJ){nonnegative(shallowW,deepW,extraJ);return shallowW>deepW?extraJ/(shallowW-deepW):null}

function wrapPower(before,after,range,seconds){nonnegative(before,after);positive(range,seconds);if(before>=range||after>=range)throw new RangeError("counter outside range");return ((after-before+range)%range)/1e6/seconds}

function transferMs(gib,gbps){positive(gib,gbps);return gib*2**30/gbps/1e6}

function residency(gib,gbps,kernelMs,iterations){positive(kernelMs);integer(iterations);if(!iterations)throw new RangeError("positive iteration count required");const copyMs=transferMs(gib,gbps);return {copyMs,residentMs:copyMs+iterations*kernelMs,repeatedCopyMs:iterations*(copyMs+kernelMs)}}

function iopsGBps(iops,bytes){nonnegative(iops);positive(bytes);return iops*bytes/1e9}

function pcie5GBps(lanes){positive(lanes);return lanes*32*128/130/8}

function raidCapacity(level,drives,TB){integer(drives);positive(TB);switch(level){case 0:if(drives>=1)return drives*TB;break;case 1:if(drives===2)return TB;break;case 5:if(drives>=3)return (drives-1)*TB;break;case 10:if(drives>=4&&drives%2===0)return drives/2*TB;break}throw new RangeError("unsupported illustrative RAID configuration")}

function rebuildHours(TB,MBps){positive(TB,MBps);return TB*1e6/MBps/3600}

function relativeTime(aMs,bMs,aUncertainty,bUncertainty){nonnegative(aUncertainty,bUncertainty);if(!Number.isFinite(aMs)||!Number.isFinite(bMs))throw new RangeError("invalid timestamp");const d=bMs-aMs,u=aUncertainty+bUncertainty;return {differenceMs:d,uncertaintyMs:u,order:d>u?"A_BEFORE_B":d< -u?"B_BEFORE_A":"INDETERMINATE"}}

function shotSE(p,n){probability(p);integer(n);positive(n);return Math.sqrt(p*(1-p)/n)}

function run(){
 let tests=0;const close=(a,b)=>Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(b));function check(n,v){if(!v)throw Error("FAIL "+n);tests++}
 check("RC 0.8 x 0.65",close(rcRatio(.8,.65),.52));
 check("RC 1.6 x 0.65",close(rcRatio(1.6,.65),1.04));
 check("RC crossover",close(rcRatio(1/.65,.65),1));
 check("zero trials",noFailure(1,0)===1);
 check("zero error rate",noFailure(0,100)===1);
 check("SRAM 1M bit model",close(noFailure(1e-8,1e6),.9900498336996656));
 check("SRAM 100M bit model",close(noFailure(1e-8,1e8),.36787943933204503));
 check("converter loss 90%",close(conversion(100,.9).lossW,100/.9-100));
 check("converter loss 95%",close(conversion(100,.95).lossW,100/.95-100));
 check("DVFS dynamic power",close(dvfs(.8,.8).dynamicPowerRatio,.512));
 check("DVFS time",close(dvfs(.8,.8).timeRatio,1.25));
 check("DVFS energy",close(dvfs(.8,.8).dynamicEnergyRatio,.64));
 check("task high mode",taskEnergy(50,1,5,2).taskJ===50);
 check("task low mode",taskEnergy(35,1.5,5,2).taskJ===52.5);
 check("common window high",taskEnergy(50,1,5,2).windowJ===55);
 check("common window low",taskEnergy(35,1.5,5,2).windowJ===55);
 check("idle breakeven",close(idleBreakEven(8,2,.012),.002));
 check("idle no benefit",idleBreakEven(2,8,.012)===null);
 check("wrap power",wrapPower(990000000,10000000,1000000000,.5)===40);
 check("no wrap power",wrapPower(100,1000100,1000000000,.5)===2);
 check("transfer time",close(transferMs(16,50),343.59738368));
 check("resident iterations",close(residency(16,50,20,10).residentMs,543.59738368));
 check("repeated transfers",close(residency(16,50,20,10).repeatedCopyMs,3635.9738368));
 check("IOPS 1M",close(iopsGBps(1e6,4096),4.096));
 check("IOPS 6M",close(iopsGBps(6e6,4096),24.576));
 check("PCIe5 x4",close(pcie5GBps(4),15.753846153846154));
 check("RAID0",raidCapacity(0,8,4)===32);
 check("RAID1",raidCapacity(1,2,4)===4);
 check("RAID5",raidCapacity(5,8,4)===28);
 check("RAID10",raidCapacity(10,8,4)===16);
 check("rebuild hours",close(rebuildHours(4,100),100/9));
 check("timestamp ambiguous",relativeTime(10000,10008,5,10).order==="INDETERMINATE");
 check("timestamp determined",relativeTime(10000,10020,5,10).order==="A_BEFORE_B");
 check("reverse timestamp",relativeTime(10020,10000,5,10).order==="B_BEFORE_A");
 check("quantum toy p=.001",close(noFailure(.001,1000),.367695424770964));
 check("quantum toy p=.0001",close(noFailure(.0001,1000),.904832893558546));
 check("shot SE",close(shotSE(.5,1000),.015811388300841896));
 let err=false;try{raidCapacity(10,7,4)}catch(e){err=e instanceof RangeError}check("invalid raid",err);
 err=false;try{wrapPower(1000,0,1000,.5)}catch(e){err=e instanceof RangeError}check("invalid counter",err);
 err=false;try{shotSE(.5,0)}catch(e){err=e instanceof RangeError}check("invalid shot count",err);
 return {classification:"EDUCATIONAL_MODELS_NOT_HARDWARE_MEASUREMENTS",selfTest:{status:"PASS",checks:tests,execution:"JavaScript execution environment; standalone Node.js not separately run"},device:{rcCratioAssumption:.65,rc:[.8,1,1.3,1.6].map(r=>({r,rc:rcRatio(r,.65)})),sramIndependentBitFailAssumption:1e-8,sramNoFailure:[1e6,1e8].map(bits=>({bits,probability:noFailure(1e-8,bits)})),converter:[.9,.95].map(eff=>({eff,...conversion(100,eff)}))},power:{dvfs:dvfs(.8,.8),highTask:taskEnergy(50,1,5,2),lowTask:taskEnergy(35,1.5,5,2),idleBreakEvenSeconds:idleBreakEven(8,2,.012),singleWrapExampleWatts:wrapPower(990000000,10000000,1000000000,.5)},gpu:{assumptions:{gib:16,effectiveGBps:50,kernelMs:20,iterations:10},...residency(16,50,20,10)},storage:{iopsExamples:[1e6,6e6].map(iops=>({iops,gbps:iopsGBps(iops,4096)})),pcie5x4GBps:pcie5GBps(4),raid8x4TB:[0,5,10].map(level=>({level,TB:raidCapacity(level,8,4)})),rebuild4TB:[100,200].map(MBps=>({MBps,hours:rebuildHours(4,MBps)}))},telemetry:{example:relativeTime(10000,10008,5,10)},quantum:{independentOperationModel:[.001,.0001].map(p=>({p,n:1000,noError:noFailure(p,1000)})),shotSE:shotSE(.5,1000),normal95HalfWidth:1.96*shotSE(.5,1000)}}
}

console.log(JSON.stringify(run(),null,2));
