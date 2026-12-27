# Field Diagnostics Lab | 현장 실패 분석 도구 실습실

[Master Lab](../README.md) · [기존 실무 도구 실습실](../../README.md)

이 과정은 장비 이름을 외우기보다 실제 검증 엔지니어가 수집된 증거를 읽고, 실패 위치를 찾고, 판정기를 검증하고, 결과를 다른 팀에 전달하는 방법을 다룬다. 기존 Master Lab의 레지스터·DMA 모델과 AXI·전력·지연 분석에 PCIe 설정/패킷 분석, 부팅 checkpoint, register snapshot, 거래별 완료 추적, 파일 비교, 요구사항 coverage를 추가한다.

모든 프로그램은 오프라인 캡처/일반 파일용이다. 실물 장비를 접근하는 도구 또는 전체 PCIe compliance checker가 아니다. 예제는 합성 데이터이며 실제 보드의 새로운 시험 결과가 아니다. 장비 연결 및 destructive 시험은 본 과정에서 실행하지 않았다.

## 학습 순서

| 문서 | 실무에서 해결할 문제 |
| --- | --- |
| [01. PCIe 설정 공간과 TLP](01-pcie-capture.md) | 장치 ID, capability list, negotiated link, 3DW/4DW memory request, boundary |
| [02. UART·부팅·레지스터 디버깅](02-boot-register-debug.md) | boot handoff 위치, GDB/OpenOCD, reset/clock, 명세 mask, CMSIS-SVD |
| [03. DMA 데이터와 시험 커버리지](03-dma-data-coverage.md) | 정확한 byte 비교, first mismatch, short/long, completion, deadline, plan 누락 |
| [04. 실제 도구 조합 및 실습 레시피](04-tool-recipes.md) | readelf, objdump, nm, cmp, sha256sum, GDB, ftrace, Vivado, Wireshark |
| [05. 실행 검증 기록](05-verified-results.md) | 59단계 호스트 시험, 35개 Python 단위 시험, 6개 CLI 분석, 136개 해시 |
| [실행 소스와 입력 생성기](#바로-실행) | Python 및 POSIX C |

## 바로 실행

GCC, Clang, Python 3 및 POSIX/Linux 환경이 필요하다. 기존 repo를 이미 가지고 있다면 최신 revision을 안전하게 확인하고 해당 디렉토리로 이동한다. Windows에서는 WSL/Linux SSH 호스트를 사용한다. 의존성 설치는 배포판 문서에 따라 별도로 진행한다. 이 스크립트가 설치, 다운로드, JTAG, PCIe, flash, reset, 전압을 자동 실행하지 않는다.

~~~bash
git clone --depth 1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab/field-diagnostics
python3 run_all.py run-001
python3 make_examples.py demo-001
python3 diagnostics.py pci demo-001/pci.bin
python3 diagnostics.py tlp demo-001/tlp.json
python3 diagnostics.py boot demo-001/boot.json
python3 diagnostics.py registers demo-001/registers.json
python3 diagnostics.py coverage demo-001/coverage.json
python3 diagnostics.py dma demo-001/dma.json
~~~

run-001과 demo-001은 아직 존재하지 않는 새 출력 폴더여야 한다. 재실행은 새 run ID를 사용한다. 실제 캡처 파일을 사용하는 경우 적절한 권한과 출처, capture format, 타임스탬프 기준, 명세 revision을 확인한다. 일반 파일로 복사한 고정된 evidence만 입력한다. /dev 장치 노드 또는 실시간 sysfs/MMIO 파일을 입력으로 사용하지 않는다.

| 소스 | 하는 일 |
| --- | --- |
| [diagnostics.py](diagnostics.py) | 여섯 가지 오프라인 분석 모드 |
| [file_compare.c](file_compare.c) | POSIX C streaming binary comparator, 첫 불일치와 길이 차이 |
| [test_diagnostics.py](test_diagnostics.py) | Python 35개 단위 테스트 |
| [run_all.py](run_all.py) | GCC/Clang -O0/-O2/-O3 및 Clang sanitizer, 결과 JSON, 로그, SHA256 |
| [make_examples.py](make_examples.py) | 여섯 개 합성 입력을 로컬 생성 |

~~~mermaid
flowchart LR
  P["Plan / specification"] --> C["Capture: UART, PCIe, register, DMA"]
  C --> N["Normalize + preserve raw evidence"]
  N --> A["Python diagnostics / C binary compare"]
  A --> V["Expected vs observed"]
  V --> B["First failure / coverage / bug report"]
  B --> R["Controlled A/B and regression"]
~~~

분석 명령의 exit code 0은 입력을 분석하는 데 성공했다는 뜻이다. 제품 시험 PASS를 의미하지 않는다. Python 출력의 result.status를 확인한다. PCI/TLP는 구조의 일부 관측값을 보고하고 제품 verdict를 내리지 않는다. C 비교기는 0=동일, 1=불일치, 2=도구/입력 오류이다. 오류를 일부러 주입한 시험에서 올바르게 FAIL을 검출했다면 검사기 시험은 PASS로 기록할 수 있다.

## 이번 실행에서 확인한 범위

2026-12-27 x86-64 Linux 컨테이너에서 GCC 14.2.0, Clang 17.0.0, Python 3.13.5로 실행했다. 전체 배치 59/59 PASS, 그 안의 Python 단위 테스트 35/35 PASS, 결과 파일 해시 136/136 일치, 여섯 CLI 예제 분석 성공. 다섯 소스의 Git blob ID와 실제 테스트 파일을 대조했다.

전문 계측기, JTAG, 실제 PCIe config/TLP capture, DMA, UART 실물, 실제 register readback, 물리 장치의 compliance 및 성능 시험은 NOT_RUN이다. 코드의 정확성도 여기서 실행한 입력 범위에 한정된다. 명세의 모든 예외, JSON schema 전체, capture loss 및 hardware event ownership을 검증하는 상용 분석기를 대체하지 않는다.
