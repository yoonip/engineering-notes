function enumerate(programs,mode){
 const start={pc:[0,0],mem:{x:0,y:0},buf:[[],[]],regs:[{},{}]},stack=[start],seen=new Set(),outcomes=new Set();
 function key(st){return JSON.stringify(st)}
 function copy(st){return JSON.parse(JSON.stringify(st))}
 while(stack.length){
  const st=stack.pop(),k=key(st);if(seen.has(k))continue;seen.add(k);
  if(st.pc.every((p,t)=>p===programs[t].length)&&st.buf.every(b=>b.length===0)){outcomes.add(JSON.stringify(st.regs));continue}
  for(let t=0;t<2;t++){
   if(mode==="TSO"&&st.buf[t].length){const z=copy(st),v=z.buf[t].shift();z.mem[v.loc]=v.value;stack.push(z)}
   const op=programs[t][st.pc[t]];if(!op)continue;
   if(op.kind==="F"&&mode==="TSO"&&st.buf[t].length)continue;
   const z=copy(st);z.pc[t]++;
   if(op.kind==="S"){if(mode==="TSO")z.buf[t].push({loc:op.loc,value:op.value});else z.mem[op.loc]=op.value}
   else if(op.kind==="L"){const own=[...z.buf[t]].reverse().find(b=>b.loc===op.loc);z.regs[t][op.reg]=own?own.value:z.mem[op.loc]}
   else if(op.kind!=="F")throw Error("unknown op");
   stack.push(z)
  }
 }
 return {states:seen.size,outcomes:[...outcomes].sort().map(x=>JSON.parse(x))}
}

function testMemory(){
 const S=(loc,value=1)=>({kind:"S",loc,value}),L=(loc,reg)=>({kind:"L",loc,reg}),F={kind:"F"};
 const cases={SB:[[S("x"),L("y","r0")],[S("y"),L("x","r1")]],SB_fenced:[[S("x"),F,L("y","r0")],[S("y"),F,L("x","r1")]],MP:[[S("x"),S("y")],[L("y","flag"),L("x","data")]],own_forward:[[S("x"),L("x","r0")],[L("x","r1")]]};
 const results={};for(const [name,p] of Object.entries(cases)){results[name]={};for(const mode of ["SC","TSO"])results[name][mode]=enumerate(p,mode)}
 const has=(name,mode,pred)=>results[name][mode].outcomes.some(pred);
 if(has("SB","SC",r=>r[0].r0===0&&r[1].r1===0))throw Error("SC SB");
 if(!has("SB","TSO",r=>r[0].r0===0&&r[1].r1===0))throw Error("TSO SB");
 if(has("SB_fenced","TSO",r=>r[0].r0===0&&r[1].r1===0))throw Error("fenced SB");
 if(has("MP","TSO",r=>r[1].flag===1&&r[1].data===0))throw Error("TSO MP");
 if(has("own_forward","TSO",r=>r[0].r0!==1))throw Error("forwarding");
 return results
}
console.log(JSON.stringify(testMemory(),null,2));
