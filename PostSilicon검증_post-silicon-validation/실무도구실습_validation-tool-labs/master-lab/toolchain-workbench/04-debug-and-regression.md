# 04. 바이너리 분석, GDB/OpenOCD 연결 계획, 회귀와 인계

[목차](README.md)

| 질문 | 명령 | 해석 |
| --- | --- | --- |
| 잘못된 CPU용 파일인가? | readelf -h image.elf | class/machine/type/entry |
| 어느 영역을 load하는가? | readelf -l image.elf | LOAD segments, address, file/memory size |
| section 배치는? | readelf -S image.elf | .text/.data/.bss 및 debug section |
| 어떤 symbol을 링크했나? | nm -n image.elf | 주소순 symbol |
| 어떤 instruction인가? | objdump -d 또는 llvm-objdump -dr | code generation, relocation |
| 크기가 증가했나? | size image.elf | section별 크기 (전체 RAM/stack 사용량과 다름) |
| crash PC의 소스 위치는? | addr2line -f -e image.elf ADDR | 정확한 ELF/debug info/load base |
| 실제 CPU 상태는? | GDB + target debug server | 승인된 target의 PC, SP, register, backtrace |

## 실제 addr2line

이번 배치는 nm 출력에서 queue_push의 symbol 주소를 찾은 후 addr2line을 실행했다. 실제 결과는 queue_push, queue_test.c:32였다.

~~~bash
nm -n manual-gcc/queue_test
# 아래 주소 표기를 실제 link-time symbol address로 치환
addr2line -f -e manual-gcc/queue_test 0xADDRESS
~~~

PIE 또는 shared object가 runtime에서 relocate되면 PC를 그대로 link-time address로 해석할 수 없다. load base와 module mapping을 확인한다. strip, inline, optimized function, source changes 때문에 출력이 달라진다.

## GDB와 실제 target 연결 준비

GDB 설치와 target architecture 지원을 확인한다. 호스트 executable은 일반 process를 디버깅하고, 실제 Cortex-M 또는 SoC는 보드에 맞는 OpenOCD/XSDB/J-Link 등의 server와 probe가 필요하다.

~~~bash
gdb -q ./manual-gcc/queue_test
~~~

~~~gdb
set args unit
break queue_push
run
info locals
bt
disassemble
continue
~~~

이것은 host debug 예시이고 이번 환경에는 GDB가 없어 실행하지 않았다. 실제 target의 ELF는 부팅 이미지와 정확히 일치해야 한다. synthetic.elf를 보드에 load하거나 flash하지 않는다. OpenOCD target cfg/adapter cfg, 전압 기준, pinout, debug authorization, reset 정책은 실제 사양으로 정한다. attach/halt도 실시간 동작, IRQ, watchdog에 영향을 줄 수 있다.

~~~mermaid
flowchart LR
  S["Exact ELF / map / source revision"] --> G["GDB"]
  G --> O["OpenOCD or vendor server"]
  O --> P["Supported JTAG/SWD probe"]
  P --> T["Authorized target"]
  T --> R["PC / registers / trace"]
  R --> C["Compare with symbols + logs"]
~~~

## 자동 실행 결과 구조

~~~text
run-001/
  source/                  exact copies of 7 source files
  logs/                    version, stdout and stderr per command
  gcc-ninja/               build, executable, gcov JSON, JUnit
  clang-make/              build, .profraw, merged profile, JUnit
  clang-sanitize/          ASan/UBSan executable, JUnit
  cross/                   5 objects, link-only image, map, negative script
  queue-analysis.plist     static analyzer output (when generated)
  report.json              ordered steps, return codes and observations
  sha256.json              artifact hashes (manifest itself excluded)
~~~

runner는 first failure에서 중단한다. expected return code가 0이 아닌 경우는 의도된 linker negative test다. JUnit test names/status, cross object class/machine/type, vector/SP/data/bss, negative error message도 검사한다. 모든 도구의 출력을 완전한 semantic oracle로 검사하는 것은 아니다.

runner가 직접 생성한 신뢰 가능한 로컬 manifest의 재검증 예:

~~~bash
python3 - <<'PY'
import hashlib, json
from pathlib import Path
root=Path("run-001")
manifest=json.loads((root/"sha256.json").read_text())
bad=[]
for name, expected in manifest.items():
    p=root/name
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        bad.append(name)
print("mismatches:", bad)
raise SystemExit(bool(bad))
PY
~~~

외부 manifest의 경로 순회, symlink, 서명 및 provenance는 별도 확인한다. SHA256은 파일 내용 일치 검사이며 측정 정확도나 제품 신뢰성을 보장하지 않는다.

## 회귀 원인 분리

- 동일 소스, 다른 compiler: warning, sanitizer, disassembly, ABI를 비교.
- 동일 compiler, 다른 flag: optimization/UB/timing의 차이를 확인.
- 동일 compiler/flag, 다른 target: triple, ISA, endian, ABI, attributes 확인.
- 동일 object, 다른 linker script: map, section, load/exec address, ASSERT 비교.
- 동일 firmware, 다른 hardware condition: 실제 사양과 승인된 시험 절차로 clock/reset/power, link, cache/DMA, IRQ, workload 비교.

Git bisect에는 known-good commit, failing commit, deterministic test oracle이 필요하다. BLOCKED를 PASS/FAIL로 바꾸지 않는다. 이번 결과는 host software sample이고 사용자 보드의 firmware revision은 변경하지 않았다.

## 인계 자료

| 분야 | 전달물 |
| --- | --- |
| Firmware | ELF, map, target, compiler/linker command, reset checkpoint |
| Driver | kernel/driver revision, syscall/IRQ/trace, request/completion, data evidence |
| RTL/IP | design revision, bitstream hash, ILA signal/clock/trigger/capture |
| SI/PI | equipment, calibration, reference plane, waveform/BER/power, condition |
| Validation infrastructure | test IDs, expected/observed, coverage type, log, manifest |
| Failure report | 최초 실패, 가설과 반증, known-good A/B, 복구 여부, 남은 시험 |

도구 이름은 결과가 아니다. 정확한 대상, 조건, 관측값, 기준, 재현 단계가 함께 있어야 기술적인 evidence가 된다.
