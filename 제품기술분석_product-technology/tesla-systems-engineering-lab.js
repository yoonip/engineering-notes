// Independent Tesla cross-system educational lab. No live I/O.
// Node.js: node tesla-systems-engineering-lab.js
function runTeslaSystemsLab() {
  "use strict";
  // Independent offline engineering examples. No Tesla data beyond clearly identified public specs.
  const tests=[],check=(b,n)=>{if(!b)throw Error(n);tests.push(n);},near=(a,b,e=1e-8)=>Math.abs(a-b)<e;
  const round=x=>Math.round(x*1e6)/1e6;
  const pct=(a,b)=>round(100*a/b);
  const percentile=(a,p)=>{if(!a.length)return null;return round([...a].sort((x,y)=>x-y)[Math.ceil(a.length*p)-1]);};
  // 1. Hypothetical accelerator roofs. Decimal GB/s, TOPS, OPS/B.
  const platforms=[{id:"baseline",peak:100,bw:100},{id:"compute_10x_only",peak:1000,bw:100},{id:"compute_10x_bw_2x",peak:1000,bw:200},{id:"compute_10x_bw_5x",peak:1000,bw:500}];
  const intensities=[10,100,500,1000,2000,10000];
  const roof=platforms.map(p=>({id:p.id,peak_tops:p.peak,bw_GBps:p.bw,ridge_ops_per_byte:round(p.peak*1000/p.bw),rows:intensities.map(ai=>({intensity:ai,attainable_tops:round(Math.min(p.peak,p.bw*ai/1000)),bound:p.peak<p.bw*ai/1000?"compute":p.peak>p.bw*ai/1000?"memory":"both"}))}));
  for(const r of roof) for(const x of r.rows) check(x.attainable_tops<=r.peak_tops&&x.attainable_tops<=r.bw_GBps*x.intensity/1000,`roof ${r.id} ai=${x.intensity}`);
  check(roof[0].rows[1].attainable_tops===roof[1].rows[1].attainable_tops,"10x peak alone leaves memory-bound example unchanged");
  check(roof[3].rows[1].attainable_tops===50,"5x bandwidth raises memory-bound roof to 50 TOPS");
  // 2. Local matrix multiplication + counted memory reference model.
  // Inputs integer; exact JS number sums small enough to avoid precision loss.
  const N=64,at=(i,j)=>i*N+j;
  const A=Array.from({length:N*N},(_,i)=>(i*17%31)-15);
  const B=Array.from({length:N*N},(_,i)=>(i*13%29)-14);
  const reference=new Array(N*N).fill(0);let naiveReads=0,naiveWrites=0;
  for(let i=0;i<N;i++)for(let j=0;j<N;j++){let s=0;for(let k=0;k<N;k++){s+=A[at(i,k)]*B[at(k,j)];naiveReads+=2;}reference[at(i,j)]=s;naiveWrites++;}
  const tiled=[];
  for(const tile of [4,8,16,32]){
    const C=new Array(N*N).fill(0);let reads=0,writes=0;
    for(let ii=0;ii<N;ii+=tile)for(let jj=0;jj<N;jj+=tile){
      const c=new Array(tile*tile).fill(0);
      for(let kk=0;kk<N;kk+=tile){
        const a=new Array(tile*tile),b=new Array(tile*tile);
        for(let i=0;i<tile;i++)for(let j=0;j<tile;j++){a[i*tile+j]=A[at(ii+i,kk+j)];b[i*tile+j]=B[at(kk+i,jj+j)];reads+=2;}
        for(let i=0;i<tile;i++)for(let j=0;j<tile;j++)for(let k=0;k<tile;k++)c[i*tile+j]+=a[i*tile+k]*b[k*tile+j];
      }
      for(let i=0;i<tile;i++)for(let j=0;j<tile;j++){C[at(ii+i,jj+j)]=c[i*tile+j];writes++;}
    }
    check(C.every((v,i)=>v===reference[i]),`tiled matmul ${tile} matches golden`);
    check(reads===2*N**3/tile&&writes===N*N,`tiled memory accounting ${tile}`);
    // Assume 1-byte inputs and 4-byte output/accumulator; local tile footprint includes both input tiles + accumulator.
    const bytes=reads+4*writes;
    tiled.push({tile,reference_equal:true,input_reads:reads,output_writes:writes,modeled_external_bytes:bytes,local_tile_bytes:6*tile*tile,ops_per_byte:round(2*N**3/bytes)});
  }
  // 3. Fleet queue example: synthetic fixed trips on a single depot (not actual service model).
  // 12 hours arrivals, one time step per minute, first-come-first-served with finite capacity.
  // Each vehicle returns after fixed trip+turnaround; no road network or control.
  const arrivals=Array.from({length:720},(_,t)=>t>=240&&t<420? (t%4===0?3:2) : (t%4===0?2:1));
  const totalDemand=arrivals.reduce((a,b)=>a+b,0);
  function fleet(cars,service){
    const free=Array(cars).fill(0),q=[],waits=[];let busy=0,started=0,peakQ=0;
    for(let t=0;t<720;t++){
      for(let a=0;a<arrivals[t];a++)q.push(t);
      for(let i=0;i<cars&&q.length;i++)if(free[i]<=t){const r=q.shift();waits.push(t-r);free[i]=t+service;started++;}
      busy+=free.filter(x=>x>t).length;
      peakQ=Math.max(peakQ,q.length);
    }
    check(totalDemand===started+q.length,`fleet accounting ${cars}/${service}`);
    return {cars,service_minutes:service,requests:totalDemand,started,unstarted_at_end:q.length,peak_queue:peakQ,
      wait_p50_min:percentile(waits,.5),wait_p95_min:percentile(waits,.95),max_wait_min:waits.length?Math.max(...waits):null,
      utilization_pct:pct(busy,720*cars),started_fraction_pct:pct(started,totalDemand)};
  }
  const fleets=[fleet(24,20),fleet(36,20),fleet(48,20),fleet(36,16)];
  check(fleets[2].unstarted_at_end<=fleets[0].unstarted_at_end,"more fleet capacity reduces unmet requests in fixture");
  // 4. Humanoid task endurance: expected series success + deterministic synthetic tasks.
  const series=[];
  for(const p of [.95,.99,.999,.9999])for(const steps of [10,50,100,500])series.push({step_probability:p,steps,task_success_pct:round(100*p**steps)});
  check(near(series.find(x=>x.step_probability===.99&&x.steps===100).task_success_pct,36.603234,1e-6),"independent 100-step series calculation");
  // Simplified closed-loop thermal energy for generic motor module. No motion/controller or hardware.
  const actuator=[];
  for(const duty of [.25,.5,.75,1]){
    const Rth=.8,Cth=120,ambient=25,lossOn=50,lossOff=2,dt=1;let temp=ambient,peak=temp,energy=0;
    for(let t=0;t<3600;t++){const loss=(t%60<60*duty)?lossOn:lossOff;temp=ambient+(temp-ambient-loss*Rth)*Math.exp(-dt/(Rth*Cth))+loss*Rth;peak=Math.max(peak,temp);energy+=loss/3600;}
    actuator.push({duty,thermal_resistance_K_per_W:Rth,thermal_capacitance_J_per_K:Cth,ambient_C:ambient,loss_energy_Wh:round(energy),peak_C:round(peak),final_C:round(temp)});
    check(peak<=ambient+lossOn*Rth+1e-8,`thermal model bounded ${duty}`);
  }
  check(actuator[3].peak_C>actuator[0].peak_C,"actuator duty affects peak temperature in synthetic model");
  // 5. Vehicle electrical: independent basic power/energy arithmetic.
  const lowVoltage=[12,24,48].map(v=>{const load=600,R=.02,I=load/v;return {volts:v,load_W:load,current_A:I,assumed_wire_loop_ohm:R,wire_loss_W:round(I*I*R),drop_V:round(I*R)};});
  check(near(lowVoltage[0].wire_loss_W/lowVoltage[2].wire_loss_W,16),"same load and resistance 12V/48V I2R ratio");
  const semi={public_range_mi:500,public_kwh_per_mi:1.7,public_peak_charge_MW:1.2,implied_trip_energy_kwh:850,illustrative_60pct_energy_kwh:510,ideal_min_at_peak_min:25.5,required_average_MW_for_30min:1.02};
  check(near(semi.public_range_mi*semi.public_kwh_per_mi,semi.implied_trip_energy_kwh),"Semi trip energy arithmetic");
  check(near(semi.illustrative_60pct_energy_kwh/(semi.public_peak_charge_MW*1000)*60,semi.ideal_min_at_peak_min),"Semi ideal peak-power lower bound");
  // 6. Battery storage energy conservation with hypothetical daily price and load.
  // AC-side charge/discharge; split round trip efficiency symmetrically, simplified SOC.
  function storage(policy){
    const E=9.4,P=4.7,eta=Math.sqrt(.91),reserve=.2*E,dt=.25;
    let soc=.5*E,charged=0,discharged=0,cost=0,loss=0,minimum=soc,maximum=soc,peakImport=0;
    const initial=soc,trace=[];
    for(let k=0;k<96;k++){
      const h=k/4,price=h<6?40:h>=17&&h<21?180:90,load=h>=17&&h<21?6:3;
      let c=0,d=0;
      if(policy==="arbitrage_reserve"){
        if(price===40)c=Math.min(P,(E-soc)/(eta*dt));
        if(price===180)d=Math.min(P,load,(soc-reserve)*eta/dt);
      }else if(policy==="peak_cap"){
        if(h<6)c=Math.min(P,Math.max(0,4-load),(E-soc)/(eta*dt));
        if(load>4)d=Math.min(P,load-4,(soc-reserve)*eta/dt);
      }
      c=Math.max(0,c);d=Math.max(0,d);
      const input=c*dt,output=d*dt;
      soc+=eta*input-output/eta;
      charged+=input;discharged+=output;loss+=input*(1-eta)+output*(1/eta-1);
      const grid=load+c-d;cost+=grid*dt*price;peakImport=Math.max(peakImport,grid);minimum=Math.min(minimum,soc);maximum=Math.max(maximum,soc);
      if(c>1e-9&&d>1e-9)throw Error("simultaneous charge/discharge");
      if(soc<reserve-1e-8||soc>E+1e-8)throw Error("SOC violation");
      trace.push({h,price_assumption_per_MWh:price,load_MW:load,charge_MW:round(c),discharge_MW:round(d),grid_MW:round(grid),SOC_MWh:round(soc)});
    }
    const balance=initial+charged-discharged-loss-soc;
    check(Math.abs(balance)<1e-8,`storage energy conservation ${policy}`);
    check(minimum>=reserve-1e-8&&maximum<=E+1e-8,`storage SOC bounds ${policy}`);
    return {policy,initial_SOC_MWh:round(initial),final_SOC_MWh:round(soc),reserve_MWh:reserve,charged_MWh:round(charged),discharged_MWh:round(discharged),loss_MWh:round(loss),min_SOC_MWh:round(minimum),max_SOC_MWh:round(maximum),peak_grid_import_MW:round(peakImport),grid_energy_cost_assumption_USD:round(cost),balance_error_MWh:round(balance),trace};
  }
  const storageCases=["none","arbitrage_reserve","peak_cap"].map(storage);
  // End SOC differs; cost alone is not comparable profit. Do not assert that cap is met when energy exhausts.
  check(storageCases[0].peak_grid_import_MW===6,"baseline synthetic load peak");
  check(storageCases[2].peak_grid_import_MW>=4,"peak cap limited by finite energy");
  // 7. Cell geometry and manufacturing line, illustrative only.
  const cylinder=(diameter,height)=>({d_mm:diameter,h_mm:height,volume_mm3:Math.PI*(diameter/2)**2*height,surface_mm2:2*Math.PI*(diameter/2)*height+2*Math.PI*(diameter/2)**2});
  const cells=[[21,70],[46,80]].map(([a,b])=>{const c=cylinder(a,b);return {format:`${a}${b}`,volume_cm3:round(c.volume_mm3/1000),surface_cm2:round(c.surface_mm2/100),surface_volume_per_mm:round(c.surface_mm2/c.volume_mm3)};});
  check(cells[1].volume_cm3>cells[0].volume_cm3,"4680 external geometric volume larger than 2170");
  const manufacturing=[];
  for(const avail of [.8,.9,.95])for(const perf of [.85,.95])for(const quality of [.95,.99]){
    const oee=avail*perf*quality;manufacturing.push({availability:avail,performance:perf,quality,OEE_pct:round(oee*100),hypothetical_good_units_per_1000_ideal_slots:round(1000*oee)});
    check(oee<=Math.min(avail,perf,quality),"OEE bounded by each factor "+[avail,perf,quality].join("/"));
  }
  return {schema:"tesla-cross-system-education-v1",date:"2026-12-28",status:"local synthetic engineering calculations and assertions; no product validation",limitations:["No proprietary Tesla implementation, real vehicle, robot, battery, accelerator, factory or grid was tested.","Only Semi range/consumption/peak charge and Megablock nominal energy/power/RTE are taken from published product figures; all other workload parameters and model inputs are illustrative.","The roofline is an upper bound, memory count is an algorithmic model, fleet model has no road topology or charging, task probability assumes independent steps, thermal model is a first-order lumped example, storage cost ignores final SOC value, tariffs, degradation and actual control requirements."],silicon:{roof,matmul:{N,naive_modeled_external_bytes:naiveReads+4*naiveWrites,naive_ops_per_byte:round(2*N**3/(naiveReads+4*naiveWrites)),tiled}},fleet:{demand_pattern:"12h: regular 1-2 requests/min; 3h peak 2-3 requests/min",cases:fleets},robotics:{series,actuator},vehicle:{lowVoltage,semi},energy:{assumptions:{E_MWh:9.4,P_MW:4.7,RTE:.91,reserve_fraction:.2,interval_h:.25,synthetic_grid_prices:true},cases:storageCases},manufacturing:{cells,OEE:manufacturing},tests:{count:tests.length,passed:tests.length,labels:tests}};
}
if(typeof module!=='undefined'){module.exports={runTeslaSystemsLab};if(require.main===module)console.log(JSON.stringify(runTeslaSystemsLab(),null,2));}
