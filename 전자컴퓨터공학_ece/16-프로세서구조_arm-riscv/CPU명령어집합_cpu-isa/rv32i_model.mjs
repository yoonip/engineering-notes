function u32(x){return x>>>0}

function signed(x){return x|0}

function sx(x,b){const sign=2**(b-1);return (x&(sign-1))-(x&sign)}

function hex(x){return "0x"+u32(x).toString(16).padStart(8,"0")}

function cpu(words=[],size=1024){
  if(size<4*words.length||size<4)throw Error("memory too small");
  const m=new Uint8Array(size),v=new DataView(m.buffer),r=new Uint32Array(32);
  words.forEach((w,i)=>v.setUint32(i*4,w,true));
  return {m,v,r,pc:0,retired:0,trap:null};
}

function step(c){
  if(c.trap)return null;
  const pc=c.pc, r=c.r, v=c.v;
  const fail=(reason,addr=pc)=>{c.trap={reason,pc,addr:u32(addr)};return {pc,trap:reason,addr:u32(addr)}};
  const access=(addr,n)=>addr%n!==0?"misaligned":addr>c.m.length-n?"access-fault":null;
  const f=access(pc,4);if(f)return fail("instruction-"+f);
  const w=v.getUint32(pc,true),op=w&127,rd=(w>>>7)&31,f3=(w>>>12)&7,rs1=(w>>>15)&31,rs2=(w>>>20)&31,f7=w>>>25,a=r[rs1],b=r[rs2];
  const i=sx(w>>>20,12),s=sx(((w>>>25)<<5)|((w>>>7)&31),12),
    bo=sx(((w>>>31)<<12)|(((w>>>7)&1)<<11)|(((w>>>25)&63)<<5)|(((w>>>8)&15)<<1),13),
    j=sx(((w>>>31)<<20)|(w&0xff000)|(((w>>>20)&1)<<11)|(((w>>>21)&1023)<<1),21);
  let next=u32(pc+4),result=null,store=null,name="";
  const bad=()=>fail("unsupported-or-illegal");
  if(op===0x37){name="LUI";result=w&0xfffff000}
  else if(op===0x17){name="AUIPC";result=pc+(w&0xfffff000)}
  else if(op===0x6f){name="JAL";result=next;next=u32(pc+j)}
  else if(op===0x67&&f3===0){name="JALR";result=next;next=u32((a+i)&~1)}
  else if(op===0x63){
    const tests={0:["BEQ",a===b],1:["BNE",a!==b],4:["BLT",signed(a)<signed(b)],5:["BGE",signed(a)>=signed(b)],6:["BLTU",a<b],7:["BGEU",a>=b]};
    if(!tests[f3])return bad();let take;[name,take]=tests[f3];if(take)next=u32(pc+bo);
  }else if(op===0x03){
    const loads={0:["LB",1,true],1:["LH",2,true],2:["LW",4,false],4:["LBU",1,false],5:["LHU",2,false]};
    if(!loads[f3])return bad();let n,sg;[name,n,sg]=loads[f3];const addr=u32(a+i),err=access(addr,n);if(err)return fail("load-"+err,addr);
    const raw=n===1?v.getUint8(addr):n===2?v.getUint16(addr,true):v.getUint32(addr,true);
    result=sg?sx(raw,n*8):raw;
  }else if(op===0x23){
    if(f3>2)return bad();const n=1<<f3,addr=u32(a+s),err=access(addr,n);if(err)return fail("store-"+err,addr);
    name=["SB","SH","SW"][f3];store={addr,n,value:b};
  }else if(op===0x13){
    const sh=(w>>>20)&31;
    if(f3===0){name="ADDI";result=a+i}
    else if(f3===2){name="SLTI";result=+(signed(a)<i)}
    else if(f3===3){name="SLTIU";result=+(a<u32(i))}
    else if(f3===4){name="XORI";result=a^i}
    else if(f3===6){name="ORI";result=a|i}
    else if(f3===7){name="ANDI";result=a&i}
    else if(f3===1&&f7===0){name="SLLI";result=a<<sh}
    else if(f3===5&&(f7===0||f7===32)){name=f7?"SRAI":"SRLI";result=f7?signed(a)>>sh:a>>>sh}
    else return bad();
  }else if(op===0x33){
    const sh=b&31;
    if(f3===0&&(f7===0||f7===32)){name=f7?"SUB":"ADD";result=f7?a-b:a+b}
    else if(f3===5&&(f7===0||f7===32)){name=f7?"SRA":"SRL";result=f7?signed(a)>>sh:a>>>sh}
    else if(f7===0){
      const ops={1:["SLL",a<<sh],2:["SLT",+(signed(a)<signed(b))],3:["SLTU",+(a<b)],4:["XOR",a^b],6:["OR",a|b],7:["AND",a&b]};
      if(!ops[f3])return bad();[name,result]=ops[f3];
    }else return bad();
  }else if(w===0x00100073)return fail("breakpoint");
  else if(w===0x00000073)return fail("environment-call");
  else return bad();
  // Validate control target before writing link register; faults do not retire here.
  if(next%4!==0)return fail("instruction-misaligned",next);
  if(store){const {addr,n,value}=store;if(n===1)v.setUint8(addr,value);else if(n===2)v.setUint16(addr,value,true);else v.setUint32(addr,value,true);}
  if(result!==null&&rd!==0)r[rd]=u32(result);
  r[0]=0;c.pc=next;c.retired++;
  return {pc,word:w,name,next,rd:result!==null&&rd!==0?rd:null,value:result!==null&&rd!==0?r[rd]:null,store};
}

function run(c,max=1000){let trace=[];for(let n=0;n<max&&!c.trap;n++)trace.push(step(c));if(!c.trap)throw Error("step limit");return trace}

function encR(f3,f7=0,rd=3,a=1,b=2){return u32((f7<<25)|(b<<20)|(a<<15)|(f3<<12)|(rd<<7)|0x33)}

function encI(f3,imm,rd=3,a=1,op=0x13){return u32(((imm&4095)<<20)|(a<<15)|(f3<<12)|(rd<<7)|op)}

function encS(f3,imm,a=1,b=2){const u=imm&4095;return u32(((u>>>5)<<25)|(b<<20)|(a<<15)|(f3<<12)|((u&31)<<7)|0x23)}

function encB(f3,off,a=1,b=2){const u=off&8191;return u32(((u&4096)<<19)|((u&2016)<<20)|(b<<20>>>0)|(a<<15)|(f3<<12)|((u&30)<<7)|((u&2048)>>>4)|0x63)}

function selfTest(){
  let count=0,seed=0x12345678,covered=new Set();
  function check(cond,label){count++;if(!cond)throw Error("FAIL "+label)}
  function exec(word,a,b){const c=cpu([word]);c.r[1]=a;c.r[2]=b;const t=step(c);if(t.name)covered.add(t.name);return c}
  const pairs=[[0,0],[0xffffffff,1],[0x80000000,0x7fffffff],[0x80000000,31],[1,32],[0xffffffff,0xffffffff]];
  const rnd=()=>{seed=u32(Math.imul(seed,1664525)+1013904223);return seed};
  for(let n=0;n<128;n++)pairs.push([rnd(),rnd()]);
  const rr=[
    [0,0,"ADD",(a,b)=>Number((BigInt(a)+BigInt(b))&0xffffffffn)],
    [0,32,"SUB",(a,b)=>Number((BigInt(a)-BigInt(b))&0xffffffffn)],
    [1,0,"SLL",(a,b)=>Number((BigInt(a)<<BigInt(b%32))&0xffffffffn)],
    [2,0,"SLT",(a,b)=>+(BigInt.asIntN(32,BigInt(a))<BigInt.asIntN(32,BigInt(b)))],
    [3,0,"SLTU",(a,b)=>+(a<b)],
    [4,0,"XOR",(a,b)=>Number(BigInt(a)^BigInt(b))],
    [5,0,"SRL",(a,b)=>Math.floor(a/2**(b%32))],
    [5,32,"SRA",(a,b)=>Number(BigInt.asUintN(32,BigInt.asIntN(32,BigInt(a))>>BigInt(b%32)))],
    [6,0,"OR",(a,b)=>Number(BigInt(a)|BigInt(b))],
    [7,0,"AND",(a,b)=>Number(BigInt(a)&BigInt(b))]
  ];
  for(const [a,b] of pairs)for(const [f3,f7,name,oracle] of rr){
    const c=exec(encR(f3,f7),a,b);check(!c.trap&&c.r[3]===oracle(a,b)&&c.pc===4,name);
  }
  const ii=[[0,-1,0xffffffff,0xfffffffe],[2,0,0xffffffff,1],[3,-1,0x80000000,1],[4,-1,0x12345678,0xedcba987],[6,0xf0,0x12340000,0x123400f0],[7,0xff,0x12345678,0x78],[1,31,1,0x80000000],[5,31,0x80000000,1],[5,0x41f,0x80000000,0xffffffff]];
  for(const [f3,imm,a,e] of ii){const c=exec(encI(f3,imm),a,0);check(!c.trap&&c.r[3]===u32(e),"I-type")}
  for(const [f3,e] of [[0,0xffffff80],[1,0xffff8080],[2,0x12348080],[4,0x80],[5,0x8080]]){
    const c=cpu([encI(f3,0,3,1,3)]);c.r[1]=128;c.v.setUint32(128,0x12348080,true);const t=step(c);covered.add(t.name);check(c.r[3]===e,"load "+f3);
  }
  for(const [f3,n] of [[0,1],[1,2],[2,4]]){
    const c=cpu([encS(f3,0)]);c.r[1]=128;c.r[2]=0x12345678;c.m.fill(0xaa,128,133);const t=step(c);covered.add(t.name);
    const bytes=[0x78,0x56,0x34,0x12];check(bytes.slice(0,n).every((x,i)=>c.m[128+i]===x)&&c.m[128+n]===0xaa,"store "+f3);
  }
  const branches=[[0,2,2,true],[0,2,3,false],[1,2,3,true],[1,2,2,false],[4,0xffffffff,1,true],[4,1,0xffffffff,false],[5,1,0xffffffff,true],[5,0xffffffff,1,false],[6,1,0xffffffff,true],[6,0xffffffff,1,false],[7,0xffffffff,1,true],[7,1,0xffffffff,false]];
  for(const [f3,a,b,take] of branches){const c=exec(encB(f3,8),a,b);check(c.pc===(take?8:4),"branch "+f3)}
  let c=exec(0x123451b7,0,0);check(c.r[3]===0x12345000,"LUI");
  c=cpu([0x00000013,0x12345197]);c.pc=4;covered.add(step(c).name);check(c.r[3]===0x12345004,"AUIPC PC-relative");
  c=exec(0x008001ef,0,0);check(c.r[3]===4&&c.pc===8,"JAL");
  c=exec(encI(0,0,1,1,0x67),13,0);check(c.r[1]===4&&c.pc===12,"JALR same rd and rs1");
  c=exec(encR(0,0,0),1,2);check(c.r[0]===0,"x0 immutable");
  c=cpu([encI(2,0,0,1,3)]);c.r[1]=1024;step(c);check(c.trap?.reason==="load-access-fault"&&c.retired===0,"load x0 still faults");
  c=cpu([encS(2,0)]);c.r[1]=129;c.r[2]=5;const before=[...c.m];step(c);check(c.trap?.reason==="store-misaligned"&&before.every((x,i)=>c.m[i]===x),"misaligned store has no effect in model");
  c=exec(encI(0,0,3,1,0x67),6,0);check(c.trap?.reason==="instruction-misaligned"&&c.r[3]===0,"JALR misaligned no link");
  c=exec(encB(0,2),1,2);check(c.pc===4&&!c.trap,"untaken misaligned branch");
  c=exec(encB(0,2),1,1);check(c.trap?.reason==="instruction-misaligned","taken misaligned branch");
  c=exec(0xffffffff,0,0);check(c.trap?.reason==="unsupported-or-illegal","unsupported");
  c=exec(0x00000073,0,0);check(c.trap?.reason==="environment-call","ecall stop");
  c=exec(0x00100073,0,0);check(c.trap?.reason==="breakpoint","ebreak stop");
  // Words independently produced by Clang assembler + linker, not enc* helpers.
  const words=[0x00000293,0x00000313,0x00b30c63,0x00052383,0x007282b3,0x00450513,0x00130313,0xfedff06f,0x00552023,0x00028513,0x00100073];
  c=cpu(words);c.r[10]=256;c.r[11]=4;[7,0xffffffff,9,12].forEach((x,i)=>c.v.setUint32(256+i*4,x,true));
  const trace=run(c);
  check(c.r[10]===27&&c.v.getUint32(272,true)===27,"array sum modulo 2^32");
  check(c.retired===29&&c.trap?.reason==="breakpoint","29 retired before breakpoint");
  return {checks:count,mnemonics:[...covered].sort(),trace,retired:c.retired,sum:c.r[10],stored:c.v.getUint32(272,true),trap:c.trap};
}

const result = selfTest();
console.log(JSON.stringify(result, null, 2));
