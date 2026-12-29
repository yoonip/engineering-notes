// Offline, independent education only. No device, network or live control.
function runTeslaReliabilityLab(){
"use strict";
const tests=[],check=(v,s)=>{if(!v)throw Error(s);tests.push(s)},rnd=x=>Math.round(x*1e6)/1e6,near=(a,b,e=1e-8)=>Math.abs(a-b)<e;
const stats=a=>{const s=[...a].sort((x,y)=>x-y);return{n:a.length,mean:rnd(a.reduce((s,x)=>s+x,0)/a.length),p50:rnd(s[Math.ceil(.5*s.length)-1]),p99:rnd(s[Math.ceil(.99*s.length)-1]),max:rnd(s[s.length-1])}};
const hw3={arrayRows:96,arrayCols:96,clock_GHz:2,arraysPerDie:2,localSRAM_MB_per_array:32,reportedLPDDR4_peak_GBps:68};
hw3.macs_per_array=96*96;hw3.arithmetic_peak_TOPS_per_array=rnd(2*hw3.macs_per_array*2/1000);hw3.arithmetic_peak_TOPS_per_die=rnd(hw3.arithmetic_peak_TOPS_per_array*2);
check(hw3.macs_per_array===9216,"historical HW3 array count");
check(hw3.arithmetic_peak_TOPS_per_die===73.728,"2 ops/MAC peak arithmetic, differs from rounded reported 72");
const tiles=[];
for(const [m,n,k] of [[48,48,64],[96,96,64],[97,97,64],[192,96,256],[192,193,256],[256,256,512]]){
const pm=Math.ceil(m/96)*96,pn=Math.ceil(n/96)*96,actual=m*n*k,slots=pm*pn*k;
tiles.push({M:m,N:n,K:k,padded_M:pm,padded_N:pn,useful_MACs:actual,ideal_array_slots:slots,shape_utilization_pct:rnd(100*actual/slots)});
check(actual<=slots,"tile occupancy bound "+m+"/"+n+"/"+k);
}
check(tiles[1].shape_utilization_pct===100&&tiles[2].shape_utilization_pct<26,"alignment and tail tile example");
const M=23,N=29,K=17;
const a=Array.from({length:M*K},(_,i)=>(i*13%127)-63),b=Array.from({length:K*N},(_,i)=>(i*7%127)-63);
const ref=new Array(M*N).fill(0);for(let i=0;i<M;i++)for(let j=0;j<N;j++)for(let k=0;k<K;k++)ref[i*N+j]+=a[i*K+k]*b[k*N+j];
const tileGolden=[];
for(const t of [4,8,16]){
const out=new Array(M*N).fill(0);
for(let ii=0;ii<M;ii+=t)for(let jj=0;jj<N;jj+=t)for(let k=0;k<K;k++)for(let i=ii;i<Math.min(ii+t,M);i++)for(let j=jj;j<Math.min(jj+t,N);j++)out[i*N+j]+=a[i*K+k]*b[k*N+j];
check(ref.every((v,i)=>v===out[i]),"local integer GEMM golden tile "+t);
tileGolden.push({tile:t,outputs:M*N,mismatches:out.filter((v,i)=>v!==ref[i]).length});
}
const overflow=[];
for(const [label,maxProduct] of [["signed_int8_absolute_product",128*128],["unsigned_int8_max_product",255*255]]){
const max=(2**29)-1,limit=Math.floor(max/maxProduct);
overflow.push({label,assumed_signed_accumulator_bits:30,max_positive_product:maxProduct,conservative_positive_terms_before_overflow:limit});
check(limit*maxProduct<=max&&(limit+1)*maxProduct>max,"hypothetical accumulator bound "+label);
}
// Generic grid occupancy on synthetic scene labels; unknown stays distinct from empty.
const occupancy=[];
const width=20,height=20,total=width*height;
const truth=Array.from({length:total},(_,i)=>{const x=i%width,y=Math.floor(i/width);return ((x>=4&&x<=7&&y>=5&&y<=11)||(x>=13&&x<=15&&y>=2&&y<=6)||(x===10&&y>=12&&y<=17))?1:0;});
function evalOcc(name,pred){
let tp=0,tn=0,fp=0,fn=0,up=0,un=0;
for(let i=0;i<total;i++){const t=truth[i],p=pred[i];if(p===null){if(t)up++;else un++;}else if(t&&p)tp++;else if(t&&!p)fn++;else if(!t&&p)fp++;else tn++;}
check(tp+tn+fp+fn+up+un===total,"occupancy accounting "+name);
return {name,total,tp,tn,fp,fn,unknown_positive:up,unknown_negative:un,coverage_pct:rnd(100*(total-up-un)/total),conditional_iou_pct:rnd(100*tp/(tp+fp+fn)),all_positive_recall_pct:rnd(100*tp/(tp+fn+up)),conditional_recall_pct:rnd(100*tp/(tp+fn))};
}
const exact=truth.slice(),shift=truth.map((_,i)=>i%width===0?0:truth[i-1]),missing=truth.map((v,i)=>i%width>=4&&i%width<=7?null:v),wrong=missing.map(v=>v===null?0:v);
occupancy.push(evalOcc("perfect_reference",exact),evalOcc("one_cell_shift",shift),evalOcc("declared_unknown_region",missing),evalOcc("unknown_incorrectly_counted_empty",wrong));
check(occupancy[2].conditional_recall_pct===100&&occupancy[2].all_positive_recall_pct<100,"unknown can inflate conditional recall");
check(occupancy[2].all_positive_recall_pct===occupancy[3].all_positive_recall_pct,"unknown handling does not create true positives");
const voxels=[];
for(const resolution of [1,.5,.25,.2]){
const nx=Math.ceil(80/resolution),ny=Math.ceil(80/resolution),nz=Math.ceil(6/resolution),n=nx*ny*nz;
voxels.push({cube_edge_m:resolution,nx,ny,nz,cells:n,one_scalar_fp16_MB:rnd(2*n/1e6),sixteen_channels_fp16_MB:rnd(32*n/1e6)});
check(n>0,"voxel accounting "+resolution);
}
// eMMC endurance sensitivity: no physical device access, no write commands.
const endurance=[];
for(const capacity of [8,64])for(const daily of [2,8,20])for(const waf of [1.5,3]){
const pe=3000,usableFraction=.8,writeBudget=capacity*pe*usableFraction/waf;
endurance.push({nominal_GB:capacity,assumed_PE_cycles:pe,assumed_effective_fraction:usableFraction,assumed_host_GB_per_day:daily,assumed_write_amplification:waf,ideal_host_write_budget_GB:rnd(writeBudget),ideal_years:rnd(writeBudget/daily/365.25)});
check(writeBudget*waf<=capacity*pe+1e-8,"NAND modeled physical write budget "+capacity+"/"+daily+"/"+waf);
}
check(near(endurance[6].ideal_host_write_budget_GB/endurance[0].ideal_host_write_budget_GB,8),"same hypothetical NAND parameters capacity scaling");
// Statistical human-factors monitoring accounting: invented aggregate counts, not DMS logic.
const monitoring=[];
for(const [name,tp,fn,fp,tn,unknownPos,unknownNeg] of [["fixture_A",180,20,40,760,0,0],["fixture_B",140,10,25,675,50,100],["fixture_C",180,20,120,680,0,0]]){
const positive=tp+fn+unknownPos,negative=tn+fp+unknownNeg,total=positive+negative;
monitoring.push({name,total,tp,fn,fp,tn,unknown_positive:unknownPos,unknown_negative:unknownNeg,coverage_pct:rnd(100*(tp+fn+fp+tn)/total),conditional_recall_pct:rnd(100*tp/(tp+fn)),overall_positive_recall_pct:rnd(100*tp/positive),false_positive_pct_on_valid_negative:rnd(100*fp/(fp+tn)),precision_pct:rnd(100*tp/(tp+fp))});
check(total===1000&&positive===200,"monitoring fixture denominator "+name);
}
check(monitoring[1].conditional_recall_pct>monitoring[0].conditional_recall_pct&&monitoring[1].overall_positive_recall_pct<monitoring[0].overall_positive_recall_pct,"availability reverses conditional ranking");
const safetyRates=[];
for(const name of ["A","B"]){
const strata=name==="A"?[{label:"stratum1",exposure:900000,events:9},{label:"stratum2",exposure:100000,events:10}]:[{label:"stratum1",exposure:100000,events:1},{label:"stratum2",exposure:900000,events:90}];
const events=strata.reduce((s,x)=>s+x.events,0),exp=strata.reduce((s,x)=>s+x.exposure,0);
const standardized=.5*strata[0].events/strata[0].exposure+.5*strata[1].events/strata[1].exposure;
safetyRates.push({name,strata,crude_events_per_million:rnd(events/exp*1e6),standardized_events_per_million:rnd(standardized*1e6)});
}
check(safetyRates[0].standardized_events_per_million===safetyRates[1].standardized_events_per_million&&safetyRates[0].crude_events_per_million!==safetyRates[1].crude_events_per_million,"exposure mix counterexample");
// BMS offline synthetic observations only. No charging, balancing or hardware control.
const battery=[];
for(const bias of [0,.1,.5]){
const Q=60,dt=1,steps=3600;let truthSOC=.8,est=.8;
for(let i=0;i<steps;i++){const I=i<1800?12:6;truthSOC-=I*dt/(3600*Q);est-=(I+bias)*dt/(3600*Q);}
battery.push({assumed_capacity_Ah:Q,current_sensor_bias_A:bias,duration_s:steps,reference_soc_pct:rnd(truthSOC*100),estimated_soc_pct:rnd(est*100),error_percentage_points:rnd((est-truthSOC)*100)});
check(near(est-truthSOC,-bias/Q,1e-10),"coulomb bias integral "+bias);
}
const slopes=[];
for(const slope of [.05,.2,1.0])for(const mv of [2,5,10]){
slopes.push({assumed_OCV_slope_V_per_SOC_fraction:slope,assumed_voltage_error_mV:mv,linearized_soc_uncertainty_percentage_points:rnd(100*mv/1000/slope)});
check(mv/1000/slope>0,"OCV sensitivity "+slope+"/"+mv);
}
const capacity=[];
for(const deltaSOC of [.2,.5,.8]){
const q=60*deltaSOC,deltaError=.02;
capacity.push({true_capacity_Ah:60,true_soc_span:deltaSOC,observed_charge_Ah:q,assumed_span_error_abs:deltaError,estimated_min_Ah:rnd(q/(deltaSOC+deltaError)),estimated_max_Ah:rnd(q/(deltaSOC-deltaError))});
check(q/(deltaSOC+deltaError)<60&&q/(deltaSOC-deltaError)>60,"capacity estimate interval "+deltaSOC);
}
// Aerodynamic road-load and acoustics, assumed no wind, level road, fixed efficiency.
const aero=[];
for(const v of [40,60,80,100,120])for(const cda of [.5,.475]){
const rho=1.225,ms=1800,g=9.80665,crr=.010,vel=v/3.6;
const fdrag=.5*rho*cda*vel**2,froll=ms*g*crr,mech=(fdrag+froll)*vel/1000,elec=mech/.9+.7;
aero.push({speed_kmh:v,CdA_m2:cda,aero_force_N:rnd(fdrag),rolling_force_N:rnd(froll),mechanical_kW:rnd(mech),battery_kW_assumption:rnd(elec),Wh_per_km:rnd(1000*elec/v)});
check(elec>mech,"aero energy accounting "+v+"/"+cda);
}
check(aero[8].aero_force_N>aero[0].aero_force_N,"drag increases with speed");
const noise=[];
for(const [a,b] of [[60,60],[65,65],[65,60],[70,60],[70,55]]){
const sum=10*Math.log10(10**(a/10)+10**(b/10));
noise.push({independent_source1_dB:a,independent_source2_dB:b,combined_dB:rnd(sum)});
check(sum>Math.max(a,b),"incoherent noise sum "+a+"/"+b);
}
check(near(noise[0].combined_dB,63.0103,1e-6),"equal independent source sum");
return {schema:"tesla-reliability-perception-lab-v1",date:"2026-12-29",status:"synthetic local models only; no Tesla product validation",limitations:["Historical HW3 ratings are rounded public disclosures; GEMM is local JS and tile utilization assumes padding, not actual NNA cycles.","Occupancy uses a small invented grid, not vehicle imagery, neural inference or planning.","NAND endurance assumes uniform wear and illustrative workload; no actual eMMC life prediction.","Driver monitoring and crash-rate strata are fictional aggregate counts; no detector or vehicle control is implemented.","Battery calculations use invented read-only current and OCV sensitivities; not actual BMS algorithms.","Aerodynamics and noise use hypothetical constant road-load parameters and independent sources; not Tesla measurements."],hw3:{public_historical:hw3,tiles,tileGolden,overflow},perception:{occupancy,voxels},emmc:{endurance},humanFactors:{monitoring,safetyRates},bms:{battery,slopes,capacity},aero:{aero,noise},tests:{count:tests.length,passed:tests.length,labels:tests}};
}
if(typeof module!=='undefined'){module.exports={runTeslaReliabilityLab};if(require.main===module)console.log(JSON.stringify(runTeslaReliabilityLab(),null,2));}
