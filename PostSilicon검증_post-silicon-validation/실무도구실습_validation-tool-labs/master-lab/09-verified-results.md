# 09. 실행 검증 기록 — 2026-12-26

[목차](README.md)

## 1. 실제 실행한 환경과 범위

- x86-64 Linux 컨테이너
- GCC (Debian 14.2.0-19) 14.2.0
- Clang 17.0.0
- Python 3.13.5
- 실제 물리 장치 및 상용 계측기 미연결. GCC, Clang, Python은 설치 확인 후 실제 실행했다.
- Icarus, Verilator, QEMU, Arm cross compiler, OpenOCD, GDB는 이번 실행 환경의 PATH에서 찾을 수 없었다. 해당 도구의 실물/가상 실행을 수행했다고 주장하지 않는다.

## 2. 전체 host batch

실행 명령: python3 run_all.py verified-run

| 단계 | 실제 결과 |
| --- | --- |
| GCC 및 Clang 버전 확인 | 2/2 PASS |
| GCC O0/O2/O3 빌드 | 3/3 PASS |
| GCC O0/O2/O3 실행 | 3/3 PASS |
| Clang O0/O2/O3 빌드 | 3/3 PASS |
| Clang O0/O2/O3 실행 | 3/3 PASS |
| Clang ASan/UBSan 빌드/실행 | 2/2 PASS |
| Python 단위 테스트 suite | 1/1 PASS (내부 16 tests) |
| 전체 batch 단계 | 17/17 PASS |
| 생성된 report manifest 파일 해시 재확인 | 46/46 일치 |

실제 출력 요약:

~~~text
{"status": "PASS", "cases": 17, "output": "/mnt/data/validation-master-lab/verified-run"}
report PASS 17
manifest 46 46
gcc-O0-execute: HOST_MODEL checks=826 failures=0
gcc-O2-execute: HOST_MODEL checks=826 failures=0
gcc-O3-execute: HOST_MODEL checks=826 failures=0
clang-O0-execute: HOST_MODEL checks=826 failures=0
clang-O2-execute: HOST_MODEL checks=826 failures=0
clang-O3-execute: HOST_MODEL checks=826 failures=0
san-execute: HOST_MODEL checks=826 failures=0
Ran 16 tests in 0.001s
OK
~~~

위 출력은 실제 생성된 결과에서 추출한 요약이며 전체 raw stdout/stderr 파일을 repo에 올린 것은 아니다. 동일 코드/fixture로 재실행하면 새 환경의 report와 raw logs를 생성할 수 있다. 826개 검사는 각 구성에서 같은 assertion/case를 반복 실행한 것이므로 826×7을 고유한 기능 커버리지로 계산하지 않는다. sanitizer도 지원 검출 범위에 한정된다.

Python suite 16개: latency 정상·all failed·잘못된 입력, power 정상·잘못된 timestamp·nonfinite, AXI 정상·data 변화·VALID drop·reset·gap·trailing stall, shmoo mixed·bad status, counter wrap/reset, BER.

## 3. 실제 CLI fixture 분석 결과

합성 데이터(실측 아님)를 분석한 결과이다.

| 파일 | 관측 결과 |
| --- | --- |
| examples/latency.csv | total=6, ok=4, TIMEOUT=1, ERROR=1, p50=12 us, p95/p99=100 us, mean=34.25 us |
| examples/power.csv | samples=3, duration=2 s, energy=8 J, mean=4 W, max sample=6 W |
| examples/axi.csv | samples=5, handshakes=2, violation at cycle 4, trailing stall unresolved=false |
| examples/shmoo.csv | 100 MHz=FAIL; 110 MHz=INCOMPLETE; 120 MHz=PASS (합성 point) |

위 fixture는 분석기 test input이다. 실제 보드의 전압·온도·주파수 설정 또는 합격 결과로 사용하지 않는다.

## 4. 원본 파일 SHA256

| 파일 | SHA256 |
| --- | --- |
| host_models.c | e42f82f516abf5cc48e93e43edb0517816b22961a88c655eae6de1a27e82dca4 |
| evidence.py | eb115c24883619b7bb975e92248814d593b5a1c215853c620fcded9a1c8fe9a0 |
| test_evidence.py | 0fc417910d35214372a8c5283832522f3c0242d1e704eb7a690ee6b6a1530056 |
| run_all.py | dd18a4fd43c2f3eddb89bcfc65c9434d463b14fdce4e2d0cddad1d965fc294cc |
| examples/axi.csv | 3da66103d58a8fffe7b8f83d076cab65ac8b90a013d8b4ade796761a78129d44 |
| examples/latency.csv | bf10d1a55c7a7606cc9d6a74795966b9a3b641e27a0292bc43ee3afa4801930b |
| examples/power.csv | 22eb7436b0e1f74b100655d445aba5d98f01ee047d499231553fe9a316eca2a4 |
| examples/shmoo.csv | a90af4802c0dde4faedf84168080742e12489a83a1a4be482032fa7bb81fe598 |

Git blob SHA도 로컬 git hash-object 결과와 생성한 repository blob의 8개가 일치했다. Git blob SHA와 파일 SHA256은 다른 식별자이다.

## 5. 남은 실제 장비 검증

| 분야 | 상태 | 필요한 조건 |
| --- | --- | --- |
| ARM cross build / OpenOCD/GDB target | NOT_RUN | 해당 toolchain, board cfg, probe, firmware |
| QEMU/Renode/RTL simulation | NOT_RUN | emulator/simulator, model 및 testbench |
| PCIe/DMA/ILA/IBERT | NOT_RUN | 물리 host+board, bitstream/driver, target map |
| Scope/BERT/VNA/SCPI/power | NOT_RUN | 계측기, calibration, 승인된 configuration |
| GPU/NPU/ATE/SLT/FA | NOT_RUN | 해당 실제 silicon/test environment |
| GitHub Actions/HIL deployment | NOT_RUN | 승인된 runner, workflow 및 access policy |

제공한 교육용 command/code fragment 모두를 각 target에서 테스트한 것은 아니다. 공식 문서 링크와 도구 목록은 실무 적용을 돕는 진입점이며 모든 제품/버전/라이선스의 전수 검증을 의미하지 않는다. 안전한 실제 장비 검증은 해당 hardware specification, image version, physical access 및 승인된 시험 조건을 확보한 뒤 진행한다.
