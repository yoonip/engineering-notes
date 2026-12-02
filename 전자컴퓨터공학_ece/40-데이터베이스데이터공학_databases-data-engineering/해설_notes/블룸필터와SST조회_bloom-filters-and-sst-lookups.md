# 블룸 필터와 SST 조회 | Bloom Filters and SST Lookups

[데이터베이스와 데이터 공학](../README.md) · [DB의 인덱스와 트랜잭션](DB의인덱스트랜잭션SQL집계_indexes-transactions-and-aggregation.md) · [English](#english)

로그 저장소에서 삭제됐거나 존재하지 않는 키를 찾으면, 후보 파일을 확인하고도 아무 값도 읽지 못할 수 있습니다. 블룸 필터(Bloom filter)는 파일에서 키를 찾기 전에 작은 비트 배열을 확인해, 그 파일에 키가 없다는 답을 낼 수 있는 경우의 조회를 건너뜁니다. 키가 있을 가능성이 있다는 답을 받으면 원래 방식으로 키를 확인합니다. 없는 키를 가끔 통과시키는 대신, 저장하는 비트 배열에 전체 키나 값이 들어갈 공간을 쓰지 않습니다. [Burton H. Bloom, 1970, Method 2](https://courses.cs.washington.edu/courses/csep521/21wi/readings/bloom_cacm.pdf#page=2) · [논문의 DOI](https://doi.org/10.1145/362686.362692)

## 같은 키에서 같은 비트 위치를 얻습니다

처음에는 비트 `m`개를 모두 0으로 둡니다. 키를 넣을 때 해시 계산으로 위치 `k`개를 얻어 해당 비트를 1로 바꿉니다. 조회할 때는 같은 방법으로 위치를 얻습니다. 하나라도 0이면 이 필터에 들어간 키가 아니라는 뜻입니다. 비트가 모두 1이면 제대로 등록된 키일 수도 있고, 여러 키가 우연히 그 자리를 모두 채웠을 수도 있습니다.

해시 결과를 아래처럼 정한 8비트 필터를 생각해 봅니다. A와 B만 삽입했으므로 1·4·6번 비트가 켜져 있습니다. 0번 비트를 바이트의 최하위 비트로 두면 값은 `0x52`입니다.

| 키 | 읽는 비트 | 필터 결과 | 정확 조회 결과 |
| --- | --- | --- | --- |
| A | 1, 4 | 가능성 있음 | 있음 |
| B | 1, 6 | 가능성 있음 | 있음 |
| C | 4, 6 | 가능성 있음 | 없음 |
| D | 2, 4 | 없음 | 없음 |

C처럼 없는 키를 통과시키는 경우가 거짓 양성(false positive)입니다. 정확 조회가 뒤따르면 잘못된 값을 반환하지는 않지만, 조회 한 번을 더 합니다. 삽입할 때 켠 비트가 유지되고 같은 키 바이트·해시 설정을 쓰는 동안에는 삽입된 키가 0을 만날 일이 없습니다. 이 조건에서 실제로 있는 키를 건너뛰는 거짓 음성(false negative)은 생기지 않습니다. [Bloom 1970, Method 2의 삽입·검사 규칙](https://courses.cs.washington.edu/courses/csep521/21wi/readings/bloom_cacm.pdf#page=2)

## 키 수, 비트 수, 해시 검사 횟수를 함께 고릅니다

`n`개 키가 고르게 섞인다고 가정합니다. 한 번 위치를 고를 때 특정 비트를 건너뛸 확률은 `1 − 1/m`입니다. `kn`번의 위치 선택이 서로 독립적이라면 그 비트가 1일 확률은 `q = 1 − (1 − 1/m)^(kn)`입니다. 부재 키가 보는 `k`개 비트도 따로 판단한다고 근사하면 거짓 양성률은 `p ≈ q^k ≈ (1 − exp(−kn/m))^k`입니다. 고정된 `m/n`에서 이 근사식을 작게 하는 횟수는 대략 `(m/n) × ln(2)`입니다. 10비트/키라면 약 6.93이므로 7회가 출발점이 됩니다. 해시를 더 많이 검사하면 양성 판정에 필요한 비트도 늘지만, 삽입할 때 같은 배열의 비트를 더 많이 켜므로 무조건 유리하지는 않습니다. [Bloom 1970, Analysis of Method 2](https://courses.cs.washington.edu/courses/csep521/21wi/readings/bloom_cacm.pdf#page=4) · [RocksDB Bloom Filter, The Math](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#the-math)

작은 예에서는 `q^k`와 정확한 확률의 차이가 쉽게 드러납니다. 2비트에 삽입 위치를 두 번 독립적으로 선택하고, 부재 키의 조회 위치도 독립적으로 두 번 선택해 봅니다. 삽입 결과의 절반은 한 비트만 차고 나머지 절반은 둘 다 찹니다. 첫 경우의 통과 확률은 `(1/2)^2 = 1/4`, 둘째 경우는 1이므로 평균은 `5/8 = 62.5%`입니다. 평균 비트 점유 확률 0.75를 곧바로 제곱한 값은 `56.25%`입니다. 이 차이는 공유하는 비트 배열의 상태를 평균하는 순서에서 생기며, 큰 필터에서도 실제 키 분포와 구현을 확인해야 할 이유입니다.

측정할 때 거짓 양성률의 분모는 전체 요청 수가 아니라 그 파일에 없는 키를 찾은 횟수입니다. 조회가 같은 일부 부재 키에 집중되면 평균과 다르게 나올 수 있습니다. 필터와 키가 모두 같으면 반복 조회는 같은 결과를 내기 때문입니다. 한 부재 키를 여러 번 읽어 양성이 나올 때마다 같은 불필요한 조회를 반복할 수도 있습니다. [RocksDB Bloom Filter, Statistic의 점 조회 지표](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#statistic)

## SST에서 블룸 필터와 인덱스가 하는 일

SST(sorted string table)는 키 순으로 정렬된 읽기 전용 파일입니다. RocksDB의 `Get()`은 메모리의 memtable과 디스크의 후보 SST들을 확인합니다. 전체 키 블룸 필터를 쓰는 파일에서는 필터가 명확히 거절한 키에 대해 점 조회 작업을 생략할 수 있습니다. 통과한 키는 인덱스와 데이터 블록을 사용해 실제 키를 찾아야 합니다. 옛 블록 단위 필터처럼 인덱스를 먼저 읽어 검사할 필터를 고르는 형태도 있으므로, 필터 음성 하나를 물리 디스크 읽기 한 번의 절감으로 바로 환산할 수는 없습니다. [RocksDB, Indexing SST Files for Better Lookup Performance](https://github.com/meta/rocksdb/wiki/Indexing-SST-Files-for-Better-Lookup-Performance) · [RocksDB Bloom Filter, Block-based 및 Full Filters](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#full-filters-new-format)

| 구조 | 내놓는 답 | 적합한 역할 |
| --- | --- | --- |
| 블룸 필터 | 해당 파일의 대상 키가 없거나 있을 가능성이 있습니다. | 정밀 탐색 전에 값싼 사전 확인에 씁니다. |
| 정확한 해시 집합·인덱스 | 원래 키를 대조해 존재 여부를 결정하며, 인덱스라면 값의 위치까지 찾을 수 있습니다. | 점 조회의 최종 확인에 씁니다. 키나 원본으로 이어지는 참조와 공간이 더 필요할 수 있습니다. |
| 정렬된 인덱스 | 키 구간을 좁혀 후보 블록을 찾습니다. | 한 키를 찾거나, 정렬 순서대로 범위를 읽을 때 씁니다. |

접두사 필터는 키 전체 대신 접두사를 묻습니다. 파일에 `room/017`이 없더라도 `room/`으로 시작하는 다른 키가 있으면 그 접두사에 대한 양성은 정확한 응답입니다. 다만 완전한 키를 기준으로 보면 추가 조회가 남습니다. 전체 키 필터의 점 조회 지표와 접두사 필터의 범위 탐색 지표를 섞지 않습니다. [RocksDB, Prefix Seek](https://github.com/meta/rocksdb/wiki/Prefix-Seek)

## 삭제와 파일 교체에서 키 집합을 맞춥니다

앞선 예에서 A를 삭제한다고 1·4번 비트를 내리면 B가 쓰는 1번도 사라져 B를 놓칩니다. 일반 블룸 필터에는 비트를 켠 키의 수를 보관하지 않으므로 삭제 표식이나 파일 재구성으로 이 문제를 다룹니다. RocksDB는 설정에 맞춰 출력 SST를 만들 때 그 파일에 포함된 키로 새 필터를 만듭니다. 컴팩션으로 파일이 합쳐져도 기존 필터를 임의로 합치기보다 새 키 집합에 맞춰 생성합니다. 등록 당시의 파일이나 버전과 다른 데이터에 필터를 적용하면, 새로 추가한 키나 바뀐 인코딩을 놓칠 수 있습니다. [RocksDB Bloom Filter, Life Cycle](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#life-cycle)

필터는 키가 읽기 시점에 살아 있는지도 결정하지 않습니다. 더 최근의 삭제 표식이나 스냅숏 규칙은 저장 엔진이 처리합니다. 예를 들어 RocksDB는 범위 삭제 표식을 SST의 별도 메타블록에서 관리하고 점 조회에서 해당 키를 덮는지 확인합니다. 어떤 파일의 값 블록을 건너뛰는 것과 삭제 처리까지 생략하는 일은 다릅니다. [RocksDB, DeleteRange, Read path](https://rocksdb.org/blog/2018/11/21/delete-range.html)

## 고정된 요청을 돌려 봅니다

[Python 코드](../../../예제_examples/공학기초_foundations/bloom-filter-lookups/bloom_lookups.py)는 BLAKE2b 계산의 구분 입력으로 검사 순번을 써서 위치를 정합니다. `bytearray`의 바이트 안에서 0번 비트가 최하위입니다. 아래 코드는 0이 나오면 그 즉시 거절합니다.

```python
for position in self._positions(key):           # for로 해당 키의 비트 위치를 차례대로 읽습니다.
    byte, bit = divmod(position, 8)              # 몫은 바이트 번호, 나머지는 그 안의 비트 번호입니다.
    if not (self._bits[byte] & (1 << bit)):      # <<로 마스크를 만들고 &로 원하는 비트만 확인합니다.
        return False                           # 하나라도 0이면 이 파일의 키가 될 수 없습니다.
return True                                    # 모두 1이면 정확 조회로 넘깁니다.
```

짝수 번호 키 2,048개로 파일 하나를 구성합니다. 질의는 파일에 없는 홀수 키 20,000개와 파일에 있는 키 512개로 고정합니다. 마지막 줄에서만 짝수 키를 4,096개까지 늘리고 필터는 그대로 둡니다. 아래 표의 공간은 비트 배열에 쓴 바이트이며, 실행 환경의 객체 크기나 저장 엔진의 필터 블록 크기를 재지는 않았습니다.

| 비트 수 | 실제 키 수 | 검사 횟수 | 배열 바이트 | 이론 근사 | 관측 거짓 양성 | 필터 통과 뒤의 정확 조회 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8,192 | 2,048 | 3 | 1,024 | 14.691% | 2,878 / 20,000 = 14.390% | 3,390 |
| 16,384 | 2,048 | 6 | 2,048 | 2.158% | 400 / 20,000 = 2.000% | 912 |
| 20,480 | 2,048 | 7 | 2,560 | 0.819% | 158 / 20,000 = 0.790% | 670 |
| 32,768 | 2,048 | 11 | 4,096 | 0.046% | 8 / 20,000 = 0.040% | 520 |
| 20,480 | 4,096 | 7 | 2,560 | 13.779% | 2,708 / 20,000 = 13.540% | 3,220 |

모든 설정에서 넣은 키는 빠짐없이 통과했습니다. 필터를 쓰지 않으면 모델의 정확 조회는 20,512번입니다. 10비트/키 구성에서는 실제 있는 키 512개와 거짓 양성 158개를 합해 670번만 확인하며, 19,842번을 건너뜁니다. 같은 비트 배열에 키를 두 배 넣었을 때는 1인 비트 비율이 50.02%에서 75.31%로 올라갑니다. 이는 고정된 합성 입력에서 센 조회 수입니다. RocksDB 실행 시간, 물리 I/O, 비교 대상의 캐시 상태는 이 모델에서 측정하지 않았습니다.

실습 폴더에서 실행합니다. Python 3.10 이상의 표준 라이브러리를 사용합니다.

```bash
python -B bloom_lookups.py  # 고정된 키와 질의로 확률 근사와 실제 통과 횟수를 비교합니다.
python -B -m unittest -v  # -m은 검사 모듈을 실행하고 -v는 각 결과를 표시합니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/bloom-filter-lookups/test_bloom_lookups.py)를 통과했습니다. 비트 집합과 정확한 키 집합을 따로 사용해 해시 위치와 조회 수를 대조했습니다. 작은 필터에서 가능한 위치 선택 16가지도 열거해 62.5%를 확인했습니다. 공유 비트를 함부로 삭제하거나 다른 버전의 키에 필터를 적용하면 거짓 음성이 생기는 경우도 검증했습니다.

## 운영에서 필터 효과를 확인하는 순서

1. 같은 키 질의를 사용해 파일 후보 수, 파일마다 필터를 검사한 횟수, 실제로 값이 있었는지를 나눠 기록합니다. DB에 값이 있다는 것과 특정 후보 파일에 값이 있다는 것은 다른 관측입니다.
2. RocksDB 점 조회 통계에서 `full.positive`에서 `full.true.positive`를 빼면 통과한 부재 키 수를 얻습니다. 같은 구간에서 거절된 부재 키 수인 `useful`을 더하면 부재 키 질의의 분모를 얻습니다. 적용한 필터의 범위와 지표를 확인한 뒤 계산합니다. [RocksDB Bloom Filter, Statistic](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#statistic)
3. 필터와 인덱스의 캐시 적중, 데이터 블록 읽기 수, 조회 지연, 필터 메모리를 함께 확인합니다. 같은 파일 구성을 두고 설정을 비교하거나 새 설정의 필터가 들어간 파일을 구분합니다. 이미 만들어진 SST는 생성할 때의 필터 형식을 사용합니다. [RocksDB Bloom Filter, Life Cycle 및 Full Filters](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter#life-cycle)

## English

A Bloom filter sets several bits per key. One zero bit rejects a key for the exact file and filter version. When all bits are set, an exact lookup checks whether the candidate is present. A false positive costs extra work. An inserted key is never rejected as long as its bits and encoding remain intact. Clearing shared bits to delete a key can break that contract for other keys.

For the synthetic workload of 20,000 misses and 512 hits, 20,480 bits and seven probes produced 158 false positives. The exact-check count fell from 20,512 to 670 in the model. The probability approximation was 0.819%, and the observed fraction among absent keys was 0.790%. Doubling the key count without resizing increased that fraction to 13.540%. All reported counts come from the deterministic Python workload. RocksDB filters belong to their SST files, and snapshots and tombstones still determine whether a value is visible. [RocksDB Bloom Filter](https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter)
