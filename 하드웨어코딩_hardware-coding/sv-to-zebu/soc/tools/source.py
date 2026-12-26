import json,re
from pathlib import Path

notes={}
for p in [*Path("cpu").glob("*.json"),*Path("periph").glob("*.json"),*Path("dv").glob("*.json"),*Path("rtl").glob("*.json")]:
    for f,d in json.loads(p.read_bytes()).items():
        notes.setdefault(f,{}).update(d)
def rows(f):
    return Path(f).read_text(encoding='utf8').splitlines()
files=['rtl/study_soc.sv','cpu/rv_core.sv','cpu/boot_rom.sv','cpu/assemble.py','periph/io_hub.sv','periph/io_devices.sv','rtl/ecc_port.sv','rtl/dma_unit.sv','rtl/pattern_rom.sv','rtl/filter_sink.sv','tb/tb_soc.sv','dv/soc_uvm.sv','emu/soc_board.sv','emu/tb_host.sv']
files+=['cpu/tb_core.sv','cpu/tb_decode.sv','periph/tb_io.sv','tools/audit.py','tools/run_uvm.py','dv/run.sh','emu/flow.sh','emu/compare.py','tools/netlist.py','tools/pack_board.py','web/engine.js','periph/patterns.py','Makefile','cpu/targets.mk','periph/targets.mk','dv/targets.mk']
files+=[s for s in rows('build/design.f') if s not in files]
out={};missing=[]
for f in files:
    raw=rows(f)
    lst=[];generated=[]
    for i,s in enumerate(raw,1):
        delim='//' if f.endswith(('.js','.sv')) else '#'
        code,_,note=s.partition(delim)
        code=code.strip()
        note=note.strip()
        hint=notes.get(f,{}).get(str(i),'')
        if not hint and re.search('[가-힣]',note):hint=note
        if not s.strip():hint=''
        elif not code:hint=hint or '바로 뒤에 있는 구문의 전제와 사용 범위를 설명하는 주석입니다.'
        elif not hint:
            stack=[('`timescale','단위와 반올림 정밀도를 고정합니다. 이 예제의 2.5 ns 반 주기와 4 ns 주기를 같은 시간축에서 비교합니다.'),('`default_nettype none','오탈자가 1비트 신호로 암묵적으로 생성되지 않도록 차단합니다.'),('`default_nettype wire','이후 컴파일할 기존 파일을 위해 암묵적 배선의 기본 설정을 복구합니다.'),('endmodule','이 모듈의 회로 경계입니다. 외부에서는 포트와 매개변수를 통해 연결합니다.'),('endcase','선택한 분기만 이 시점의 동작에 참여합니다. 미정의 선택값의 기본 처리도 위에서 확인합니다.'),('endfunction','함수가 호출자에게 제어와 계산 결과를 돌려주는 범위의 끝입니다.'),('endtask','다음 명령은 이 작업에서 기다린 마지막 시간 이벤트 이후에 진행합니다.'),('endclass','이 객체의 필드와 메서드 범위를 닫습니다.'),('endpackage','이 패키지를 가져올 모듈과 이름 공간의 경계를 정합니다.'),('endinterface','핀과 관찰 역할을 하나로 묶는 인터페이스 선언을 끝냅니다.'),('endgenerate','생성 조건과 반복 횟수는 시뮬레이션 전에 확정됩니다.'),('`endif','이 연산은 앞에 지정한 컴파일 정의가 선택될 때만 포함됩니다.'),('always_ff','한 상태를 여러 절차에서 갱신하지 않도록 순차 논리임을 표시합니다. 에지와 리셋 극성을 함께 확인하세요.'),('always_comb','입력과 현재 상태가 바뀌면 다시 계산합니다. 모든 분기에서 출력에 값을 주는지 확인합니다.'),('initial begin','다른 initial 블록과 같은 시각에 시작합니다. 실행 순서를 가정하지 말고 리셋이나 에지로 맞춥니다.')]
            for pref,meaning in stack:
                if code.startswith(pref):hint=meaning;break
            if not hint and code in ['end','end;','end else begin','else begin','begin','end else','end :','}',');','); end',')',') {','};','},','}, {']:
                hint='앞 조건이 성립하지 않은 경로입니다. 리셋과 정상 동작의 우선순위를 구별합니다.' if 'else' in code else '괄호 안의 연결을 마칩니다. 포트와 인자의 폭을 선언부와 대조합니다.' if ')' in code else '현재 구문 블록의 범위를 표시합니다. 인접한 조건에 속한 대입문을 구별하세요.'
            if not hint:generated.append(f'{i} {code[:96]}')
        lst.append([s,hint])
    if generated: missing.append((f,len(generated)))
    out[f]=lst
print('files',len(out),'lines',sum(map(len,out.values())),'unexplained',sum(x[1] for x in missing))
print('missing',missing)
if missing: raise SystemExit("Add explanations before publishing the source reader")
page=Path("web/source.html").read_text(encoding="utf8")
payload=json.dumps(out,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
Path("source.html").write_bytes(page.replace("/*SOURCE*/",payload).encode())
