# 19. 두 APB 장치를 병렬로 검증하는 UVM 패턴

첫 번째 장치의 SCRATCH에 `0xAAAA0101`을, 두 번째 장치의 같은 주소에 `0xBBBB0202`를 씁니다. 두 읽기가 같은 클록에 끝나면 누가 누구의 응답을 받아야 할까요? 장치를 구분하지 않고 주소 하나로만 예상값을 저장하면 마지막으로 쓴 값이 다른 장치의 예상값도 덮어씁니다. 이번에는 두 포트와 두 검사기를 만들고, 동시에 실행할 시나리오만 한곳에서 관리합니다.

## 19.1 연결 순서를 종이에 그리기

[시험 최상위와 병렬 시퀀스](../uvm/patterns.sv)의 맨 아래 `patterns_top`에서 시작합니다. 두 `apb_fixture`는 같은 [레지스터 RTL](../labs/apb/apb_regs.sv)을 각각 인스턴스화합니다. 두 개의 독립된 장치를 사용하므로 한 메모리에 두 마스터가 경쟁할 때의 중재나 데이터 일관성은 별도 시험입니다.

```text
parallel_sequence
  a → left.sqr  → driver → a.bus → DUT A → monitor → first.inbox  → shadow A
  b → right.sqr → driver → b.bus → DUT B → monitor → second.inbox → shadow B
```

[공통 버스 패키지](../uvm/bus_pkg.sv)에서 데이터가 생성되고 소비되는 순서를 추적하세요.

| 위치 | 한 건을 처리하는 역할 | 확인할 결함 |
|---|---|---|
| `bus_settings` | 실제 신호를 가리키는 가상 인터페이스를 담습니다. | 두 에이전트가 같은 인터페이스를 구동하는지 봅니다. |
| `apb_port.build_phase` | 설정을 읽고 시퀀서, 드라이버, 모니터를 생성합니다. | 설정 누락과 빈 인터페이스는 즉시 중단합니다. |
| `native_op.body` | 한 건의 요청을 보내고 실제 오류 응답을 기대값과 비교합니다. | 허용된 주소의 거부와 금지된 주소의 성공을 구분합니다. |
| `apb_master.run_phase` | 전송 구동과 응답 표본화를 병렬로 수행합니다. | 요청 완료 전에 다음 요청을 받는지 확인합니다. |
| `apb_observer.run_phase` | 완료된 버스 동작마다 새 객체를 발행합니다. | 한 요청이 대기 중 여러 번 집계되는지 확인합니다. |
| `queued_checker.run_phase` | FIFO에서 실제 전송을 하나씩 꺼내 포트별 모델을 갱신합니다. | 응답과 읽기 값, 신호의 불명 상태를 검사합니다. |

시험 모듈에서 `uvm_config_db#(bus_settings)::set(null, "uvm_test_top.left", "cfg", x)`를 호출합니다. 첫 인수가 null이면 문자열은 전체 계층 경로입니다. 수신 측의 `get(this, "", "cfg", cfg)`는 현재 컴포넌트 범위에서 같은 타입과 키를 찾습니다. 두 경로에 각각 새 설정 객체를 넣으세요. 같은 객체를 두 번 등록한 뒤 `vif`를 바꾸면 두 등록이 모두 같은 객체를 참조할 수 있습니다.

실험 사본에서 오른쪽 설정 경로의 `right`를 `other`로 바꿔 보세요. 전송을 시작하기 전에 `CFG` 오류가 나야 합니다. 이름을 맞춘 뒤에는 드라이버와 모니터의 인터페이스가 같은 포트인지 확인하세요.

## 19.2 팩토리로 경계값 생성기 교체하기

기본 `payload`는 32비트 데이터를 무작위로 생성합니다. 하위 클래스 `boundary_payload`는 0, 모든 비트 1, 부호 비트만 1, 부호 비트를 제외한 모든 비트 1을 허용합니다. 데이터 폭을 줄이거나 부호를 잘못 해석하는 경로를 찾을 때 유용한 후보입니다.

```systemverilog
payload::type_id::set_type_override(boundary_payload::get_type());
p = payload::type_id::create("payload");
if (!p.randomize()) $fatal(1, "No solution");
```

첫 줄은 앞으로 팩토리에서 `payload`를 만들 때 사용할 구체 타입을 바꿉니다. 이미 만든 객체에는 영향이 없습니다. 두 번째 줄은 기본형 핸들에 실제 하위 객체를 담습니다. 여기서 직접 `new`를 사용하면 팩토리가 호출되지 않습니다. 세 번째 줄의 반환값이 0이면 해당 자극을 전송하기 전에 중단합니다. 실제 코드는 `$cast`와 `get_type_name()`으로 치환 여부도 확인합니다.

제약이 후보 네 개를 허용해도 한 시드에서 네 종류가 모두 나올 보장은 없습니다. 포트별 `INPUT` 로그를 모아 네 값의 방문 여부를 세어 보세요. 반드시 관찰해야 할 조합은 고정 요청을 추가하거나 명시적인 완료 조건을 둡니다. [Accellera UVM 1.2 사용자 안내서의 팩토리와 시퀀스 설명](https://www.accellera.org/images/downloads/standards/uvm/uvm_users_guide_1.2.pdf)

## 19.3 가상 시퀀스와 물리 시퀀스 구분하기

[병렬 시퀀스 구현](../uvm/patterns.sv)에서 `parallel_sequence`는 `left`와 `right` 시퀀서 핸들을 받습니다. 부모는 `both.start(null)`로 시작하며 직접 버스 아이템을 전송하지 않습니다. 두 자식 시퀀스는 서로 다른 시퀀서에서 실행합니다. [Accellera UVM 1.2 사용자 안내서 4.7절](https://www.accellera.org/images/downloads/standards/uvm/uvm_users_guide_1.2.pdf#page=71)

```systemverilog
fork
  a.start(left, this);
  b.start(right, this);
join
```

`fork`는 두 작업을 동시에 시작할 수 있게 합니다. `this`는 하위 시퀀스에 부모를 전달합니다. `join`은 양쪽이 모두 끝날 때까지 기다립니다. 시퀀스 객체에는 실행 상태가 있으므로 한 객체를 두 곳에서 동시에 시작하지 않습니다. 자식 `port_sequence`는 `send`를 호출할 때마다 `native_op`를 새로 만들어 전송 순서를 정합니다.

| 포트별 인덱스 | 동작 | 기대하는 값 |
|---|---|---|
| 0, 1 | SCRATCH에 포트 표식을 쓰고 읽습니다. | 왼쪽 AAAA0101, 오른쪽 BBBB0202 |
| 2, 3 | 읽기 전용 ID에 쓴 뒤 읽습니다. | 쓰기 오류, 읽기 53495001 |
| 4 | 주소 2를 읽습니다. | 읽기 오류, 데이터 0 |
| 5~20 | 주소 0과 4를 번갈아 선택해 쓰고 읽습니다. | 쓰기·읽기 여덟 쌍, 매번 직전 쓰기와 일치 |

한쪽당 5 + 2 × 8 = 21건, 두 포트를 합치면 42건입니다. 포트별로 거부가 2건씩 발생해야 합니다. 프로토콜의 의도된 거부는 시험의 성공 조건입니다. UVM 오류 건수는 0이어야 합니다.

## 19.4 분석 FIFO와 시험 종료 조건

[버스 인터페이스](../labs/uvm/apb_link.sv)의 `observed` 클로킹 블록은 상승 에지 직전의 값을 읽습니다. `sel && en && ready`가 동시에 참일 때만 모니터가 발행합니다. 분석 포트의 `write()` 호출은 함수입니다. 연결된 FIFO의 `analysis_export`를 통해 전송을 넣으면 별도 태스크에서 `inbox.get(t)`로 데이터가 올 때까지 기다릴 수 있습니다. [Accellera UVM 1.2 클래스 참조의 uvm_tlm_analysis_fifo](https://www.accellera.org/downloads/standards/uvm)

포트가 전달하는 값은 객체 핸들입니다. 매번 같은 객체의 필드를 덮어쓰면 나중에 꺼낸 여러 항목이 모두 마지막 값을 가리킬 수 있습니다. 이 모니터는 매번 새 객체를 만들고, 오류 주입도 소비자 내부의 복사된 숫자만 바꿉니다. 분석 FIFO에는 크기 제한이 없으므로 긴 시험에서는 생산 속도가 소비 속도보다 빠른 동안 `used()`의 최대값을 기록하세요.

```systemverilog
phase.raise_objection(this);
both.start(null);
wait(first.count >= GOAL && second.count >= GOAL);
phase.drop_objection(this);
```

이 코드는 시퀀서 핸들을 이미 지정한 상태를 가정합니다. 마지막 요청이 끝나도 FIFO에 남은 관측이 있을 수 있습니다. 처리 건수까지 기다린 다음 종료를 허용합니다. `check_phase`에서는 정확한 건수, 비어 있는 FIFO, 불일치 0건 및 `seen=1111`을 요구합니다. `seen[{wr,err}]`의 비트 0부터 순서대로 정상 읽기, 거부 읽기, 정상 쓰기, 거부 쓰기입니다. 표본이 사라져 기다림이 끝나지 않으면 인터페이스의 상위 모듈에 있는 시간 제한이 시험을 중단합니다.

## 19.5 정상 시험과 고장 시험 대조하기

UVM 1.2를 지원하는 VCS 환경에서 저장소의 `sv-to-zebu` 폴더로 이동합니다. [실행 스크립트](../uvm/run.sh)는 시험마다 새 폴더에 설정, 컴파일 로그, 실행 로그를 보관합니다.

```bash
make uvm-patterns SEED=17
WIDE=1 make uvm-patterns SEED=17
INJECT=1 make uvm-patterns SEED=17
```

첫 두 명령은 정상 시험입니다. `INPUT`에서 타입이 `boundary_payload`에서 `payload`로 바뀌는지 확인합니다. 예상 표시는 `PATTERNS_OK left=21 right=21 seen=1111/1111`입니다. 실행기는 추가로 UVM_ERROR와 UVM_FATAL의 0건 요약과 실행 상태를 검사합니다. 여기서 적은 줄은 판정 기준입니다.

세 번째 명령은 의도한 실패입니다. 왼쪽 검사기의 인덱스 1에서 실제로 읽은 값의 최하위 비트만 반전합니다. `WORD_MISMATCH`가 가리키는 값은 AAAA0100, 기대값은 AAAA0101입니다. 명령은 실패로 끝나야 합니다. 컴파일 오류나 도구 미설치는 이 시험의 검출 근거가 될 수 없습니다.

다음 과제에서는 오른쪽만 한 쌍 더 보내세요. 기존 종료 조건이 잘못된 이유를 먼저 설명한 뒤 포트마다 예상 건수를 설정합니다. 마지막으로 분석 FIFO에서 세 번째 항목마다 두 클록을 더 기다리게 합니다. 종료 직전 처리 건수와 FIFO 잔량을 함께 확인해 느린 검사기가 마지막 응답을 놓치지 않는지 비교하세요.
