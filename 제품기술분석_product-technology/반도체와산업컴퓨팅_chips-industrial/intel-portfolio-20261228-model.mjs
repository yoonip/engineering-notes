// Educational numerical examples for Intel portfolio review III. No hardware operations.
// Run with Node.js: node intel-portfolio-20261228-model.mjs
function pos(...xs){if(xs.some(x=>!Number.isFinite(x)||x<=0))throw Error("positive finite values required")}

function memoryGBps(channels,bits,mtps){pos(channels,bits,mtps);return channels*bits/8*mtps/1000}

function pcie5GBps(lanes){pos(lanes);return lanes*32*128/130/8}

function ethernetMpps(gbps,frameBytes){pos(gbps,frameBytes);if(frameBytes<64)throw Error("frame below Ethernet minimum");return gbps*1000/((frameBytes+20)*8)}

function optical(lanes,laneGbps,pjPerBit,meters){pos(lanes,laneGbps,pjPerBit,meters);const oneWayTbps=lanes*laneGbps/1000;return {oneWayTbps,bidirectionalTbps:2*oneWayTbps,oneWayGBps:oneWayTbps*125,bidirectionalModelW:2*oneWayTbps*pjPerBit,oneWayPropagationNs:meters/2e8*1e9}}

function linkMargin(txDbm,lossDb,sensitivityDbm){if([txDbm,lossDb,sensitivityDbm].some(v=>!Number.isFinite(v))||lossDb<0)throw Error("invalid optical inputs");const rxDbm=txDbm-lossDb;return {rxDbm,marginDb:rxDbm-sensitivityDbm}}

function batteryHours(wh,w){pos(wh,w);return wh/w}

function frameModel(realFPS,generated){pos(realFPS);if(!Number.isInteger(generated)||generated<0)throw Error("invalid generated frames");return {realFPS,idealPresentedFPS:realFPS*(1+generated),renderIntervalMs:1000/realFPS,presentationSpacingMs:1000/(realFPS*(1+generated))}}

function ringAllReduceGB(ranks,sizeGB){pos(ranks,sizeGB);if(!Number.isInteger(ranks))throw Error("invalid ranks");return 2*(ranks-1)/ranks*sizeGB}

function trainingStateGB(paramsB,bytesPerParam){pos(paramsB,bytesPerParam);return paramsB*bytesPerParam}

function eventRate(neurons,spikesPerSecond,fanout){pos(neurons,fanout);if(!Number.isFinite(spikesPerSecond)||spikesPerSecond<0)throw Error("invalid spike rate");return neurons*spikesPerSecond*fanout}

function independentSuccess(p,n){if(!Number.isFinite(p)||p<0||p>1||!Number.isInteger(n)||n<0)throw Error("invalid probability or count");return (1-p)**n}

function rooflineFP32(peakTF,bwGBps,intensity){pos(peakTF,bwGBps,intensity);return Math.min(peakTF,bwGBps/1000*intensity)}

function main(){const close=(a,b)=>Math.abs(a-b)<1e-8*Math.max(1,Math.abs(b));let tests=0;function check(name,v){if(!v)throw Error("FAIL "+name);tests++}
check("workstation memory 6400",close(memoryGBps(8,64,6400),409.6));
check("MRDIMM 8000",close(memoryGBps(8,64,8000),512));
check("client memory",close(memoryGBps(1,128,8000),128));
check("Gen5 x8",close(pcie5GBps(8),31.5076923077));
check("Gen5 x16",close(pcie5GBps(16),63.0153846154));
check("minimum frames",close(ethernetMpps(200,64),297.619047619));
check("1518B frames",close(ethernetMpps(200,1518),16.2548764629));
const o=optical(64,32,5,100);
check("optical one way",close(o.oneWayTbps,2.048));
check("optical duplex",close(o.bidirectionalTbps,4.096));
check("optical power",close(o.bidirectionalModelW,20.48));
check("optical delay",close(o.oneWayPropagationNs,500));
check("optical margin",close(linkMargin(-1,4,-9).marginDb,4));
check("battery",close(batteryHours(60,6),10));
check("display FPS",frameModel(30,3).idealPresentedFPS===120);
check("real frame period",close(frameModel(30,3).renderIntervalMs,33.3333333333));
check("ring",close(ringAllReduceGB(8,2),3.5));
check("training state",trainingStateGB(7,16)===112);
check("events",eventRate(1e6,2,100)===2e8);
check("zero events",eventRate(1e6,0,100)===0);
check("quantum toy",close(independentSuccess(.001,1000),.36769542477));
check("memory limited",close(rooflineFP32(12.28,608,10),6.08));
check("compute limited",rooflineFP32(22.94,608,50)===22.94);
let err=false;try{ethernetMpps(200,32)}catch(e){err=true}check("invalid Ethernet frame",err);
err=false;try{batteryHours(60,0)}catch(e){err=true}check("invalid power",err);
return {classification:"EDUCATIONAL_MODEL_NOT_HARDWARE_MEASUREMENT",selfTest:{status:"PASS",checks:tests},units:"GB and TB decimal unless noted; link rates directional unless labeled bidirectional",client:{memoryGBps:memoryGBps(1,128,8000),batteryHours:[6,12].map(w=>({watts:w,hours:batteryHours(60,w)})),frameGeneration:frameModel(30,3)},workstation:{rdimmGBps:memoryGBps(8,64,6400),mrdimmGBps:memoryGBps(8,64,8000)},clearwaterRack:{nominalSockets:36864/288,exampleTdpSumKW:128*450/1000,nominalMemoryGBpsPerCore:768/288},network:{pcie5x8GBps:pcie5GBps(8),ethernet200Gbps:[64,1518].map(frameBytes=>({frameBytes,millionFramesPerSec:ethernetMpps(200,frameBytes)}))},optical:{publicDemoRateModel:o,assumedLinkBudget:linkMargin(-1,4,-9)},ai:{trainingStateGB:trainingStateGB(7,16),ringPerRankGB:ringAllReduceGB(8,2),arcRoofline:[10,20,50].map(i=>({intensity:i,B65TF:rooflineFP32(12.28,608,i),B70TF:rooflineFP32(22.94,608,i)}))},research:{syntheticSynapticEventsPerSec:eventRate(1e6,2,100),toyIndependentNoErrorProbability:independentSuccess(.001,1000)}}}

console.log(JSON.stringify(main(),null,2));
