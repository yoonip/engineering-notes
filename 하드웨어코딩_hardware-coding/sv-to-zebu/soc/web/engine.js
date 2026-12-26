// AIGER 리터럴 2*n은 변수 n, 2*n+1은 그 반전입니다. 0과 1은 상수입니다.
class Board {
  constructor(model, words) {
    this.net=model;
    this.words=words;
    this.state=new Uint8Array(model.M+1);
    this.first=Object.keys(model.pins).length+1;
    this.next=new Uint8Array(model.L);
    if(words.length!==2*(model.A+model.L)) throw Error("손상된 회로 데이터");
    this.resetModel();
  }
  resetModel(){
    this.state.fill(0);
    for(let i=0;i<this.net.L;i++) this.state[this.first+i]=this.words[2*i+1];
    this.t=0;this.cycle=0;this.spc=0;this.changes=[];
    this.edge(0,0,0);
  }
  edge(clk,out,reset) {
    const v=this.state,w=this.words,first=this.first,L=this.net.L,p=this.net.pins;
    // 이전 에지에서 계산한 다음 상태를 일괄 반영합니다. 순서대로 덮으면 회로가 달라집니다.
    v[p.clk]=clk; v[p.out_clk]=out; v[p.arst_n]=reset;
    let k=2*L;
    for(let i=first+L;i<v.length;i++){
      const a=w[k++],b=w[k++];
      v[i]=(v[a>>1]^(a&1))&(v[b>>1]^(b&1));
    }
    for(let i=0;i<L;i++){
      const d=w[i*2];
      this.next[i]=v[d>>1]^(d&1);
    }
    // 조합 출력은 현재 시점의 상태를 읽습니다. 결과는 하강 에지 기준입니다.
    v.set(this.next,first);
  }
  bit(name){
    const n=this.net.ports[name]; if(n===undefined) throw Error(name);
    return this.state[n>>1]^(n&1);
  }
  bus(name,width) {
    let value=0;
    for(let i=width-1;i>=0;i--) value=2*value+this.bit(name+'['+i+']');
    return value;
  }
  snapshot(){
    return {pc:this.bus("pc",32),sum:this.bus("sum",32),count:this.bus("count",16),
      fault:this.bus("fault",2),halted:this.bit("halted"),trap:this.bit("trap"),
      irq:this.bit("irq"),pwm:this.bit("pwm"),tick:this.bit("tick"),cycle:this.cycle};
  }
  step(period) {
    // 시간 단위는 0.5 ns입니다. 두 클록이 동시에 변하면 한 번만 평가합니다.
    const end=this.t+8;
    for(let n=this.t+1;n<=end;n++){
      if(n%4!==0 && n%period!==0) continue;
      this.edge((n/4|0)&1,(n/period|0)&1,n>=64?1:0);
    }
    this.t=end;this.cycle=Math.max(0,(this.t-64)/8);
    const state=this.snapshot();
    if(state.pc!==this.spc){
      this.changes.push([this.cycle,state.pc]);
      this.spc=state.pc;
    }
    return state;
  }
}
