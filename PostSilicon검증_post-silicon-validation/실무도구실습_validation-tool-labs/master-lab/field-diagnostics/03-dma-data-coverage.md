# 03. DMA 데이터·완료·커버리지 — PASS라고 쓰기 전에 확인할 것

[목차](README.md) · [C 비교기](file_compare.c) · [Python 분석기](diagnostics.py)

## 1. 세 가지 증거를 구분한다

~~~mermaid
flowchart LR
    S["Submit: ID, requested length, reference hash"] --> Q["Driver/device queue"]
    Q --> C["Completion: ID, actual length, status"]
    C --> V["Offline payload compare"]
    C --> D["Deadline and completion analysis"]
    V --> R["Per-test verdict"]
    D --> R
    P["Required test plan"] --> X["Coverage join"]
    R --> X
~~~

1. DMA 엔진이 완료했다고 알렸는가? completion/IRQ/return status.
2. 원하는 데이터가 정확하게 이동했는가? length, byte compare, independent reference.
3. 계획한 모든 조건을 실제로 실행했는가? coverage matrix, missing cases.

IRQ 하나가 증가했다고 data가 맞다고 할 수 없다. SHA256 일치만으로 latency/IRQ/ownership/전원 동작을 증명할 수 없다. data compare가 통과했더라도 deadline을 놓치거나 다른 요청의 stale buffer가 재사용될 수 있다.

## 2. C file comparator를 실제 실무에서 쓰는 이유

실물 시험의 raw buffer를 일반 파일로 저장한 후 독립적인 expected.bin과 observed.bin을 비교할 수 있다. 길이가 크거나 byte 하나만 틀린 경우 first mismatch를 빠르게 찾는다. 이 C 비교기는 64KiB chunk를 사용한다. read()는 요청한 길이보다 적게 반환할 수 있고 EINTR가 발생할 수 있다. fill()은 EOF 또는 요청 길이까지 읽는다.

~~~c
/* 핵심: short read 및 EINTR 처리 */
while (n < capacity) {
    ssize_t r = read(fd, p + n, capacity - n);
    if (r == 0) break;
    if (r < 0) {
        if (errno == EINTR) continue;
        return -1;
    }
    n += (size_t)r;
}
~~~

두 파일의 공통 위치 byte mismatch와 한쪽에만 존재하는 extra/missing byte를 합산한다. 첫 offset은 0-based이다. GNU cmp의 char 번호는 1-based이므로 동일 오류 위치가 숫자 하나 다르게 표시된다.

~~~bash
gcc -std=c11 -O2 -g -Wall -Wextra -Werror -Wconversion -Wshadow \
  file_compare.c -o file_compare
python3 run_all.py run-001
./file_compare run-001/golden.bin run-001/same.bin
./file_compare run-001/golden.bin run-001/bad.bin
echo "$?"
~~~

| 비교 | 실제 시험 결과 |
| --- | --- |
| 동일 131328byte | MATCH / exit 0 |
| offset 65535 및 65536 flip | mismatches=2, first=65535 / exit 1 |
| 마지막 3byte 누락 | mismatches=3, first=131325 / exit 1 |
| 끝에 5byte 추가 | mismatches=5, first=131328 / exit 1 |
| 빈 파일 두 개 | MATCH bytes=0 / exit 0 |
| 없는 파일/디렉토리 | 도구 오류 / exit 2 |

두 byte가 chunk boundary에 걸쳐 있어 첫 chunk만 검사하거나 마지막 byte를 누락하는 구현을 찾아낼 수 있다. regular file 비교기이며 actual DMA device node를 열어 읽는 툴이 아니다. fstat으로 일반 파일 여부를 확인하더라도 open 자체가 특수 파일에 영향을 줄 수 있으므로 일반 파일만 입력한다. 비교 중 다른 프로세스가 변경하지 않는 immutable snapshot을 전제로 한다. 실제 요구 길이가 nonzero인 시험에서 두 빈 파일의 MATCH를 제품 PASS로 판정하면 안 된다.

독립 도구 교차 검사:

~~~bash
cmp run-001/golden.bin run-001/bad.bin
sha256sum run-001/golden.bin run-001/same.bin run-001/bad.bin
~~~

실행한 GNU cmp 출력은 differ: char 65536, line 257이다. 0-based offset 65535와 같은 위치다. cmp는 첫 차이를 찾고 SHA256은 artifact integrity 및 전송 결과 비교에 유용하다. CRC는 빠른 검사용이지만 collision 가능성과 polynomial/initial/final XOR을 확인해야 한다. MATCH는 byte equality뿐이다.

## 3. DMA 요청과 완료 이벤트 분석

정규화 event의 time_us는 하나의 monotonic timebase를 사용한다. id는 한 run/epoch 내 유일한 거래 ID다. deadline_us는 submit부터 완료까지의 허용 상대 시간이다. bytes는 submit의 요구 길이와 complete의 actual 길이를 구분한다. 실제 payload SHA256은 독립 reference 및 실제 수집 데이터에서 별도로 계산한다.

~~~json
[
  {"id":"A","time_us":0,"kind":"submit","bytes":6,
   "sha256":"<64자리 lowercase SHA256>","deadline_us":10},
  {"id":"A","time_us":12,"kind":"complete","bytes":5,
   "sha256":"<64자리 lowercase SHA256>","device_status":"OK"}
]
~~~

placeholder는 설명용이며 유효한 입력이 아니다. 실행할 입력은 make_examples.py가 생성한다.

~~~bash
python3 diagnostics.py dma demo-001/dma.json
~~~

실제 합성 예제에서 B는 latency 4us/PASS이고 A는 12us/FAIL이며 SHORT_OR_LONG, DATA_MISMATCH, DEADLINE 세 가지 이유를 동시에 반환한다. B가 A보다 먼저 완료됐다고 자동 FAIL하지 않는다. 모델은 ID로 대응시키며 특정 queue의 in-order 계약은 별도 명세로 검사한다.

| 실패 | 의미 | 다음 확인 |
| --- | --- | --- |
| SHORT_OR_LONG | actual byte count가 request와 다름 | descriptor, ABI, short I/O, driver |
| DATA_MISMATCH | 제공된 SHA256 값 불일치 | raw byte compare, seed, cache sync |
| DEADLINE | event 기준 허용 시간 초과 | queue/IRQ/driver, clocks, link |
| DEVICE_ERROR | completion status가 OK 아님 | vendor status/error code |
| NO_COMPLETION | capture 종료까지 완료 없음 | observation window, timeout record |

중복 submit ID와 orphan/duplicate completion은 잘못된 event 입력으로 거절한다. 미완료 거래는 마지막 event 시간이 deadline을 넘었을 때만 DEADLINE으로 판단한다. 실제 관측 시간이 얼마나 지났는지 알 수 없으면 INCOMPLETE다. 실물에서 timestamp epoch 변경, event drop, partial capture, reset 이후 재사용된 ID를 따로 처리한다.

## 4. 실물 DMA adapter 설계

| 항목 | 명세와 실무 질문 |
| --- | --- |
| device | BDF/driver version/ABI/direction |
| address | 승인된 endpoint offset/range, DMA address vs CPU pointer |
| buffer | alignment, lifetime, cache ownership, independent reference |
| submit | length/tag/descriptor, queue/doorbell semantics |
| completion | actual length/status, IRQ/poll, timeout |
| cleanup | DMA 중단 여부, unmap/free/recovery |
| evidence | immutable raw files, hash, ID, timebase, AER/IRQ |

Linux DMA API의 streaming/coherent mapping 차이와 memory barriers를 확인한다. timeout이 발생했다고 아직 device가 접근 중일 수 있는 buffer를 바로 free/unmap하지 않는다. IOMMU, cache maintenance, reset domain, descriptor ownership을 사양대로 처리한다. 실제 제어 코드는 target driver에 맞게 별도 검증해야 한다.

## 5. Coverage: 누락된 시험 자동 발견

결과 파일 두 개가 모두 통과했어도 원래 100개 시험을 해야 했다면 합격률 100%로 보고할 수 없다. required와 results를 test ID로 join한다.

~~~json
{
  "required": ["BOOT-01", "DMA-01", "IRQ-01"],
  "results": [
    {"id":"BOOT-01","status":"PASS"},
    {"id":"DMA-01","status":"BLOCKED"}
  ]
}
~~~

~~~bash
python3 diagnostics.py coverage demo-001/coverage.json
~~~

실제 분석 결과: required=3, executed=1, passed=1, IRQ-01=MISSING, status=INCOMPLETE. executed는 PASS+FAIL, passed는 PASS count다. 모든 required case를 수행해야 하는 계약에서 SKIP도 불완전으로 본다. applicability가 승인된 제외이면 계획 denominator부터 정확하게 변경한다. 예상 외 ID는 unexpected 목록에 보고되고 required verdict 분모에는 포함되지 않는다. 예상 외 FAIL도 실제 운영에서는 검토한다.

## 6. 실제 release gate 예

~~~text
Required tests: 100
PASS: 91 / FAIL: 2 / BLOCKED: 4 / NOT_RUN: 1 / MISSING: 2
Executed: 93/100
Passed: 91/100
Gate: FAIL (required failures), incomplete coverage also noted
~~~

가상 보고 예다. source/plan/revision, unit ID, tool version, test conditions, raw evidence, expected and observed, first failure, recovery를 연결한다. 재시도는 최초 실패를 덮어쓰지 않는다. 동일 ID 반복은 새 run ID 또는 명시적 iteration schema를 사용한다. 이 join은 여러 run의 통계나 requirement traceability 전체를 대체하지 않는다.

참고: [Linux DMA mapping guide](https://docs.kernel.org/core-api/dma-api-howto.html), [Linux device I/O](https://docs.kernel.org/driver-api/device-io.html), [GNU diffutils/cmp](https://www.gnu.org/software/diffutils/manual/), [Linux read(2)](https://man7.org/linux/man-pages/man2/read.2.html). 실제 board DMA, IRQ, cache 및 physical data path는 NOT_RUN이다.
