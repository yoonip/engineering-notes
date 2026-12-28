# 31. CPU Cache·TLB 심화: 주소 분해, LRU 모델, 실제 메모리 지연 측정

[목차](README.md) · [LRU 모델](cache_lru_model.mjs) · [모델 JSON](cache_lru_model_result.json) · [native C](host_cache_lab.c) · [측정 CSV](host_cache_result.csv)

## 1. Cache는 무엇을 저장하는가

Cache는 최근 또는 가까운 주소의 데이터/명령 일부를 line 단위로 보관하는 구현 구조이다. ISA는 cache-maintenance instructions 및 memory attributes의 의미를 정의할 수 있지만, cache의 정확한 capacity, replacement policy, line fill latency 및 hierarchy는 제품별 구현 사항이다.

![Address fields](figures/56-cache-address-fields.svg)

가상 교육용 32 KiB, 4-way, 64-byte line, 128 sets. C=sets×ways×line bytes. line offset=log2(64)=6 bits, set index=log2(128)=7 bits. Direct mapping에서는 각 block에 하나의 가능한 way가 있고, set associative에서는 여러 way 중 하나에 들어갈 수 있다. Tag는 동일 set에서 서로 다른 block을 구별한다.

| 예시 | Sets | Ways | Line | Capacity |
|---|---:|---:|---:|---:|
| direct | 128 | 1 | 64 B | 8 KiB |
| 4-way | 128 | 4 | 64 B | 32 KiB |
| 8-way | 128 | 8 | 64 B | 64 KiB |

Power-of-two geometry에 대한 예시이며 모든 실제 cache의 indexing/hash가 단순 bit extraction이라는 뜻은 아니다. VIPT/PIPT/VIVT, multiple slices, bank, pseudo-LRU 또는 다른 policy 등은 해당 core를 확인한다. Dirty/write-back, write-through, allocation policy와 inclusion도 구현 및 memory type에 따라 다르다.

## 2. Compulsory, capacity, conflict misses

| Miss 유형 | 직관적인 원인 |
|---|---|
| compulsory | 아직 접근하지 않았거나 처음 불러오는 line |
| capacity | 필요한 working set이 cache가 담을 수 있는 범위를 초과 |
| conflict | 전체 capacity가 남더라도 특정 set에 동시에 담을 line 수 초과 |
| coherence-related | 공유 데이터의 상태 변경 등 추가 원인 |

이 분류는 진단의 출발점이다. 실제 PMU의 miss event가 위 유형을 직접 나눠 제공한다는 보장은 없다.

![Conflict example](figures/57-cache-conflict.svg)

실행한 toy cache는 4 sets, 16 B line. 0x00과 0x40은 block 0과 4이며 같은 set에 map된다. 8번 번갈아 접근하면 direct mapped에서는 모두 miss, two-way에서는 첫 2번 이후 6회 hit. 교육용 LRU는 MRU→LRU list와 access timestamp를 사용하는 별도 구현으로 비교했다.

| 검증 항목 | 관측 |
|---|---:|
| sets 1/2/4/8/16 × ways 1/2/4/8 | 20 configurations |
| 각 configuration | 2048 accesses |
| hit/miss 비교 | 40960 PASS |
| conflict example direct mapped | 0 hits / 8 |
| conflict example two-way | 6 hits / 8 |

PRNG로 생성한 8192-byte 주소 범위 trace를 두 구현에 입력했다. 이는 finite cache model 비교이며 실제 microarchitecture replacement policy의 인증이 아니다. Model에서 load/store data, dirty state, coherence 및 timing은 구현하지 않았다.

## 3. TLB와 data cache 구분

![Translation vs cache](figures/59-tlb-cache-relationship.svg)

TLB는 address translation과 관련된 정보를, data cache는 memory data를 저장한다. TLB miss는 page walk를 일으킬 수 있으며 page walk 자체도 memory accesses/cache effects를 수반할 수 있다. ASID/PCID 및 global mappings의 정의는 architecture별로 다르다. Mapping 변경 뒤 TLB synchronization은 OS/ISA가 관리하며 일반 data-cache invalidate와 같은 동작이 아니다.

## 4. 실제 dependent pointer chasing

C array에서 next index를 읽고, 그 index를 다음 접근 주소로 사용한다. 배열 내 모든 index를 고정 seed shuffle로 순환하는 하나의 linked ring에 연결한다. 현재 load의 결과가 다음 load address에 필요하기 때문에 independent stream bandwidth 시험과 다르다. 모든 메모리는 이 process가 할당한 정상 일반 메모리이다. Cache flush, shared-address probing, 다른 process의 timing 분석은 수행하지 않는다.

~~~c
for (unsigned i=0;i<STEPS;i++) p=link[p];
~~~

Warm-up으로 한 번 ring을 순회했다. 그 뒤 각 working set에서 1,000,000 dependent loads를 5회 시간 측정했다. 마지막 값을 volatile sink에 남겨 루프가 제거되지 않도록 한다. Array 생성/초기화 시간은 측정 구간에서 제외했다. Modulo 기반 shuffle의 분포는 완전한 uniform PRNG를 보장하지 않으며, benchmark 자체의 대역폭 및 cache/TLB 경계 판정에는 추가 통제가 필요하다.

## 5. 실제 host 측정

![Observed dependent access cost](figures/58-cache-host-measurement.svg)

| Working set | Min ns/step | Median ns/step | Max ns/step |
|---|---:|---:|---:|
| 4 KiB | 2.274 | 7.459 | 7.992 |
| 16 KiB | 4.636 | 5.500 | 10.870 |
| 64 KiB | 4.167 | 9.075 | 18.831 |
| 256 KiB | 9.558 | 12.227 | 14.357 |
| 1 MiB | 26.712 | 30.723 | 34.476 |
| 4 MiB | 53.726 | 70.072 | 101.713 |
| 16 MiB | 169.745 | 221.278 | 266.461 |

총 7개 working set×5회×1,000,000 steps=35,000,000 timed steps. 이 결과는 x86-64 host에서 CLOCK_MONOTONIC을 사용한 wall-clock 평균 ns/step의 5회 중 중앙값과 최소/최대이다. 각 load의 독립 latency distribution이나 PMU event가 아니다. 4 KiB보다 16 KiB의 median이 낮아지는 등 작은 구간에서 noise가 있으며 CPU affinity/frequency, NUMA, VM scheduling, prefetch, cache/TLB 상태를 통제하지 않았다. 그래프의 변화점을 특정 cache capacity라고 단정하지 않는다.

## 6. 어떤 수치가 필요한가

- dependent latency: serialized data-dependency chain의 시간.
- bandwidth: 독립 streaming traffic의 bytes/time.
- cache miss: 해당 PMU event 정의를 확인한 count.
- TLB/page walk: architecture-specific event가 지원되면 별도 측정.
- cycle: clock domain 및 DVFS 조건을 기록한 hardware counter.

실측이 없는 architecture에는 이 host 결과를 대입하지 않는다. 보드에서 동일 C 코드를 native build할 경우 RAM 용량과 OS에 맞게 working set을 줄이고 실제 CPU/cache geometry를 별도 확인한다.

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined host_cache_lab.c -o host_cache_lab
./host_cache_lab
node cache_lru_model.mjs
~~~

Host C는 실제 실행했으며 JS LRU 모델도 이번 JS 실행 환경에서 실행했다. Node 명령의 별도 실행은 하지 않았다. PMU와 timing의 차이는 [32장](32-pmu-timer-performance-evidence.md)을 참조한다.
