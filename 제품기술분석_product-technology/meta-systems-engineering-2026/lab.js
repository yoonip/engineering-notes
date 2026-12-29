'use strict';
// Independent synthetic math/model checks; run: node lab.js
function runLab(){
  const cases=[];
  function check(id, actual, expected, tol=1e-9){
    const pass=typeof expected==="number"?typeof actual==="number"&&Math.abs(actual-expected)<=tol:actual===expected;
    cases.push({id,actual,expected,tolerance:typeof expected==="number"?tol:null,pass});
  }
  const roof=(p,b,i)=>Math.min(p,b*i);
  const amdahl=(f,s)=>1/(1-f+f/s);
  const ring=(p,M,B,a)=>2*(p-1)*a+2*(p-1)*M/(p*B);
  const auc=(pos,neg)=>pos.reduce((sum,p)=>sum+neg.reduce((s,n)=>s+(p>n?1:p===n?.5:0),0),0)/(pos.length*neg.length);
  const arr=(n,v)=>Array(n).fill(v);
  const energies=(rows)=>rows.reduce((s,[w,t])=>s+w*t,0);
  const uptime=(useful,elapsed)=>useful/elapsed;
  const bound=n=>-Math.log(.05)/n;
  check("NIC_12x800_GBps",12*800/8,1200);
  check("NIC_8x100_GBps",8*100/8,100);
  check("switch_128x800_Tbps",128*800/1000,102.4);
  check("preview_216x400_Tbps",216*400/1000,86.4);
  check("MTIA400_bandwidth_index",1.51,1.51);
  check("MTIA450_bandwidth_index",1.51*2,3.02);
  check("MTIA500_bandwidth_index",1.51*2*1.5,4.53);
  check("roofline_low_intensity",roof(100,2,5),10);
  check("roofline_ridge_intensity",100/2,50);
  check("roofline_high_intensity",roof(100,2,100),100);
  check("decode_weight_only_GB",70*4/8,35);
  check("decode_token_per_sec",2000/35,57.142857142857,1e-8);
  check("amdahl_40pct_3p9x",amdahl(.4,3.9),195/137,1e-8);
  check("amdahl_no_communication",amdahl(0,3.9),1);
  check("amdahl_all_communication",amdahl(1,3.9),3.9);
  check("zero_error_95pct_bound",bound(800e9*60),6.241108903237481e-14,1e-20);
  check("ring_8rank_bytes_per_rank_GB",2*(8-1)/8,1.75);
  check("ring_8rank_ms",ring(8,1,100,2e-6)*1e3,17.528);
  check("FPF_single_plane_upper_fraction",7/8,.875);
  check("FPF_two_planes_upper_fraction",6/8,.75);
  check("goodput_example",uptime(8.5,10),.85);
  check("aggregate_MTBI_minutes_independence",54000/100000*60,32.4);
  check("facility_energy_MWh",100*1.2*8760,1051200);
  check("coolant_water_kg_s",100000/(4186*10),2.388915432393693,1e-8);
  check("MM1_80pct_ms",1000/(100-80),50);
  check("MM1_95pct_ms",1000/(100-95),200);
  check("MM1_latency_ratio",(100-80)/(100-95),4);
  const aPos=arr(90,1),aNeg=arr(10,1),bPos=arr(10,0),bNeg=arr(90,0);
  check("AUC_corpus_A",auc(aPos,aNeg),.5);
  check("AUC_corpus_B",auc(bPos,bNeg),.5);
  check("AUC_pooled_shortcut",auc([...aPos,...bPos],[...aNeg,...bNeg]),.9);
  check("AUC_perfect_rank",auc([2,3],[0,1]),1);
  check("AUC_reversed_rank",auc([0,1],[2,3]),0);
  check("battery_Wh_nominal",.3*3.8,1.14);
  check("battery_Wh_usable",.3*3.8*.8,.912);
  check("battery_24h_average_mW",.912/24*1000,38);
  const avg=20*.9+300*.05+500*.05;
  check("wearable_weighted_mW",avg,58);
  check("wearable_runtime_h",.912/(avg/1000),15.724137931034482,1e-8);
  check("battery_droop_voltage",3.6-.8*.25,3.4);
  check("trace_energy_J",energies([[.04,10],[.45,2],[.9,1],[.1,2]]),2.4);
  check("trace_average_mW",2.4/15*1000,160);
  // Local mock only. No real accounts, services, or external changes.
  function effectModel(events){
    const seen=new Set();let count=0, allowed=false;
    for(const e of events){
      if(e.type==="grant")allowed=true;
      else if(e.type==="revoke")allowed=false;
      else if(e.type==="commit"&&allowed&&!seen.has(e.id)){seen.add(e.id);count++;}
    }
    return count;
  }
  check("mock_no_consent",effectModel([{type:"commit",id:"a"}]),0);
  check("mock_duplicate_dedup",effectModel([{type:"grant"},{type:"commit",id:"a"},{type:"commit",id:"a"}]),1);
  check("mock_revocation",effectModel([{type:"grant"},{type:"revoke"},{type:"commit",id:"b"}]),0);
  check("mock_distinct_jobs",effectModel([{type:"grant"},{type:"commit",id:"a"},{type:"commit",id:"b"}]),2);
  return {scope:"Independent educational mathematical and in-memory mock checks; no Meta hardware/API, workload replay, or production tests.",execution:"JavaScript function executed in the ChatGPT tool runtime; standalone Node.js entry provided but Node CLI not executed here.",total:cases.length,passed:cases.filter(c=>c.pass).length,failed:cases.filter(c=>!c.pass).length,cases};
}
const result=runLab();
console.log(JSON.stringify(result,null,2));
if(result.failed)process.exitCode=1;
