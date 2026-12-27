# 05. 실행 검증 기록 — 2026-12-27

[목차](README.md) · [기계 판독 결과 요약](verified-summary.json)

## 1. 실제 환경

- Linux-6.18.64-x86_64-with-glibc2.41 컨테이너
- GCC (Debian 14.2.0-19) 14.2.0
- Clang 17.0.0
- Python 3.13.5
- 실제 보드/PCIe endpoint/serial/계측기 미연결.

~~~bash
python3 run_all.py run-001
~~~

실제 stdout:
~~~json
{"status":"PASS","counts":{"PASS":59,"FAIL":0,"BLOCKED":0},"manifest_files":136}
~~~

## 2. 실제 배치 구성

| 시험 | 결과 |
| --- | --- |
| GCC / Clang 버전 조회 | 2/2 PASS |
| GCC -O0/-O2/-O3 컴파일 | 3/3 PASS |
| Clang -O0/-O2/-O3 컴파일 | 3/3 PASS |
| Clang ASan/UBSan 컴파일 | 1/1 PASS |
| 7개 실행 구성 × 7개 comparator cases | 49/49 PASS |
| Python unittest 실행 | 1/1 PASS (내부 35/35 tests) |
| 총 배치 단계 | 59/59 PASS |
| sha256.json의 기록된 파일 재해시 | 136/136 일치 |

Python의 35개 tests는 PCI config 8, 제한 TLP 5, 부팅 marker 4, register snapshot 5, coverage 5, DMA events 8로 구성된다. subTest는 상위 test method 안에서 추가 입력을 검사한다. Python 35개를 59단계에 다시 더해 독립 제품 시험 수라고 계산하지 않는다. 49회 비교기 실행은 동일 7개 fixture case를 compiler/최적화별로 반복한 것이다.

C 비교기 7개 case: identical, boundary corruption, short, long, empty, nonexistent, directory. 경계 오류는 0-based 65535 및 65536이며 first=65535, mismatches=2로 검출했다. Clang sanitizer 실행에서 해당 검사의 실패가 보고되지 않았다. 모든 메모리 오류/모든 platform을 검증했다는 뜻이 아니다.

## 3. 별도로 실행한 6개 CLI fixture 분석

~~~bash
python3 make_examples.py demo-001
for mode in pci tlp boot registers coverage dma; do
  ext=json
  [ "$mode" = pci ] && ext=bin
  python3 diagnostics.py "$mode" "demo-001/$mode.$ext" > "demo-001/$mode.result.json" || exit 1
done
~~~

| 분석 | 실제 관측 요약 (합성 데이터 입력) |
| --- | --- |
| pci | vendor=0x10ee/device=0x7022, cap speed code 2/max x2, negotiated 2.5GT/s x1 |
| tlp | MWr, 4DW header, length 2DW, address 0x100002000, payload 2DW |
| boot | FAIL, FSBL/UBOOT, first_error=handoff failed at 1000us, KERNEL/USERSPACE missing |
| registers | FAIL, STATUS diff=0x2, FIFO SKIP |
| coverage | INCOMPLETE, 1 executed/pass of 3, DMA BLOCKED, IRQ MISSING |
| dma | B PASS 4us, A FAIL 12us, SHORT_OR_LONG/DATA_MISMATCH/DEADLINE |

여섯 명령 모두 분석 exit 0으로 정상 완료했다. FAIL 및 INCOMPLETE 결과는 의도적으로 생성된 예제 오류를 제대로 분석한 것이다. 제품 실리콘의 실측값이 아니다.

## 4. 독립 표준 도구 실행 결과

| 명령 | 관측 |
| --- | --- |
| readelf -h run-001/gcc-O2 | ELF64, DYN (PIE), X86-64 |
| objdump -d run-001/gcc-O2 | disassembly 파일 생성 성공 |
| nm run-001/gcc-O2 | main symbol 0x1120 |
| size run-001/gcc-O2 | text 3246, data 648, bss 16, total 3910 bytes |
| file run-001/gcc-O2 | ELF64 LSB PIE, x86-64, dynamically linked, debug_info, not stripped |
| cmp golden.bin same.bin | exit 0 |
| cmp golden.bin bad.bin | differ: char 65536, line 257; exit 1 |
| sha256sum golden.bin / same.bin | 91f86bc16210e6eab1715b5e77465cc1a906243e758bcecb884060dbe9a26fe3 |
| sha256sum bad.bin | 84c7a38752265a680c7e2502b0f6cbe3f1b320e3c334e11a257cb11419c99476 |

ELF size 및 symbol 값은 이 환경의 결과이며 다른 toolchain/build flags에서는 달라질 수 있다.

## 5. 실제 실행 원본 SHA256 및 Git blob ID

| 파일 | SHA256 | Git blob ID |
| --- | --- | --- |
| diagnostics.py | 80c3abe34964b0d6d24fb3b6824c565bddbb7606c710f39e070566325ff17b16 | d0dac5cd6a584143f8a8e491842b379dd677d418 |
| test_diagnostics.py | 7b27b136704283e9131308ae7230108b39a4bc66df48873b0e4758e25c9d2172 | aee494ce4a23b13da7808fb96c99b1d6bac10acc |
| file_compare.c | 46541d30179e8f7af143170a2a8f64271a8b52fcc0417a1bf64530cf8f71ba80 | 659222a2e628a58970118d2b77c98e52e9d42246 |
| run_all.py | 1311a8dacc4b3aa3c84deb90c6fb578938e13863bcc60925aa0d266db9f7924f | 9b3f8163fe45bc921818bb8683a6cb26fbe35132 |
| make_examples.py | 0ef2db5235ad379b41c9840544057cf9fa1038b80b652ee95f36bd4c3c27f0d9 | db7822047ce738f1ede9697282464fe57b732176 |

실행 환경 report.json SHA256: 37f366fa991313fc7b638b52319ae13a0247b6f5ce1f43698ec293e2c87e1472.

sha256.json SHA256: 21dfd9d6a46868ec3005c178d730f870ae496512499972ef61c7574867766118.

이 두 해시는 실행 환경의 전체 raw report/manifest에 대한 기록이다. raw 파일 전체와 build binary를 repo에 업로드하지 않았다. 요약과 동일 소스로 재실행하면 해당 환경의 JSON, stdout/stderr, binary 및 manifest를 생성한다. Git blob ID와 SHA256은 다른 식별자다.

## 6. 미실행 및 구현 한계

- 실물 UART/JTAG, PCIe configuration capture, protocol analyzer raw TLP, 실제 DMA/completion/IRQ, hardware register snapshots, ILA/IBERT 및 전력 계측: NOT_RUN.
- GDB/OpenOCD/QEMU/iverilog는 작성 환경의 PATH에서 확인되지 않았다. 설치하거나 실행하지 않았다.
- PCI decoder는 Type 0/1 conventional header와 제한된 capability list/link register만 읽는다. TLP는 제한된 non-FLIT memory request만 지원한다. FLIT, prefixes, extended tags, TPH, completion, 모든 BE/attribute 규칙 등은 제외한다.
- 부팅/DMA parser는 정규화 event를 전제로 하며 capture completeness/clock sync를 자동 증명하지 않는다. coverage는 한 결과 집합을 하나의 계획에 대응시키는 모델이다.
- C 비교기는 immutable 일반 파일용이다. 실시간 DMA adapter, 파일 변경 탐지, 모든 OS/특수 장치 안전성을 검증하지 않았다.
- 추가 문서 명령, 상용 장비, 외부 링크의 적용 및 버전별 실행은 전수 검증하지 않았다.
