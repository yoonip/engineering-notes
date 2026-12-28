function pte(ppn,flags){return (ppn<<10n)|BigInt(flags)}

function vpn(va,i){return Number((va>>BigInt(12+9*i))&511n)}

function canonical(va){return va>=0n&&va<(1n<<64n)&&BigInt.asUintN(64,BigInt.asIntN(39,va))===va}

function permission(f,mode,access,sum=false,mxr=false){
 const V=!!(f&1),R=!!(f&2),W=!!(f&4),X=!!(f&8),U=!!(f&16),A=!!(f&64),D=!!(f&128);
 if(!V||(!R&&W)||(!R&&!X))return false;
 if(mode==="U"&&!U)return false;
 if(mode==="S"&&U&&(access==="X"||!sum))return false;
 if(access==="R"&&!(R||(mxr&&X)))return false;
 if(access==="W"&&!W)return false;
 if(access==="X"&&!X)return false;
 return A&&(access!=="W"||D);
}

function walk(va,root,table,mode,access,sum=false,mxr=false){
 if(!["S","U"].includes(mode)||!["R","W","X"].includes(access))throw Error("unsupported model mode");
 if(!canonical(va))return {status:"page-fault",reason:"noncanonical"};
 let base=root;
 for(let level=2;level>=0;level--){
   const at=(base<<12n)+8n*BigInt(vpn(va,level)),word=table.get(at);
   if(word===undefined)return {status:"access-fault",reason:"missing synthetic PTE"};
   const f=Number(word&1023n),v=!!(f&1),r=!!(f&2),w=!!(f&4),x=!!(f&8);
   if(word<0n||word>>54n||!v||(!r&&w))return {status:"page-fault",reason:"invalid/reserved"};
   const ppn=(word>>10n)&((1n<<44n)-1n);
   if(!r&&!x){
     if(level===0||(f&(16|64|128)))return {status:"page-fault",reason:"invalid nonleaf"};
     base=ppn;continue;
   }
   if(!permission(f,mode,access,sum,mxr))return {status:"page-fault",reason:"permission or A/D"};
   const k=BigInt(level*9),lowMask=(1n<<k)-1n;
   if(ppn&lowMask)return {status:"page-fault",reason:"misaligned superpage"};
   const pageMask=(1n<<(k+12n))-1n;
   return {status:"ok",pa:(ppn<<12n)|(va&pageMask),level};
 }
 throw Error("unreachable");
}

function mapping(va,level,ppn,flags){
 const root=1n,table=new Map();let b=root;
 for(let i=2;i>=level;i--){
  const at=(b<<12n)+BigInt(vpn(va,i)*8);
  if(i===level)table.set(at,pte(ppn,flags));else {const next=b+1n;table.set(at,pte(next,1));b=next}
 }
 return {root,table};
}

function runSv39(){
 let checks=0;const ck=(ok,tag)=>{checks++;if(!ok)throw Error(tag)};
 const examples=[];
 for(const [va,l,ppn,exp] of [[0x12345abcn,0,0x80001n,0x80001abcn],[0x12345abcn,1,0x80200n,0x80345abcn],[0x12345abcn,2,0x80000n,0x92345abcn],[0xffffffc000000fffn,0,0x90000n,0x90000fffn]]){
  const {root,table}=mapping(va,l,ppn,0xd7);
  const r=walk(va,root,table,"U","R");ck(r.status==="ok"&&r.pa===exp,"leaf");
  examples.push({va:"0x"+va.toString(16),level:l,pa:"0x"+r.pa.toString(16)});
 }
 let va=0x12345abcn,m=mapping(va,1,0x80001n,0xd7);
 ck(walk(va,m.root,m.table,"U","R").reason==="misaligned superpage","alignment");
 ck(walk(0x4000000000n,m.root,m.table,"U","R").reason==="noncanonical","canonical");
 ck(walk(va,1n,new Map(),"U","R").status==="access-fault","missing");
 m=mapping(va,0,0x80001n,0xd7);m.table.set(4096n+8n*BigInt(vpn(va,2)),pte(2n,17));
 ck(walk(va,m.root,m.table,"U","R").reason==="invalid nonleaf","nonleaf");
 m=mapping(va,2,0x80000n,0xd7);m.table.set(4096n+8n*BigInt(vpn(va,2)),pte(0x80000n,0xd7)|(1n<<63n));
 ck(walk(va,m.root,m.table,"U","R").reason==="invalid/reserved","reserved");
 // Independent expected outcome: list permitted operations, apply user/page and A/D rules.
 let combos=0;
 for(let f=0;f<256;f++){
  for(const mode of ["U","S"])for(const op of ["R","W","X"])for(const sum of [false,true])for(const mxr of [false,true]){
    const valid=(f%2===1)&&((f&6)!==4)&&((f&10)!==0);
    const pageUser=(f&16)!==0;
    const allowed=new Set();if(f&2)allowed.add("R");if(f&4)allowed.add("W");if(f&8){allowed.add("X");if(mxr)allowed.add("R")}
    const domain=mode==="U"?pageUser:(!pageUser||(sum&&op!=="X"));
    const ad=(f&64)!==0&&(op!=="W"||(f&128)!==0);
    const expect=valid&&domain&&ad&&allowed.has(op);
    ck(permission(f,mode,op,sum,mxr)===expect,"permission matrix");combos++;
  }
 }
 return {checks,permission_cases:combos,examples,scope:"synthetic Sv39 baseline; Svade-style A/D fault; no physical memory or OS page-table access"}
}
console.log(JSON.stringify(runSv39(),null,2));
