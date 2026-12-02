# 스냅샷 격리와 쓰기 왜곡 | Snapshot Isolation and Write Skew

[데이터베이스와 데이터공학](../README.md) · [English](#english)

## 서로 다른 행을 바꿔도 규칙이 깨지는 경우

장비의 점검 당번은 한 명 이상이어야 합니다. 처음에는 A와 B가 모두 당번입니다. 각자 해제를 요청하면 당번 수를 세고, 두 명 이상일 때만 자기 행을 해제합니다. 여기서 불변조건은 요청이 몇 번 겹치든 커밋된 상태에서 당번이 한 명 이상이라는 뜻입니다.

스냅샷은 특정 시점에 트랜잭션이 볼 수 있는 데이터입니다. 두 트랜잭션이 같은 초기 상태를 보면 둘 다 두 명이 남아 있다고 판단합니다. A가 자신의 행을 바꾸고 B는 B의 행을 바꾸므로 같은 행에 대한 쓰기 충돌은 없습니다. 변경을 모두 받아들이면 각자가 성공으로 응답했는데도 마지막 당번 수는 0명이 됩니다. 이렇게 서로 다른 행에 쓰면서 함께 지켜야 할 규칙을 깨는 현상을 쓰기 왜곡(write skew)이라고 합니다. [PostgreSQL 17 §13.2.2–13.2.3](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-REPEATABLE-READ)

| 시점 | 트랜잭션 A | 트랜잭션 B | 커밋된 당번 |
| --- | --- | --- | --- |
| 1 | A와 B를 읽고 2명을 확인합니다. | A와 B를 읽고 2명을 확인합니다. | A, B |
| 2 | A 해제를 준비합니다. | B 해제를 준비합니다. | A, B |
| 3 | 커밋합니다. | — | B |
| 4 | — | 커밋합니다. | 없음 |

이 결과가 순서대로 실행한 결과와 같은지 확인할 수 있습니다. A를 먼저 끝내면 B는 당번이 1명이라고 읽어서 해제를 건너뜁니다. B부터 끝내면 A가 해제를 건너뜁니다. 어느 순서에서도 0명이 될 수 없습니다. 의존성으로도 같은 결론을 얻습니다. A가 B의 변경 전 값을 읽었으므로 그 읽기를 유지하려면 A가 B보다 앞에 와야 합니다. B도 A의 변경 전 값을 읽었으므로 B를 A보다 앞에 놓아야 합니다. 두 요구가 순환합니다.

## PostgreSQL의 두 격리 수준

PostgreSQL 17에서 `REPEATABLE READ`는 스냅샷 격리를 사용합니다. 트랜잭션에서 제어문을 제외한 첫 SQL 문을 실행할 때 스냅샷이 정해지며, 이후 읽기에서도 같은 스냅샷을 사용합니다. 같은 행을 두 트랜잭션이 갱신하면 늦은 갱신이 충돌로 실패할 수 있습니다. 서로 다른 행을 쓴 위 사례에서는 같은 행에 대한 보호만으로 당번 수를 지킬 수 없습니다. [PostgreSQL 17 §13.2.2](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-REPEATABLE-READ)

`SERIALIZABLE`에서는 커밋된 트랜잭션의 결과가 가능한 순차 실행 중 하나와 일치하도록 보장합니다. PostgreSQL의 SSI(Serializable Snapshot Isolation)는 읽기와 쓰기의 의존성을 감시합니다. 조건으로 읽은 결과를 이후 쓰기가 바꿀 수 있는지도 추적하며, 이 추적에 쓰이는 술어 잠금은 쓰기를 기다리게 하는 일반 행 잠금과 역할이 다릅니다. 공식 문서의 예제에서도 A는 1번 그룹 합계 30을 읽어 2번 그룹에 삽입하고, B는 2번 그룹 합계 300을 읽어 1번 그룹에 삽입합니다. A가 순서상 먼저였다면 B의 합계는 330이어야 하므로, 두 트랜잭션이 초기 합계를 읽고 모두 성공할 수 없습니다. 직렬화 충돌의 SQLSTATE는 `40001`입니다. [PostgreSQL 17 §13.2.3](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-SERIALIZABLE)

### 두 세션에서 확인하는 SQL

연습용 PostgreSQL 데이터베이스를 한 개 만들고 같은 데이터베이스에 두 세션을 연결합니다. 아래 SQL의 기대값은 공식 문서의 동작을 당번 예제에 적용한 값입니다. 이 글의 실행 기록은 다음 절의 Python 모델에서 얻었습니다.

```sql
CREATE TABLE coverage_example ( -- 새 연습용 테이블을 만듭니다.
    person text PRIMARY KEY,    -- PRIMARY KEY는 사람마다 행이 하나임을 보장합니다.
    on_duty boolean NOT NULL    -- boolean은 참·거짓을 저장하고 NOT NULL은 빈 값을 막습니다.
);                              -- 괄호로 열 정의를 묶고 세미콜론으로 문장을 끝냅니다.
INSERT INTO coverage_example (person, on_duty) VALUES ('A', true), ('B', true); -- VALUES로 초기 당번 두 명을 넣습니다.
```

두 세션에서 각각 다음 두 문장을 실행하고 멈춥니다. 두 `SELECT`가 모두 먼저 끝나야 합니다.

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ; -- BEGIN으로 새 트랜잭션과 격리 수준을 지정합니다.
SELECT count(*) FROM coverage_example WHERE on_duty; -- count(*)는 WHERE 조건을 만족하는 행의 수를 셉니다.
```

A와 B 모두 2를 읽었다면, 세션 A에서 A의 갱신과 커밋을, 세션 B에서 B의 갱신과 커밋을 차례로 실행합니다.

```sql
UPDATE coverage_example SET on_duty = false WHERE person = 'A'; -- 세션 A의 UPDATE는 A 행만 변경합니다.
COMMIT; -- 세션 A의 변경을 확정합니다.
```

```sql
UPDATE coverage_example SET on_duty = false WHERE person = 'B'; -- 세션 B의 UPDATE는 B 행만 변경합니다.
COMMIT; -- 세션 B의 변경을 확정합니다.
```

외부 세션에서 당번 수를 세면 `REPEATABLE READ`에서는 두 커밋이 성공해 0명이 되는 것이 기대값입니다. 비교하려면 두 세션이 끝난 후 `UPDATE coverage_example SET on_duty = true;`로 자료를 초기화하고, 두 세션의 `BEGIN`에서 `REPEATABLE READ`를 모두 `SERIALIZABLE`로 바꿔 같은 순서로 진행합니다. 이 순서에서는 A가 커밋한 뒤 B의 갱신 또는 커밋에서 `40001`이 발생하고 1명이 남는 것이 기대값입니다. PostgreSQL에서는 실패 문구나 실패가 드러나는 SQL 문보다 SQLSTATE를 기준으로 분기합니다. [PostgreSQL 17 §13.2.3](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-SERIALIZABLE) · [PostgreSQL 17 §13.5](https://www.postgresql.org/docs/17/mvcc-serialization-failure-handling.html)

## Python으로 순서와 결과 검증하기

[모델 코드](../../../예제_examples/공학기초_foundations/snapshot-write-skew/write_skew.py) · [검증 코드](../../../예제_examples/공학기초_foundations/snapshot-write-skew/test_write_skew.py)

예제는 두 행과 각 행의 버전을 메모리에 보관합니다. `begin`에서 버전을 복사하고, 읽기와 갱신 요청을 한 번에 실행하며, 커밋 전에 쓰기를 잠시 보류합니다. 기본 설정에서는 쓰려는 행의 버전만 비교합니다. 읽기 검사 설정에서는 읽었던 모든 행의 버전도 검사합니다. 이 설정은 고정된 두 행을 다루는 보수적인 검증법입니다. PostgreSQL의 SSI 알고리즘은 이 검사와 달리 의존성을 추적하며, 범위 질의에 새 행이 들어오는 상황도 다룹니다.

```python
rows_to_check = set(self.pending)              # set은 중복을 없애고 쓰기 대상 행의 이름을 모읍니다.
if self.validate_reads:                        # if는 읽기 검사를 켰을 때만 아래 줄을 실행합니다.
    rows_to_check.update(self.read_rows)       # update는 읽은 행의 이름도 집합에 넣습니다.
```

```bash
# 저장소 루트에서 두 세션의 진행 순서와 결과를 출력합니다.
python -B "예제_examples/공학기초_foundations/snapshot-write-skew/write_skew.py"
# unittest discover로 실행 순서, 충돌과 재시도를 각각 검증합니다.
python -B -m unittest discover -s "예제_examples/공학기초_foundations/snapshot-write-skew" -v
```

Python 3.13.14에서 테스트 네 개를 실행했습니다. 두 세션에서 각각 `begin → read → commit` 순서를 지키는 배치는 $\binom{6}{3} = 20$개입니다. 전체 여섯 자리 중 A의 세 자리를 고르면 B의 자리도 결정됩니다. 먼저 한 요청이 끝나고 다음 요청이 시작하는 두 배치에서는 남은 당번이 언제나 한 명입니다. 아래 결과는 모델에서 가능한 순서를 모두 실행해 센 값입니다.

| 확인 항목 | 실행 결과 |
| --- | --- |
| 서로 다른 행 쓰기 | 쓰기 대상만 검사하면 20개 순서 중 18개에서 두 갱신이 성공하여 당번이 0명이 됐습니다. |
| 같은 행 쓰기 | 두 요청이 A의 해제를 시도하면 첫 커밋만 적용되고 뒤 요청은 버전 불일치로 종료됐습니다. |
| 읽은 행의 버전 검사 | 두 세션이 겹친 18개 순서마다 한 요청이 실패했고, 20개 순서 모두 당번이 한 명 남았습니다. |
| 전체 트랜잭션 재시도 | A, B 어느 쪽이 먼저 커밋해도 재시도에서 당번을 다시 읽어 1명을 확인했고 쓰기를 건너뛰었습니다. |

이 모델에서 스냅샷을 잡는 시점은 `begin` 호출입니다. PostgreSQL 예제에서는 각 세션의 첫 `SELECT`에 해당합니다. 따라서 위 순서의 개수는 PostgreSQL에서 `BEGIN` 문만 먼저 실행한 모든 경우의 수로 해석할 수 없습니다. 모델 로그의 `simulated 40001`은 예제의 예외이며 실제 PostgreSQL 서버 로그는 여기서 측정하지 않았습니다.

## 운영 코드에서 충돌을 처리하는 방법

- `40001`을 받으면 실패한 트랜잭션을 종료합니다. 새 트랜잭션에서 조회부터 다시 하고 그 결과로 갱신 여부를 결정합니다. 이전에 만든 `UPDATE`만 재실행하면 초기 스냅샷의 판단을 반복하게 됩니다. 재시도는 횟수나 전체 처리 시간에 한도를 두고, 재시도 소진을 호출자에게 알립니다. [PostgreSQL 17 §13.5](https://www.postgresql.org/docs/17/mvcc-serialization-failure-handling.html)
- 커밋이 성공한 후에 해제 결과를 확정하여 응답합니다. 실패한 시도까지 메일을 보내거나 외부 상태를 바꾸면 DB에서 트랜잭션을 되돌려도 외부 변경은 남습니다. [PostgreSQL 17 §13.2.3](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-SERIALIZABLE)
- 당번 수처럼 여러 행을 읽어야 하는 규칙이라면 행마다 붙인 `CHECK` 하나로는 전체 조건을 보장할 수 없습니다. `SERIALIZABLE`을 선택하면서 모든 관련 변경 경로가 같은 규칙을 지키도록 하거나, 당번 변경이 하나의 공통 잠금 행을 거치도록 설계할 수 있습니다. 공통 잠금을 이용한다면 `READ COMMITTED`에서 잠금을 획득하고 다음 문장에서 당번을 세는 식으로, 대기한 트랜잭션도 최신 커밋을 읽도록 설계합니다. [PostgreSQL 17 §5.5.1](https://www.postgresql.org/docs/17/ddl-constraints.html#DDL-CONSTRAINTS-CHECK-CONSTRAINTS) · [PostgreSQL 17 §13.2.1](https://www.postgresql.org/docs/17/transaction-iso.html#XACT-READ-COMMITTED)

SQLite WAL에서 같은 읽기 스냅샷을 쓰기로 올리는 문제가 궁금하다면 그 사례의 `SQLITE_BUSY_SNAPSHOT`과 이 글의 두 행에 걸친 불변조건을 비교해 보세요. [WAL 스냅샷과 버전 충돌](WAL스냅샷과버전충돌_wal-snapshots.md)

## English

Two transactions can read the same snapshot, update different rows, and jointly violate a rule. In this example, both participants see two people on duty, so each stages a request to leave. Snapshot isolation can allow both commits. Any serial order would leave one participant on duty because the second request would see only one remaining person.

The deterministic Python lab checks all 20 schedules of two three-step transactions. The snapshot model loses all coverage in 18 schedules. Adding conservative commit-time read-version checks keeps one participant on duty in all 20. This is an in-memory model. PostgreSQL 17 uses SSI to detect risky read/write dependencies. On a PostgreSQL `40001` error, retry the full transaction, including the read and the decision to update. The two-session SQL above gives the documented behavior to look for in PostgreSQL. [PostgreSQL 17 §13.2](https://www.postgresql.org/docs/17/transaction-iso.html) · [PostgreSQL 17 §13.5](https://www.postgresql.org/docs/17/mvcc-serialization-failure-handling.html)
