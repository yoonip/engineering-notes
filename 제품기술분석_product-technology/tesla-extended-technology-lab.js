// Offline educational engineering model. No actual Tesla device access.
// Run: node tesla-extended-technology-lab.js
function runTeslaExtendedLab(){
"use strict";
const checks=[],assert=(ok,label)=>{if(!ok)throw Error(label);checks.push(label);},r=x=>Math.round(x*1e6)/1e6,approx=(a,b,e=1e-8)=>Math.abs(a-b)<e;
const q=(a,p)=>a.length?r([...a].sort((x,y)=>x-y)[Math.ceil(a.length*p)-1]):null;
// All workload inputs are synthetic unless the result explicitly identifies a published rating.
// No sockets, device access, external communication or real vehicle commands.
const link=[];
for(const rate of [100,1000,100000])for(const bytes of [64,256,1500,9000]){
  const overhead=38; // illustrative MAC header/FCS/preamble/IFG, no VLAN or PHY encoding overhead.
  const wireBytes=bytes+overhead;
  link.push({rate_Mbps:rate,payload_bytes:bytes,assumed_overhead_bytes:overhead,serialization_us:r(8*wireBytes/rate),payload_efficiency_pct:r(100*bytes/wireBytes),payload_rate_Mbps:r(rate*bytes/wireBytes)});
  assert(rate*bytes/wireBytes<rate,"wire payload less than line rate "+rate+"/"+bytes);
}
const bdp=[{rate_Gbps:1,rtt_us:100},{rate_Gbps:100,rtt_us:100},{rate_Gbps:400,rtt_us:20}].map(x=>({...x,bandwidth_delay_product_bytes:r(x.rate_Gbps*1e9*x.rtt_us*1e-6/8)}));
assert(bdp[1].bandwidth_delay_product_bytes===1250000,"100Gbps 100us BDP");
// Offline sensor photon model. Shot noise + independent read noise. Idealized digitizer.
const sensor=[];
for(const photons of [10,100,1000,10000,40000]){
  const read=3,fullWell=12000,signal=Math.min(photons,fullWell);
  const shotNoise=Math.sqrt(signal),noise=Math.sqrt(signal+read*read);
  sensor.push({expected_electrons:photons,clipped_signal_electrons:signal,assumed_full_well_electrons:fullWell,shot_noise_electrons:r(shotNoise),combined_noise_electrons:r(noise),approx_snr_db:r(20*Math.log10(signal/noise)),saturated:photons>fullWell});
}
assert(sensor[3].approx_snr_db>sensor[1].approx_snr_db,"ideal photon SNR rises with signal");
assert(sensor[4].saturated,"full well saturation represented");
const blur=[];
for(const speed of [5,15,30])for(const exposureMs of [1,5,15]){
 const f=900,Z=20;
 blur.push({lateral_speed_mps:speed,exposure_ms:exposureMs,assumed_focal_px:f,assumed_depth_m:Z,image_motion_px:r(f*speed/Z*exposureMs/1000)});
}
assert(blur[8].image_motion_px===20.25,"motion blur calculation");
// Telemetry records are generated entirely locally. Test a synthetic zero-order hold
// against independent sampled ground truth; explicitly track invalid/unknown.
const telemetry=[];
const truth=t=>100+20*Math.sin(2*Math.PI*t/8)+((t%20)>=5&&(t%20)<6?30:0);
for(const interval of [.5,1,2,5]){
 let last=null,stamp=null,valid=0,unknown=0;const errors=[],ages=[];
 for(let i=0;i<1200;i++){
   const t=i/10;
   const ix=Math.round(interval*10);
   if(i%ix===0){if(t>=40&&t<45){last=null;stamp=null;}else{last=truth(t);stamp=t;}}
   if(last===null||t-stamp>3+1e-8){unknown++;continue;}
   valid++;errors.push(Math.abs(last-truth(t)));ages.push(t-stamp);
 }
 assert(valid+unknown===1200,"telemetry coverage accounting "+interval);
 telemetry.push({nominal_interval_s:interval,slots:1200,valid,unknown,coverage_pct:r(100*valid/1200),mae_on_valid:r(errors.reduce((a,b)=>a+b,0)/errors.length),p99_abs_error:q(errors,.99),p99_age_s:q(ages,.99)});
}
assert(telemetry[3].coverage_pct<telemetry[0].coverage_pct,"slow sampling plus validity horizon reduces coverage");
// Idealized vehicle cabin thermal demand. COP assumed, not Tesla heat-pump map.
const heat=[];
for(const ambient of [-20,-10,0,10])for(const cop of [1,2,3]){
 const cabin=20,UA=.15,aux=.2,thermal=UA*(cabin-ambient),electric=thermal/cop+aux;
 heat.push({ambient_C:ambient,cabin_C:cabin,assumed_UA_kW_per_K:UA,assumed_COP:cop,thermal_demand_kW:r(thermal),electrical_demand_kW:r(electric),energy_for_2h_kWh:r(2*electric)});
 assert(electric>=aux,"heating energy nonnegative "+ambient+"/"+cop);
}
assert(heat[0].electrical_demand_kW>heat[2].electrical_demand_kW,"higher COP lowers modeled draw");
// V4 published cabinet 1.2 MW shared by 8 posts, passenger rating 500 kW,
// continuous-current rating 615A. Offline ideal steady allocation only.
const charge=[];
for(const v of [400,600,800,1000])for(const active of [1,2,4,8]){
 const post=Math.min(500,v*615/1000),per=Math.min(post,1200/active);
 charge.push({voltage_V:v,active_equal_demand_posts:active,post_rating_bound_kW:r(post),equal_share_kW:r(per),total_kW:r(per*active),ideal_minutes_for_60kWh:r(60/per*60)});
 assert(per*active<=1200+1e-8&&per<=500&&per<=v*615/1000,"cabinet/post/current constraints "+v+"/"+active);
}
assert(charge.find(x=>x.voltage_V===800&&x.active_equal_demand_posts===8).equal_share_kW===150,"eight equal-demand posts share cabinet");
// Solar clipping example: independent daily profiles and illustrative constant inverter efficiency.
// Not a solar yield forecast; no wiring, installation or grid interaction.
const solar=[];
for(const dcSize of [6,9,12])for(const acLimit of [5,7.6]){
 let dc=0,potential=0,ac=0,clip=0;const dt=.25;
 for(let k=0;k<96;k++){
 const h=k*dt,p=dcSize*Math.max(0,Math.sin(Math.PI*(h-6)/12))*(h>=6&&h<=18?1:0);
 const possible=p*.98,output=Math.min(possible,acLimit);
 dc+=p*dt;potential+=possible*dt;ac+=output*dt;clip+=(possible-output)*dt;
 }
 assert(approx(ac+clip,potential),"solar energy balance "+dcSize+"/"+acLimit);
 solar.push({dc_nameplate_kW:dcSize,ac_limit_kW:acLimit,assumed_efficiency:.98,dc_energy_kWh:r(dc),ac_unclipped_kWh:r(potential),ac_delivered_kWh:r(ac),clipped_kWh:r(clip)});
}
assert(solar[4].clipped_kWh>solar[0].clipped_kWh,"larger DC system causes more clipping in fixture");
// Bidirectional home backup illustrative load/energy boundary; no hardware interaction.
const backup=[];
for(const energy of [40,70,100])for(const daily of [10,20,30]){
 const eta=.9,delivered=energy*eta;
 backup.push({available_dc_energy_kWh:energy,assumed_conversion_efficiency:eta,daily_load_kWh:daily,ideal_days:r(delivered/daily)});
 assert(approx(delivered/daily*daily,delivered),"backup energy accounting "+energy+"/"+daily);
}
// Modular assembly deterministic discrete job model: serial stations vs parallel branches + join.
// Unlimited buffers, no failures, no rework, no personnel constraints; two distinct design fixtures.
function factory(n,mode){
 const work=[60,45,50,40],finish=[];
 if(mode==="serial"){
   const free=Array(work.length).fill(0);
   for(let i=0;i<n;i++){
     let t=i*50;
     for(let k=0;k<work.length;k++){t=Math.max(t,free[k])+work[k];free[k]=t;}
     finish.push(t);
   }
 }else{
   const free=[0,0,0],join=mode==="parallel_slow_join"?75:40;
   let joinFree=0;
   for(let i=0;i<n;i++){
     const a=i*50;
     for(let k=0;k<3;k++)free[k]=Math.max(a,free[k])+work[k];
     joinFree=Math.max(joinFree,...free)+join;finish.push(joinFree);
   }
 }
 const leads=finish.map((t,i)=>t-i*50);
 assert(finish.every((t,i)=>i===0||t>=finish[i-1]),"factory completion monotonic "+mode);
 return {mode,units:n,makespan_s:finish[n-1],first_unit_s:finish[0],p95_lead_s:q(leads,.95),steady_interval_last_20_s:r((finish[n-1]-finish[n-21])/20)};
}
const factoryCases=["serial","parallel","parallel_slow_join"].map(mode=>factory(100,mode));
assert(factoryCases[0].steady_interval_last_20_s===60&&factoryCases[1].steady_interval_last_20_s===60,"parallel lead reduction does not necessarily improve steady throughput");
assert(factoryCases[2].steady_interval_last_20_s===75,"join bottleneck dominates fixture");
return {schema:"tesla-extended-technology-lab-v1",date:"2026-12-28",status:"educational model only; no Tesla product qualification",limitations:["All tests are deterministic local calculations, not physical measurements, proprietary implementations or actual vehicle/device/network interaction.","The link model is generic serialization/BDP only, not Etherloop or TTPoE benchmarking.","Sensor model omits optics, ISP, quantization, motion estimation and real calibration.","Telemetry signals are fictional and no API is called.","COP and load/energy profiles are hypothetical.","V4 limits 1200kW cabinet, 8 posts, 500kW passenger post and 615A continuous current are public ratings; the equal-allocation policy is not Tesla's scheduler.","Solar uses an illustrative profile and fixed 98% efficiency, not a forecast or installation design.","Factory is a simplified deterministic queue with unlimited buffers and equal release times."],link:{serialization:link,bdp},camera:{sensor,blur},telemetry,thermal:heat,v4:charge,solar,powershare:backup,manufacturing:factoryCases,tests:{count:checks.length,passed:checks.length,labels:checks}};
}
if(typeof module!=='undefined'){module.exports={runTeslaExtendedLab};if(require.main===module)console.log(JSON.stringify(runTeslaExtendedLab(),null,2));}
