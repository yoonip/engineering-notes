# 캐시 미스와 미해결 요청 | Cache Misses and MSHRs

[메모리와 저장장치](../README.md) · [메모리 지역성과 캐시](메모리지역성과캐시_locality-cache-amat.md) · [English](#english)

같은 수의 캐시 라인을 읽어 와도 요청이 끝나는 시각은 크게 달라질 수 있습니다. 예를 들어 프레임의 두 배열을 독립적으로 읽는 코드에서 한 배열의 데이터가 캐시에 없더라도, 다른 배열의 데이터가 이미 캐시에 있다면 그 읽기는 먼저 끝낼 수 있습니다. 캐시가 미스 하나를 처리하는 동안 다른 요청을 받을 수 있는지, 이미 가져오는 중인 라인에 대한 요청을 함께 처리하는지가 이 차이를 만듭니다.

## 아직 도착하지 않은 라인을 기억합니다

CPU는 필요한 바이트의 주소를 보냅니다. 캐시는 그 주소가 속한 라인이 이미 들어 있는지 확인합니다. 있으면 히트(hit), 없으면 미스(miss)입니다. 예를 들어 64바이트 라인에서 `0x1000`과 `0x1008`은 모두 `0x1000`부터 시작하는 라인에 있습니다. 아래 계층에서 그 라인을 가져오는 일은 한 번 시작하고, 다 받아 온 뒤에는 두 요청에 서로 다른 바이트를 돌려줄 수 있습니다.

MSHR(Miss Status Holding Register)은 이런 미해결 미스를 추적하는 엔트리입니다. 실습에서는 라인 주소를 키로 하여 응답 예정 시각, 기다리는 요청의 식별자와 주소를 보관합니다. 필요한 라인이 도착하면 이를 캐시에 채우고(fill), 각 요청이 기다린 바이트를 응답한 뒤 엔트리를 비웁니다. Kroft는 동시에 처리할 미스마다 미해결 요청 정보를 보관하고, 하위 메모리에서 이동 중인 데이터에 대한 후속 요청을 비교하는 구성을 설명했습니다. [David Kroft, Lockup-Free Instruction Fetch/Prefetch Cache Organization, 1981, Organization](https://people.eecs.berkeley.edu/~kubitron/courses/cs252-F00/handouts/papers/p195-kroft.pdf#page=1)

| 캐시 동작 | 새 요청에 일어나는 일 |
| --- | --- |
| 블로킹 캐시 | 미스의 라인이 올 때까지 뒤의 조회를 받지 않는 구성을 가정합니다. 이미 들어 있는 라인을 읽는 요청도 기다립니다. |
| 미스 중 히트 처리(hit under miss) | 다른 라인을 가져오는 중에도 캐시에 들어 있는 라인을 읽을 수 있습니다. |
| 미스 중 추가 미스 처리(miss under miss) | 빈 엔트리가 있으면 다른 라인을 가져오는 요청을 추가할 수 있습니다. |
| 동일 라인 미스 결합 | 가져오는 중인 라인에 대한 조회를 기존 엔트리의 대기 목록에 붙입니다. 서로 다른 바이트를 요청해도 하위 요청은 한 번이면 됩니다. |
| 저장 공간이 가득 찬 경우 | 새 라인에 쓸 엔트리가 없거나, 기존 엔트리에 새 요청을 붙일 자리가 없어 기다립니다. 두 가득 참은 구분합니다. |

gem5의 classic 캐시는 비블로킹 구조에 MSHR와 쓰기 버퍼를 둡니다. 같은 라인의 대기 요청은 한 미스 처리에 모을 수 있습니다. gem5의 동작 설명에서는 엔트리 전체 한도, 같은 라인의 요청 수 한도, 쓰기 버퍼가 각각 요청 접수를 막을 수 있다고 적고 있습니다. 실습은 이미 있는 라인의 히트와 붙일 자리가 있는 결합을 엔트리 전체 포화 상태에서도 허용합니다. 실제 캐시가 포화일 때도 모든 히트를 받는다고 가정하지 않습니다. [gem5 Classic caches, Nonblocking cache](https://www.gem5.org/documentation/general_docs/memory_system/classic_caches/) · [gem5 Memory System, Data Cache 및 MSHR and Write Buffer](https://www.gem5.org/documentation/general_docs/memory_system/gem5_memory_system/)

## 요청 다섯 건을 같은 순서로 넣었습니다

모델의 히트 응답은 조회를 받아들인 뒤 1사이클, 라인 채우기는 하위 요청을 보낸 뒤 6사이클입니다. 매 사이클 예정된 채우기를 먼저 끝내고, FIFO 입력의 맨 앞 요청만 한 번 조회합니다. 이미 캐시에 들어 있는 라인은 `H`의 라인 하나입니다. 읽기만 처리하며, 한 사이클에 라인 하나의 채우기가 끝나면 그 라인을 기다린 여러 요청이 함께 응답할 수 있습니다.

| 입력 사이클 | 요청 | 바이트 주소 | 블로킹 응답 | 엔트리 두 개의 비블로킹 응답 |
| ---: | --- | --- | ---: | ---: |
| 0 | A0 | `0x1000` | 6 | 6 |
| 1 | B0 | `0x2000` | 12 | 7 |
| 2 | A1 | `0x1008` | 13 | 6 |
| 3 | H | `0x3004` | 14 | 4 |
| 4 | C | `0x4000` | 20 | 12 |

비블로킹 모드에서는 0·1사이클에 서로 다른 라인의 엔트리가 찹니다. 2사이클의 A1은 A0와 같은 라인이어서 새 엔트리 없이 합류합니다. 3사이클의 H는 저장되어 있던 라인을 읽고 4사이클에 응답합니다. C는 새 라인이 필요해 4·5사이클에 기다립니다. 6사이클에 A가 채워진 뒤 반환된 엔트리에 C의 미스를 등록합니다.

![블로킹 캐시와 미해결 엔트리가 두 개인 캐시에서 같은 다섯 요청이 도착해 응답하는 사이클. 아래에서 H는 4사이클에 응답하고 A1은 A0와 같은 6사이클에 끝납니다.](../../../예제_examples/공학기초_foundations/cache-mshr/cache-mshr-timeline.png)

회색 막대는 입력 도착부터 응답까지이며, ×는 FIFO 맨 앞에서 조회를 시도했다가 대기한 시점입니다. 아직 앞에 다른 요청이 있어 시도조차 하지 못한 사이클은 막대에 들어가되 ×로 세지 않습니다. 세모는 기존 미스에 결합한 시점입니다. 두 모드의 하위 읽기는 모두 세 건입니다. 블로킹에서는 A1이 A의 채우기 뒤에야 조회되어 히트하고, 비블로킹에서는 채우기 전에 결합합니다. 따라서 하위 읽기 건수만 봐서는 20사이클과 12사이클의 완료 차이가 드러나지 않습니다.

## 엔트리 수와 대기 요청 한도를 따로 봅니다

엔트리가 한 개여도 이 모델에서는 이미 캐시에 있는 라인을 조회할 수 있습니다. 같은 다섯 요청을 엔트리 하나의 비블로킹 모드로 실행하면 B0가 채워지기 전인 9사이클에 H가 끝나고, 마지막 C는 18사이클에 끝납니다.

별도 검사에서는 엔트리 두 개에 각각 요청을 한 건만 담도록 하고, A0를 보낸 뒤 1사이클에 같은 라인의 마지막 바이트를 요청합니다. A0가 미해결이면 이 두 번째 요청을 붙일 자리가 없습니다. 다른 미스를 기록할 엔트리가 비어 있어도 1~5사이클에 기다립니다. FIFO 바로 뒤에 들어온 다른 라인의 히트 요청도 앞지를 수 없습니다. 미스 핸들러가 비블로킹이어도 앞단이 요청을 보내는 순서나 공유 포트에 따라 대기가 생길 수 있습니다.

모형은 새 하위 요청마다 같은 6사이클을 부여합니다. 실제로는 하위 계층에서 히트하는지, 큐와 버스가 혼잡한지에 따라 달라집니다. 읽기 요청끼리 독립적일 때만 여러 미스를 시간상 겹칠 수 있습니다. 앞선 읽기의 값이 다음 읽기의 주소를 정하면 다음 요청 자체가 늦게 준비됩니다. 관련 없는 요청을 겹쳐 처리할 수 있는 정도를 메모리 수준 병렬성(MLP)이라고 부릅니다.

## 보드나 시스템에서 병목을 찾는 순서

1. 읽은 데이터의 양과 계산 결과가 같은지 먼저 확인합니다. 같은 미스율이어도 한 요청씩 이어지는 코드와 여러 독립 읽기가 준비되는 코드는 완료 시간이 다를 수 있습니다. 비교할 때는 작업 집합 크기, 데이터 배치, 처리 스레드 수와 프리페치 설정을 함께 기록합니다.
2. 하위 계층으로 가져온 라인 수와 단위 시간의 전송량 외에, 대기 중인 미스와 새 요청이 들어가지 못한 때를 살핍니다. 예를 들어 Intel Haswell 문서의 `L1D_PEND_MISS.PENDING`은 사이클마다 미해결 L1 데이터 미스 개수를 누적하고, `L1D_PEND_MISS.FB_FULL`은 Fill Buffer를 쓸 수 없어 수요 요청이 막힌 사이클을 뜻합니다. Skylake-X 문서의 동명 `FB_FULL`은 엔트리를 구하지 못한 요청의 발생 횟수를 설명합니다. 제품에 맞는 이벤트와 단위를 먼저 확인합니다. [Intel Haswell Core Events](https://perfmon-events.intel.com/platforms/haswell/core-events/core/) · [Intel Skylake-X Core Events](https://perfmon-events.intel.com/platforms/skylakex/core-events/core/)
3. 아래 계층의 전송량이 한계에 가깝다면 미해결 슬롯을 늘려도 처리율이 늘지 않을 수 있습니다. 반대로 전송량이 충분히 낮아도 연쇄 의존성이나 미스 추적 공간 부족으로 CPU가 기다릴 수 있습니다. 데이터 배치나 반복 구조를 조정한 뒤 채운 라인 수, 대기량, 실행 시간을 각각 비교합니다. [메모리 지역성과 평균 지연·대역폭](메모리지역성과캐시_locality-cache-amat.md)

## Python 실행과 결과

[실행 코드](../../../예제_examples/공학기초_foundations/cache-mshr/cache_mshr.py)에서는 바이트 주소를 64바이트 경계로 내린 값으로 미해결 요청을 찾습니다.

```python
request = pending[0]                             # FIFO에서 아직 처리하지 못한 첫 요청을 확인합니다.
line = request.address // LINE_BYTES * LINE_BYTES # //로 라인 번호를 구하고 시작 주소로 변환합니다.
```

실습 폴더에서 Python 3.10 이상으로 실행합니다. 그래프를 다시 그릴 때에는 Matplotlib이 필요합니다.

```bash
python -B cache_mshr.py       # 조회 결과와 응답 값을 사이클 순서대로 출력합니다.
python -B -m unittest -v      # -m으로 검사 모듈을 실행해 개별 결과를 표시합니다.
python -B plot_cache_mshr.py  # 같은 모델 결과를 PNG 시간 그래프로 그립니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/cache-mshr/test_cache_mshr.py)를 통과했습니다. 표의 응답 시각과 `00·40·08·84·C0` 응답값, 실제 시작한 하위 요청의 사이클을 독립된 기댓값과 비교했습니다. 엔트리 한 개의 미스 중 히트, 대상 목록 포화, `0x103F`와 `0x1040`의 라인 경계, 채우기와 조회가 같은 사이클일 때의 순서도 확인했습니다. [그래프 코드](../../../예제_examples/공학기초_foundations/cache-mshr/plot_cache_mshr.py)는 같은 조회와 응답 기록을 표시합니다. 예제는 교체·쓰기·일관성·실제 버스 경쟁을 생략한 호스트 시뮬레이션입니다. 사이클 숫자는 설명용 조건입니다.

## English

An MSHR tracks a cache-line fill while requests wait for its data. Independent requests may hit a resident line or start other fills; requests to the same in-flight line can share a fill. Entry exhaustion and exhausting one entry's waiting-target list are different bottlenecks. A FIFO head can also delay later hits.

Under the stated timing rules, the same five requests cause three lower-level reads in both modes. The blocking case finishes at cycle 20. Two nonblocking entries finish at cycle 12, with a hit at cycle 4 and one shared response cycle for A0 and A1. The Python checks compare bytes and event times against fixed expectations. These numbers describe the host model. [Kroft’s original paper](https://people.eecs.berkeley.edu/~kubitron/courses/cs252-F00/handouts/papers/p195-kroft.pdf#page=1) · [gem5 Classic caches](https://www.gem5.org/documentation/general_docs/memory_system/classic_caches/)
