# 20. UVM RAL로 레지스터의 기대값과 실제 상태 비교하기

제어 프로그램이 SCRATCH에 어떤 값을 썼지만 검증 환경의 레지스터 모델은 그 동작을 모른다고 가정합니다. 장치가 정확히 응답해도 다음 비교는 실패할 수 있습니다. 이번에는 레지스터 계층인 RAL(Register Abstraction Layer)을 통해 요청을 만들고, 모델 밖에서 보낸 요청도 버스 모니터로 관찰해 모델에 반영합니다.

## 20.1 원하는 값, 미러 값, 실제 값 구분하기

[전체 구현](../uvm/registers.sv)의 `register_test.run_phase`부터 읽으세요. CONTROL의 초기값은 0입니다. 소프트웨어가 0x81을 설정하려고 합니다. 다음은 정상 동작을 가정한 예측표입니다.

| 순서 | 원하는 값 `get()` | 미러 `get_mirrored_value()` | DUT 저장값 | 이번 버스 접근 |
|---|---|---|---|---|
| 하드웨어와 모델을 각각 리셋 | 0 | 0 | 0 | 없음 |
| `mirror(status, UVM_CHECK)` | 0 | 0 | 0 | 읽기 한 번 |
| `set(32'h81)` | 81 | 0 | 0 | 없음 |
| 첫 `update(status)` 완료 | 81 | 81 | 81 | 쓰기 한 번 |
| 두 번째 `update(status)` | 81 | 81 | 81 | 없음 |

`get()`은 모델에 설정된 목표값을 조회합니다. `get_mirrored_value()`는 모델이 현재 장치에 있다고 믿는 값을 보여 줍니다. 둘 다 실제 버스 읽기를 수행하지 않습니다. `read()`는 접근을 실행하고 관측값을 돌려줍니다. `mirror(UVM_CHECK)`는 읽기 전에 갖고 있던 미러 값과 읽어 온 값을 비교합니다. 실제 코드에서는 첫 번째 인수로 `status`를 넘깁니다. [Accellera UVM 1.2 레지스터 모델과 클래스 참조](https://www.accellera.org/downloads/standards/uvm)

`model.reset()`도 실제 리셋 핀을 구동하지 않습니다. 이 시험은 [상위 모듈](../labs/uvm/apb_link.sv)이 리셋을 해제할 때까지 기다린 뒤 모델을 초기화합니다. 리셋 도중 버스 전송이 허용되는 IP라면 진행 중인 요청 처리 규칙과 모니터의 초기화 시점을 별도로 정합니다.

## 20.2 필드에서 주소표까지 만들기

[모델 정의](../uvm/registers.sv)의 `word_reg`는 32비트 레지스터 하나와 전체 폭을 차지하는 `value` 필드를 갖습니다. `peripheral`은 세 레지스터를 생성해 하나의 주소표에 등록합니다.

```systemverilog
default_map = create_map("apb", 0, 4, UVM_LITTLE_ENDIAN, 1);
control = add_word("control", 0, "RW", 0);
scratch = add_word("scratch", 4, "RW", 0);
ident   = add_word("ident",   8, "RO", 32'h5349_5001);
lock_model();
```

`create_map`의 인수는 이름, 기준 주소, 버스 한 번의 데이터 폭을 바이트로 나타낸 값, 엔디언, 바이트 주소 사용 여부입니다. 이 장치에서는 한 워드가 4바이트이므로 두 번째 워드의 오프셋이 4입니다. `add_word`는 이 예제에서 작성한 함수입니다. 레지스터를 만든 뒤 소속 블록을 연결하고, 필드를 구성하고, 주소표에 등록해 핸들을 반환합니다. `lock_model()` 이후에는 주소를 보고 해당 레지스터를 찾을 수 있습니다.

```systemverilog
value.configure(this, 32, 0, rights, 0, uvm_reg_data_t'(reset_value), 1, 0, 0);
```

왼쪽부터 부모, 필드 폭, 최하위 비트 위치, 접근 정책, 하드웨어가 독립적으로 값을 바꿀 수 있는지, 리셋값, 리셋값의 유효 여부, 랜덤화 허용, 독립 접근 가능 여부입니다. 이 예제는 전체 워드만 접근합니다. 하드웨어가 자체적으로 갱신하는 상태 비트에는 실제 갱신 조건을 고려한 예측 규칙이 필요합니다.

## 20.3 어댑터의 양방향 변환

`reg2bus`는 주소와 방향, 쓰기 값을 [공통 버스 패키지](../uvm/bus_pkg.sv)의 `bus_item`으로 변환합니다. 주소가 32비트보다 크면 상위 비트가 잘리기 전에 중단합니다. `bus2reg`는 완료된 객체를 넘겨받아 버스 동작의 상태를 해석합니다.

| 항목 | 예제의 선택 | 이유 |
|---|---|---|
| `supports_byte_enable` | 0 | 이 APB3 주변장치에는 바이트 마스크 신호가 없습니다. |
| `provides_responses` | 0 | 드라이버가 원래 요청 객체의 `rdata`와 `err`를 채운 뒤 `item_done()`을 호출합니다. |
| 쓰기 데이터 | `t.wdata` | 예측기가 실제 저장하려던 값을 알아야 합니다. |
| 읽기 데이터 | `t.rdata` | 읽기 응답은 완료 시점의 출력에서 얻습니다. |
| 상태 | 오류는 `UVM_NOT_OK`, 정상 읽기의 미정 값은 `UVM_HAS_X` | 상태와 숫자 비교를 분리합니다. |

`apb_master`에서 `fork ... join`을 쓰는 이유를 확인하세요. 한 갈래는 `vif.transfer`로 버스를 구동합니다. 다른 갈래는 완료 에지의 `observed`에서 응답을 저장합니다. 전송 태스크는 선택 신호를 내린 뒤 반환합니다. 그 뒤에 조합 출력 `PRDATA`를 읽으면 값이 0으로 돌아갔을 수 있습니다. 두 갈래가 모두 끝난 뒤에만 시퀀서로 완료를 알립니다.

드라이버가 별도 응답 객체를 전달하는 구조로 바꾸려면 어댑터의 응답 설정, 요청과 응답의 ID 연결 및 응답이 도착하는 큐를 함께 변경해야 합니다. 설정 한 곳만 바꾸면 응답을 기다리다가 멈출 수 있습니다.

## 20.4 요청 경로와 예측 경로 연결하기

```text
model.write → map → reg2bus → sequencer → driver → APB
                                                      |
model.mirror value ← predictor ← accepted ← filter ← monitor
```

```systemverilog
model.default_map.set_sequencer(agent.sqr, adapter);
model.default_map.set_auto_predict(0);
predictor.map = model.default_map;
predictor.adapter = adapter;
agent.monitor.observed.connect(gate.analysis_export);
gate.accepted.connect(predictor.bus_in);
```

첫 줄은 레지스터 모델에서 발생한 동작을 실제 버스에 전달할 경로를 지정합니다. 다음 세 줄은 명시적 예측을 구성합니다. 모니터가 관찰한 거래를 예측기가 주소표와 어댑터를 이용해 해석하고 모델에 반영합니다. 같은 작업을 자동 예측으로도 처리하면 부작용이 있는 필드를 두 번 갱신할 위험이 있습니다. [Accellera UVM 1.2 사용자 안내서의 명시적 예측](https://www.accellera.org/images/downloads/standards/uvm/uvm_users_guide_1.2.pdf#page=131)

마지막 두 줄 사이에 둔 `response_filter`의 역할도 중요합니다. 이 장치는 오류 응답이 발생하면 저장 상태를 유지합니다. 그래서 오류 응답은 따로 집계하고 성공한 동작만 예측기에 넘깁니다. 여기서 쓰기 거부가 정당했는지는 `native_op`가 사전에 정한 응답과 실제 응답을 비교합니다. 예측기의 입력을 제한하면서 오류 시험까지 사라지는 일을 막습니다.

## 20.5 열 번의 전송을 추적하기

[시험 본문](../uvm/registers.sv)의 숫자 주석과 다음 표를 같이 보세요. `gate.total`은 실제 완료 전송만 셉니다.

| 전송 | 자극 | 확인할 조건 |
|---|---|---|
| 1, 2 | CONTROL 초기값 읽기와 update | 두 번째 update까지 합쳐 전송이 두 번입니다. |
| 3, 4 | SCRATCH에 01020304를 쓰고 읽기 | 실제 읽기 값이 01020304입니다. |
| 5 | 일반 버스 시퀀스로 SCRATCH에 CA11AB1E 쓰기 | 모델의 쓰기 함수를 통하지 않아도 미러가 CA11AB1E가 됩니다. |
| 6 | SCRATCH 미러 검사 | 미러와 실제 데이터가 같습니다. |
| 7 | ID 읽기 | 실제 데이터가 53495001입니다. |
| 8, 9 | ID 쓰기와 미정의 주소 12 읽기 | 둘 다 거부되고 예측기에 전달되지 않습니다. |
| 10 | ID 미러 검사 | 거부된 쓰기 이후에도 ID를 유지합니다. |

읽기 전용 레지스터에 대한 금지 쓰기를 일반 버스 시퀀스로 보내는 이유가 있습니다. RAL의 접근 권한에 따라 요청이 버스에 나가기 전에 제한될 수 있습니다. 실제 DUT가 잘못된 접근을 거부하는지 시험하려면 버스에서 해당 요청과 오류 응답을 직접 관찰해야 합니다.

## 20.6 예측 하나를 빠뜨려 보기

```bash
make uvm-ral SEED=17
INJECT=1 make uvm-ral SEED=17
```

정상 시험에서 [실행기](../uvm/run.sh)는 `RAL_OK total=10 rejected=2 forwarded=8`과 오류·치명 오류가 없는 요약을 요구합니다. 이상이 없으면 실행 이름과 시드를 `verdict.txt`에 기록합니다.

두 번째 시험은 5번 쓰기가 실제로 완료됐지만 예측기로 향하는 통지만 사라진 상황을 만듭니다. 이때 DUT에는 CA11AB1E가 저장되고 미러에는 01020304가 남아 있어야 합니다. 일반 쓰기 직후 `MIRROR_DIFF`를 확인하세요. 6번 읽기가 다시 미러를 갱신할 수 있으므로 6번 이후 값만 검사해서는 최초 원인을 놓칩니다. 이 오류 주입 시험의 명령은 실패로 끝나야 합니다.

다음 과제로 CONTROL을 두 필드로 나누어 보세요. 비트 0을 enable, 비트 31~1을 나머지 설정값으로 둡니다. 먼저 전체 워드에 0xA4를 쓴 뒤 enable만 1로 설정하고 레지스터의 `update`를 호출합니다. 전체 읽기 값이 0xA5이고 상위 비트가 그대로여야 합니다. 필드의 `set` 시점과 실제 쓰기 완료 시점의 미러를 각각 기록하고, 갱신 전에 모델 밖에서 다른 쓰기가 들어오면 어떤 값이 유지되어야 할지 추가로 설계하세요.
