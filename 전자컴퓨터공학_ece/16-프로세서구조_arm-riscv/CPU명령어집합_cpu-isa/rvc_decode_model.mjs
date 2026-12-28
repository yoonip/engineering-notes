function sx(v,n){const s=1<<(n-1);return (v&(s-1))-(v&s)}

function lengthClass(h){return (h&3)!==3?"16-bit":((h>>>2)&7)!==7?"32-bit":"long-or-reserved"}

function decodeCB(h){return sx(((h>>>12&1)<<8)|((h>>>10&3)<<3)|((h>>>5&3)<<6)|((h>>>3&3)<<1)|((h>>>2&1)<<5),9)}

function decodeCJ(h){return sx(((h>>>12&1)<<11)|((h>>>11&1)<<4)|((h>>>9&3)<<8)|((h>>>8&1)<<10)|((h>>>7&1)<<6)|((h>>>6&1)<<7)|((h>>>3&7)<<1)|((h>>>2&1)<<5),12)}

function encodeCB(off,rs,f3){const v=off&0x1ff;return (f3<<13)|((v>>8&1)<<12)|((v>>3&3)<<10)|((rs-8)<<7)|((v>>6&3)<<5)|((v>>1&3)<<3)|((v>>5&1)<<2)|1}

function encodeCJ(off){const v=off&0xfff;return (5<<13)|((v>>11&1)<<12)|((v>>4&1)<<11)|((v>>8&3)<<9)|((v>>10&1)<<8)|((v>>6&1)<<7)|((v>>7&1)<<6)|((v>>1&7)<<3)|((v>>5&1)<<2)|1}

function decodeSubset(h){
 const q=h&3,f=h>>>13,rd=h>>>7&31,imm=sx((h>>>2&31)|((h>>>12&1)<<5),6);
 if(lengthClass(h)!=="16-bit")return {op:"not-c16"};
 if(q===1&&f===0){if(rd===0&&imm===0)return {op:"C.NOP"};if(!rd||!imm)return {op:"hint"};return {op:"C.ADDI",rd,imm}}
 if(q===1&&f===2&&rd!==0)return {op:"C.LI",rd,imm};
 if(q===0&&(f===2||f===6)){const offset=((h>>>10&7)<<3)|((h>>>6&1)<<2)|((h>>>5&1)<<6);return {op:f===2?"C.LW":"C.SW",rs1:8+(h>>>7&7),reg:8+(h>>>2&7),offset}}
 if(q===2&&f===0&&rd!==0&&(h&0x1000)===0&&(h>>>2&31)!==0)return {op:"C.SLLI",rd,shamt:h>>>2&31};
 if(q===1&&(f===6||f===7))return {op:f===6?"C.BEQZ":"C.BNEZ",rs1:8+(h>>>7&7),offset:decodeCB(h)};
 if(q===1&&f===5)return {op:"C.J",offset:decodeCJ(h)};
 return {op:"outside-modeled-subset"};
}

function testCompressed(){
 let classifications={"16-bit":0,"32-bit":0,"long-or-reserved":0};for(let h=0;h<65536;h++)classifications[lengthClass(h)]++;
 if(classifications["16-bit"]!==49152||classifications["32-bit"]!==14336||classifications["long-or-reserved"]!==2048)throw Error("length prefix");
 const examples=[[0x451d,{op:"C.LI",rd:10,imm:7}],[0x157d,{op:"C.ADDI",rd:10,imm:-1}],[0x454c,{op:"C.LW",rs1:10,reg:11,offset:12}],[0xc54c,{op:"C.SW",rs1:10,reg:11,offset:12}],[0x050e,{op:"C.SLLI",rd:10,shamt:3}],[0xc509,{op:"C.BEQZ",rs1:10,offset:10}],[0xc199,{op:"C.BEQZ",rs1:11,offset:6}],[0xa009,{op:"C.J",offset:2}],[1,{op:"C.NOP"}]];
 const decoded=examples.map(([h,want])=>{const got=decodeSubset(h);if(JSON.stringify(got)!==JSON.stringify(want))throw Error("word "+h.toString(16)+JSON.stringify(got));return {halfword:"0x"+h.toString(16).padStart(4,"0"),...got}});
 let b=0,j=0;
 for(const f of [6,7])for(let r=8;r<16;r++)for(let off=-256;off<=254;off+=2){const got=decodeSubset(encodeCB(off,r,f));if(got.offset!==off||got.rs1!==r||got.op!==(f===6?"C.BEQZ":"C.BNEZ"))throw Error("CB");b++}
 for(let off=-2048;off<=2046;off+=2){if(decodeCJ(encodeCJ(off))!==off)throw Error("CJ");j++}
 return {classifications,cb_roundtrips:b,cj_roundtrips:j,known_linked_halfwords:decoded,scope:"RV32C selected forms only; prefix classification is not legality or complete length decoding"}
}
console.log(JSON.stringify(testCompressed(),null,2));
