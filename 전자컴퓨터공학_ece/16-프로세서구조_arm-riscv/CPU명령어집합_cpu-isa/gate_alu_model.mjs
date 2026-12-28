function fullAdder(a,b,c){return {sum:a^b^c,carry:(a&b)|(a&c)|(b&c)}}

function gateAlu(a,b,width,op){
 const sub=op==="SUB";let r=0,carry=sub?1:0,intoTop=0;
 for(let i=0;i<width;i++){
  const x=(a>>>i)&1,y=(b>>>i)&1;
  if(i===width-1)intoTop=carry;
  const f=fullAdder(x,y^(sub?1:0),carry);carry=f.carry;
  const bit=op==="AND"?x&y:op==="OR"?x|y:op==="XOR"?x^y:f.sum;
  r+=bit*2**i;
 }
 const arith=op==="ADD"||sub;
 return {r,n:Number(r>=2**(width-1)),z:Number(r===0),c:arith?carry:0,v:arith?(intoTop^carry):0}
}

function arithmeticOracle(a,b,w,op){
 const m=2**w,h=m/2,sa=a>=h?a-m:a,sb=b>=h?b-m:b;
 let r=0,c=0,v=0;
 if(op==="ADD"||op==="SUB"){
  const wide=op==="ADD"?a+b:a-b,signed=op==="ADD"?sa+sb:sa-sb;
  r=((wide%m)+m)%m;c=Number(op==="ADD"?wide>=m:a>=b);v=Number(signed< -h||signed>=h);
 }else{r=Number(op==="AND"?BigInt(a)&BigInt(b):op==="OR"?BigInt(a)|BigInt(b):BigInt(a)^BigInt(b))}
 return {r,n:Number(r>=h),z:Number(r===0),c,v}
}

function testGates(){
 let fa=0;for(let a=0;a<2;a++)for(let b=0;b<2;b++)for(let c=0;c<2;c++){const x=fullAdder(a,b,c);if(x.sum+2*x.carry!==a+b+c)throw Error("full adder");fa++}
 const ops=["ADD","SUB","AND","OR","XOR"];let n8=0,n32=0,seed=0x129ac781;
 const next=()=>seed=(Math.imul(seed,1664525)+1013904223)>>>0;
 const check=(a,b,w)=>{for(const op of ops){const x=gateAlu(a,b,w,op),y=arithmeticOracle(a,b,w,op);for(const k of Object.keys(y))if(x[k]!==y[k])throw Error("ALU "+w+" "+op+" "+a+" "+b+" "+k)}}
 for(let a=0;a<256;a++)for(let b=0;b<256;b++){check(a,b,8);n8+=ops.length}
 const edges=[0,1,2,0x7fffffff,0x80000000,0x80000001,0xffffffff,0xaaaaaaaa,0x55555555];
 for(const a of edges)for(const b of edges){check(a,b,32);n32+=ops.length}
 for(let i=0;i<2048;i++){check(next(),next(),32);n32+=ops.length}
 return {full_adder_truth_table:fa,alu8_cases:n8,alu32_cases:n32,alu_cases:n8+n32,compared_fields:["r","n","z","c","v"],scope:"JS combinational gate model; not RTL simulation or physical execution"}
}
console.log(JSON.stringify(testGates(),null,2));
