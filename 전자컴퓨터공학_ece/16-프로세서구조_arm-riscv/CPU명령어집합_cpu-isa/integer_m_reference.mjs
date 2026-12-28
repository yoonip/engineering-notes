function mask(w){return (1n<<BigInt(w))-1n}

function u(v,w){return v&mask(w)}

function s(v,w){v=u(v,w);return v&(1n<<BigInt(w-1))?v-(1n<<BigInt(w)):v}

function multiplyUnsigned(a,b){let p=0n;while(b){if(b&1n)p+=a;a<<=1n;b>>=1n}return p}

function divUnsigned(a,b,w){if(!b)return [mask(w),a];let q=0n,r=0n;for(let i=w-1;i>=0;i--){r=(r<<1n)|((a>>BigInt(i))&1n);if(r>=b){r-=b;q|=1n<<BigInt(i)}}return [q,r]}

function model(a,b,w){
 a=u(a,w);b=u(b,w);const sa=s(a,w),sb=s(b,w),abs=x=>x<0n?-x:x;
 const pp=multiplyUnsigned(a,b),pSS=(sa<0n)!==(sb<0n)?-multiplyUnsigned(abs(sa),abs(sb)):multiplyUnsigned(abs(sa),abs(sb));
 const pSU=sa<0n?-multiplyUnsigned(abs(sa),b):multiplyUnsigned(abs(sa),b);
 const [qu,ru]=divUnsigned(a,b,w);let qs,rs;
 if(sb===0n){qs=mask(w);rs=a}else{let [q,r]=divUnsigned(abs(sa),abs(sb),w);qs=u((sa<0n)!==(sb<0n)?-q:q,w);rs=u(sa<0n?-r:r,w)}
 return [u(pp,w),u(pSS>>BigInt(w),w),u(pSU>>BigInt(w),w),u(pp>>BigInt(w),w),qs,qu,rs,ru]
}

function oracle(a,b,w){
 a=BigInt.asUintN(w,a);b=BigInt.asUintN(w,b);const x=BigInt.asIntN(w,a),y=BigInt.asIntN(w,b),n=BigInt(w),N=(v)=>BigInt.asUintN(w,v);
 return [N(a*b),N((x*y)>>n),N((x*b)>>n),N((a*b)>>n),y===0n?N(-1n):N(x/y),b===0n?N(-1n):a/b,y===0n?a:N(x%y),b===0n?a:a%b]
}

function testM(){
 const stats=[];let seed=0x6a09e667f3bcc909n;
 const next=()=>{seed=BigInt.asUintN(64,seed*6364136223846793005n+1442695040888963407n);return seed};
 for(const w of [8,32,64]){
  let pairs=0;const check=(a,b)=>{const got=model(a,b,w),exp=oracle(a,b,w);if(got.some((v,i)=>v!==exp[i]))throw Error("M mismatch "+w+" "+a+" "+b);pairs++};
  if(w===8){for(let a=0n;a<256n;a++)for(let b=0n;b<256n;b++)check(a,b)}
  else{const top=1n<<BigInt(w-1),lim=mask(w),edges=[0n,1n,2n,top-1n,top,top+1n,lim-1n,lim];for(const a of edges)for(const b of edges)check(a,b);for(let k=0;k<1024;k++)check(next(),next())}
  stats.push({width:w,operand_pairs:pairs,operation_comparisons:pairs*8})
 }
 return stats
}
console.log(JSON.stringify(testM(),null,2));
