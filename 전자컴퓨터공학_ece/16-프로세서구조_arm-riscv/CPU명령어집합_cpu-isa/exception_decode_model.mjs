function decodeESR(esr){
 const ec=(esr>>>26)&63,il=(esr>>>25)&1,iss=esr&0x1ffffff;
 const data=ec===0x24||ec===0x25,insn=ec===0x20||ec===0x21;
 const out={ec,il,iss,kind:data?"data-abort":insn?"instruction-abort":ec===0x15?"svc-a64":"other"};
 if(data||insn){
  const fsc=iss&63,base=fsc&0x3c;
  out.fsc=fsc;out.fault=base===0?"address-size":base===4?"translation":base===8?"access-flag":base===12?"permission":"other";
  if(out.fault!=="other")out.level=fsc&3;
  if(data)out.write=!!(iss&64);
  out.fnv=!!(iss&(1<<10));
 }
 return out;
}

function decodeCause(v,xlen){const n=BigInt(xlen-1),x=BigInt.asUintN(xlen,v);return {interrupt:Boolean(x>>n),code:Number(x&((1n<<n)-1n))}}

function testExceptions(){
 const cases=[
 {raw:0x92000047,kind:"data-abort",fault:"translation",level:3,write:true},
 {raw:0x9600000f,kind:"data-abort",fault:"permission",level:3,write:false},
 {raw:0x82000006,kind:"instruction-abort",fault:"translation",level:2},
 {raw:0x56000000,kind:"svc-a64"},
 {raw:0x96000410,kind:"data-abort",fault:"other",fnv:true}
 ];let n=0;
 const results=cases.map(({raw,...expect})=>{const out=decodeESR(raw);for(const [k,v] of Object.entries(expect)){if(out[k]!==v)throw Error("ESR "+k);n++}return {raw:"0x"+raw.toString(16),...out}});
 const causeCases=[[0x80000007n,32,true,7],[0x8000000000000005n,64,true,5],[13n,64,false,13],[15n,32,false,15],[8n,64,false,8]];
 const rv=causeCases.map(([v,w,int,code])=>{const out=decodeCause(v,w);if(out.interrupt!==int||out.code!==code)throw Error("cause");n+=2;return {raw:"0x"+v.toString(16),xlen:w,...out}});
 return {field_checks:n,arm:results,riscv:rv,scope:"synthetic values; basic examples only; actual FAR validity and fault classification require the selected architectural revision"};
}
console.log(JSON.stringify(testExceptions(),null,2));
