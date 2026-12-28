function runToy(t,mut="none"){
 const regs=new Uint32Array(32);for(const [r,v] of Object.entries(t.init))regs[Number(r)]=v>>>0;regs[0]=0;
 let pc=0x100;
 const a=regs[t.rs1||0],b=regs[t.rs2||0],raw=t.imm||0;
 const si=mut==="zero_extend_imm"?raw&4095:((raw&4095)^2048)-2048;
 let val=0,write=true;
 switch(t.op){
 case "ADD":val=a+b;break;
 case "SUB":val=mut==="sub_as_add"?a+b:a-b;break;
 case "SLT":val=Number(mut==="signed_as_unsigned"?a<b:(a|0)<(b|0));break;
 case "SLTU":val=Number(a<b);break;
 case "SRA":val=mut==="sra_as_srl"?a>>>(b&31):(a|0)>>(b&31);break;
 case "SLL":val=mut==="unmasked_shift"&&b>=32?0:a<<(b&31);break;
 case "ADDI":val=a+si;break;
 case "BEQ":write=false;if(a===b)pc+=t.off-4;break;
 default:throw Error("unsupported toy op")
 }
 if(write&&(t.rd!==0||mut==="write_x0"))regs[t.rd]=val>>>0;
 pc+=mut==="pc_plus_two"?2:4;
 return {rd:write?regs[t.rd]:null,x0:regs[0],pc}
}

function testMutants(){
 const cases=[
 {id:"ADD_WRAP",op:"ADD",rd:3,rs1:1,rs2:2,init:{1:0xffffffff,2:1},want:{rd:0,x0:0,pc:260}},
 {id:"SUB_BORROW",op:"SUB",rd:3,rs1:1,rs2:2,init:{1:0,2:1},want:{rd:0xffffffff,x0:0,pc:260}},
 {id:"SLT_NEGATIVE",op:"SLT",rd:3,rs1:1,rs2:2,init:{1:0xffffffff,2:1},want:{rd:1,x0:0,pc:260}},
 {id:"SLTU_UNSIGNED",op:"SLTU",rd:3,rs1:1,rs2:2,init:{1:0xffffffff,2:1},want:{rd:0,x0:0,pc:260}},
 {id:"SRA_SIGN",op:"SRA",rd:3,rs1:1,rs2:2,init:{1:0x80000000,2:1},want:{rd:0xc0000000,x0:0,pc:260}},
 {id:"SLL_MASK",op:"SLL",rd:3,rs1:1,rs2:2,init:{1:1,2:32},want:{rd:1,x0:0,pc:260}},
 {id:"ADDI_NEG",op:"ADDI",rd:3,rs1:1,imm:4095,init:{1:1},want:{rd:0,x0:0,pc:260}},
 {id:"X0_DISCARD",op:"ADD",rd:0,rs1:1,rs2:2,init:{1:1,2:2},want:{rd:0,x0:0,pc:260}},
 {id:"RD_ALIAS",op:"ADD",rd:1,rs1:1,rs2:2,init:{1:10,2:20},want:{rd:30,x0:0,pc:260}},
 {id:"BEQ_TAKEN",op:"BEQ",rs1:1,rs2:2,off:16,init:{1:9,2:9},want:{rd:null,x0:0,pc:272}},
 {id:"BEQ_NOT_TAKEN",op:"BEQ",rs1:1,rs2:2,off:16,init:{1:9,2:8},want:{rd:null,x0:0,pc:260}},
 {id:"BEQ_BACKWARD",op:"BEQ",rs1:1,rs2:2,off:-4,init:{1:0,2:0},want:{rd:null,x0:0,pc:252}}
 ];
 const mutants=["zero_extend_imm","sub_as_add","signed_as_unsigned","sra_as_srl","unmasked_shift","write_x0","pc_plus_two"];
 const equal=(a,b)=>Object.keys(b).every(k=>a[k]===b[k]);
 const baseline=cases.map(t=>({id:t.id,pass:equal(runToy(t),t.want)}));if(baseline.some(x=>!x.pass))throw Error("baseline");
 const results=mutants.map(m=>({mutant:m,detected_by:cases.filter(t=>!equal(runToy(t,m),t.want)).map(t=>t.id)}));if(results.some(x=>x.detected_by.length===0))throw Error("undetected mutant");
 return {baseline_cases:cases.length,mutant_executions:cases.length*mutants.length,detected_mutants:results.length,baseline,results,scope:"local educational model with deliberately injected defects; not RTL or silicon bug evidence"}
}
console.log(JSON.stringify(testMutants(),null,2));
