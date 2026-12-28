# 24. Native Store Buffering — 유한 모델과 실제 스레드 실험의 차이

[목차](README.md) · [19장 상태 공간 모델](19-memory-model-state-enumeration.md) · [C source](sb_host_lab.c) · [실행 로그](sb_host_result.txt) · [CSV](sb_host_observed.csv)

## 1. 시험의 목표

두 worker가 각각 x=1 또는 y=1을 store한 뒤 상대 변수를 읽는다. x와 y는 C11 atomic 객체다. 일반 공유 변수의 data race를 이용하지 않는다. 같은 SB program을 세 가지 ordering으로 실행한다.

| Mode | Store | Between | Load |
|---|---|---|---|
| relaxed | relaxed | none | relaxed |
| sc_fence | relaxed | seq_cst fence | relaxed |
| seq_cst | seq_cst | none | seq_cst |

SC model에서 (0,0)은 불가능하다. 일반 memory에 대한 TSO toy model에서는 relaxed (0,0)이 가능하다. 두 방향 SC fence를 넣은 예제에서는 해당 결과를 제외한다. 실제 compiler와 target ISA mapping은 별도 검증 대상이다.

## 2. 반복 간 초기화와 관측 동기화

![Harness](figures/42-sb-harness.svg)

Main thread와 두 worker가 start/end pthread barriers를 공유한다. Main은 이전 trial의 종료 뒤에 x,y를 초기화한다. Workers는 start barrier 이후의 store/load만 시험하고 end barrier에서 결과를 전달한다. r[0], r[1]은 다른 원소이며 main은 end barrier 뒤에 읽는다. 측정 대상의 내부 ordering과 trial 관리 synchronization을 구별한다. 이 실습은 CPU affinity를 강제하지 않았다.

## 3. 실제 관측

![Native observed outcome counts](figures/41-sb-host-histogram.svg)

| Mode | (0,0) | (0,1) | (1,0) | (1,1) | Total |
|---|---:|---:|---:|---:|---:|
| relaxed | 0 | 511 | 489 | 0 | 1000 |
| sc_fence | 0 | 268 | 732 | 0 | 1000 |
| seq_cst | 0 | 519 | 481 | 0 | 1000 |

초기 50,000 trials/mode 실행은 시간 제한으로 완료되지 않았고 보존 가능한 결과가 없었다. 해당 시도는 TIMEOUT/NOT COMPLETED이다. 반복 수를 1,000으로 줄인 별도 실행은 exit 0으로 완료되었다. 이 변경을 숨기거나 150,000회 완료로 보고하지 않는다.

Relaxed (0,0)은 허용될 수 있지만 이번 host scheduling에서는 관측되지 않았다. 또한 (1,1)도 관측되지 않았다. 이는 두 worker가 충분히 겹쳐 실행되지 않았을 가능성을 포함하며, CPU core count, affinity, interleaving, actual timing을 별도로 통제하지 않았으므로 결과 빈도를 architecture 특성으로 해석할 수 없다. Fenced/SC의 0건 관측 역시 전체 memory model의 증명은 아니다.

## 4. 재현과 해석

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -pthread -fsanitize=undefined \
    sb_host_lab.c -o sb_host_lab
timeout -k 1 8 stdbuf -oL ./sb_host_lab
~~~

Host GCC 14.2.0. 로그는 실제 한 번의 완료된 실행이며 scheduling에 따라 histogram이 달라질 수 있다. UBSan은 race detector가 아니다. Test harness에는 data race가 없도록 pthread barrier와 atomic 객체를 사용했지만 ThreadSanitizer는 실행하지 않았다.

## 5. post-silicon으로 확장할 때

- 실제 target instruction bytes를 확인하고 intended ordering과 compiler mapping을 고정한다.
- CPU affinity 및 thread topology를 기록하고 지원되는 환경에서 원하는 core pair로 배치한다.
- 시간 제한, seed, trial count, initialization protocol을 고정한다.
- formal model에서 allowed outcome을 확인한 후 observed outcomes와 비교한다.
- rare allowed outcome이 나오지 않아도 금지로 판단하지 않는다.
- forbidden outcome이 관측되면 하네스와 compiler, memory type, model version을 재검토한다.

[19장 toy model](19-memory-model-state-enumeration.md) · [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html).
