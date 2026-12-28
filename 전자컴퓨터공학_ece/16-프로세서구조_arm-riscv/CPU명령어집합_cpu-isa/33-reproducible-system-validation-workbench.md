# 33. ISA 시스템 검증 자동화 Workbench와 증거 관리

[목차](README.md) · [실행 스크립트](run_isa_system_labs.sh) · [실제 runner 상태](system_runner_status.txt)

## 1. 목표

![Evidence pipeline](figures/61-validation-evidence-pipeline.svg)

이 장은 27~32장의 native user-space 시험과 assembly-only examples를 새 output directory에서 한 번에 재현하도록 구성하였다. 보드 연결, flash, JTAG, privileged register 쓰기, 시스템 설정 변경을 수행하지 않는다. Native Linux x86-64와 Clang cross targets를 사용한다.

| Test ID | 실제 대상 | 기대 | 이번 상태 |
|---|---|---|---|
| SYS-A64 | A64 object build | 16 instruction encodings | PASS |
| SYS-M7 | Cortex-M7 object build | 11 instruction encodings | PASS |
| SYS-RV | RV64 object build | 13 instruction encodings | PASS |
| SYN-EXC | JS synthetic syndrome decoder | 25 field comparisons | PASS |
| SYN-VM | JS synthetic Sv39 walker | 6153 comparisons | PASS |
| SYN-CACHE | JS toy LRU model | 40960 comparisons | PASS |
| HOST-VM | Linux owned mapping | 7 groups | PASS |
| HOST-CACHE | native dependent accesses | measured elapsed/step | MEASURED |
| HOST-TIMER | native loop | elapsed time + signature | MEASURED |
| HOST-PMU | own-process event | hardware instruction count | BLOCKED |
| PHY-ARM / PHY-RV | physical SoC | native target execution | NOT_RUN |

PASS는 명시된 requirement와 tested conditions에서 expectation이 만족되었다는 뜻이다. MEASURED는 수치가 수집되었음을 뜻하며 성능 목표 통과는 아니다. BLOCKED는 환경/도구 제약으로 target evidence가 확보되지 않았다는 뜻이다. NOT_RUN은 실험을 수행하지 않았다. JS synthetic models는 별도 실행하였고 이 Bash runner에는 포함하지 않는다.

## 2. 실제 실행 및 재현 방법

Linux/WSL에 GCC, Clang(LLVM backend Arm/AArch64/RISC-V 포함), llvm-objdump, readelf, GNU coreutils가 설치된 경우 ISA directory에서 다음을 실행한다.

~~~bash
bash run_isa_system_labs.sh run-001
(cd run-001 && sha256sum -c output_sha256.txt)
~~~

Output directory는 새 경로여야 한다. 기존 directory는 재사용하지 않아 이전 결과를 덮어쓰지 않는다. Native C labs는 각 timeout 30초를 적용하고 자동 재시도하지 않는다. Cross objects는 실행하지 않는다. 실패 시 스크립트가 중단되므로 남아 있는 로그와 exit code를 확인한다.

실제로 별도 rerun을 수행한 결과:

~~~text
VM=PASS
CACHE=MEASURED
TIMER=MEASURED
PMU=BLOCKED
CROSS_ASSEMBLY=PASS
PHYSICAL_TARGET=NOT_RUN
~~~

이 실행에서 output_sha256.txt의 파일들을 sha256sum -c로 확인했고 모두 일치했다. 여기 수록된 host_cache_result.csv와 host_pmu_result.txt는 최초 실행 기록이다. Runner 재실행은 별도의 결과로 취급하며 timing 값은 동일해야 하는 assertion이 아니다.

## 3. 산출물 구조

| 파일 | 내용 |
|---|---|
| toolchain.txt | host architecture 및 tool version |
| input_sha256.txt | source 파일 해시 |
| host_vm_lab.log | 페이지 permission 검사 결과 |
| host_cache_lab.log | working-set별 measured timing CSV |
| host_pmu_lab.log | timer 결과, PMU count 또는 BLOCKED |
| a64_sysreg_read.o/.dis/.elf-header | A64 cross assembly evidence |
| rv_csr_read.o/.dis/.elf-header | RV64 cross assembly evidence |
| m7_sysreg_read.o/.dis/.elf-header | M7 cross assembly evidence |
| status.txt | 구분된 evidence status |
| output_sha256.txt | 산출물 무결성 검사 manifest |

Source와 output hash는 해당 byte contents를 식별한다. Hash equality가 ISA semantics 또는 실리콘의 정확성을 증명하는 것은 아니다. 예상 출력, 사양 version, test 조건, 실제 binary evidence를 별도로 확인한다.

## 4. 독립 검증 모델 실행

Node.js가 설치된 환경에서 다음 소스를 실행할 수 있다.

~~~bash
node exception_decode_model.mjs
node sv39_walk_model.mjs
node cache_lru_model.mjs
~~~

이 모델들은 현재 작성 과정의 JS 실행 환경에서 직접 검사를 수행했다. 각 Node process를 container에서 별도 실행한 것은 아니다. Node 실행 결과의 JSON을 제공된 baseline과 비교해 재현성을 확인할 수 있다.

## 5. 실제 보드로 넘길 때의 work items

| 대상 | 필요한 별도 준비 | 이 작업의 한계 |
|---|---|---|
| STM32F767ZI | exact board revision, startup, linker, supported debugger, RAM and exception handling | M7 assembly만 확인 |
| AX7015B | Cortex-A9 A32/T32, OS or bare-metal BSP, PS/PL map, device driver | A64는 해당 CPU의 실행 ISA 아님 |
| Raspberry Pi 4 | current OS bitness, AArch64/AArch32 executable, native user-space permission | native Arm 미실행 |
| RISC-V target | implemented ISA/privilege modes, emulator/board memory map, reference suite | synthetic model + cross assembly만 확인 |

Physical test의 실행 전에는 실제 target에 맞는 source/ELF/linker와 안전한 메모리 영역을 확인한다. 동일한 툴체인이라도 target binary와 memory map을 혼용하지 않는다.

## 6. 검증 엔지니어의 제출 기준

~~~mermaid
flowchart TD
 A["Requirement + version"] --> B["Test case + preconditions"]
 B --> C["Build + binary identity"]
 C --> D["Execution or measured observation"]
 D --> E["Compare against oracle / classify status"]
 E --> F["Preserve first failure and logs"]
 F --> G["Review and regression"]
~~~

면접에서 설명할 때에는 "시스템 레지스터 명령을 조립해 인코딩을 확인했고, Linux host에서는 page access protection 및 timing을 실행했으며, PMU는 지원되지 않아 blocked로 분리했다. 다음 단계는 독립 reference와 target-specific physical test다"라고 사실에 맞게 범위를 표현할 수 있다. 실행하지 않은 보드나 privileged instruction을 PASS로 바꾸지 않는다.
