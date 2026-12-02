# CAN FD와 차량 통신 진단 | CAN FD Validation and Diagnostics

[학습 목차](../README.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [실시간 시스템과 복구](../기초와실무_core/17-실시간시스템과복구_realtime-and-recovery.md)

CAN FD에서 응용 프로그램의 수신 기록이 끊겼다면, 프레임이 선로에서 깨졌는지, 호스트가 전달하지 못했는지, 프로그램이 제시간에 값을 사용하지 못했는지를 구분합니다. 이 글의 관측 예는 격리된 교육용 회로의 계산과 저장된 가상 기록을 다룹니다.

## 하나의 프레임에서 속도가 달라지는 이유

CAN에서는 여러 노드가 하나의 버스를 공유합니다. 동시에 송신을 시작한 노드들은 중재 구간에서 자신이 내보낸 비트와 버스에서 읽힌 비트를 비교합니다. 같은 형식의 식별자끼리 경쟁할 때 처음 다른 자리에서 0을 보내는 쪽의 우성(dominant) 상태가 1을 보내는 쪽의 열성(recessive) 상태보다 우선합니다. 중재에서 진 노드는 송신을 멈추고 수신으로 돌아갑니다. 정상적인 중재 패배와 비트 오류는 구분합니다. [Bosch CAN FD 개요](https://www.bosch-semiconductors.com/products/ip-modules/can-protocols/can-fd/) · [ISO 11898-1:2024의 적용 범위](https://www.iso.org/standard/86384.html) · [TI 절연 CAN 설계 지침](https://www.ti.com/lit/an/slla486c/slla486c.pdf)

CAN FD는 데이터 필드에 최대 64바이트를 담습니다. BRS(Bit Rate Switch)를 사용하는 프레임은 구간에 따라 공칭 속도와 데이터 속도를 바꿉니다. BRS 비트의 샘플 지점에서 데이터 구간의 타이밍으로 넘어가고 CRC 구분자의 샘플 지점에서 공칭 타이밍으로 돌아옵니다. 따라서 ACK 쪽의 타이밍은 데이터 속도와 구분해 읽습니다. BRS를 쓰지 않는 CAN FD 프레임도 있습니다. [Bosch의 CAN FD 비트 타이밍 원문, 그림 1·3](https://www.bosch-semiconductors.com/media/ip_modules/pdf_2/papers/icc14_2013_paper_hartwich_1.pdf)

```mermaid
flowchart LR
  A["프레임 시작과 중재<br/>공칭 비트 타이밍"] --> B["BRS 샘플 지점"]
  B --> C["데이터와 CRC 시퀀스<br/>데이터 비트 타이밍"]
  C --> D["CRC 구분자의 샘플 지점"]
  D --> E["ACK·프레임 종료<br/>공칭 비트 타이밍"]
```

| 필드·관측 | 해석 | 혼동하기 쉬운 점 |
| --- | --- | --- |
| BRS | 이 프레임에서 데이터 구간에 별도의 비트 타이밍을 적용하는지 나타냅니다. | CAN FD 표시가 곧 속도 전환을 뜻하지는 않습니다. |
| DLC | 데이터 길이를 나타내는 4비트 코드입니다. FD에서 코드 9~15는 12·16·20·24·32·48·64바이트에 대응합니다. | Linux의 `canfd_frame.len`은 DLC 코드가 아니라 바이트 길이를 나타냅니다. |
| CRC | 프레임 오류를 발견하기 위한 검사값입니다. | CRC를 통과한 바이트가 응용에서 기대한 단위와 범위를 만족하는지는 별도로 확인합니다. |
| ACK | 송신 노드가 링크 수준에서 다른 노드의 확인을 관측하는 구간입니다. | ACK만으로 특정 응용 프로그램이 데이터를 받았거나 사용했다고 볼 수 없습니다. |

[보쉬 M_CAN 3.3.1의 CAN FD 동작과 DLC 표](https://www.bosch-semiconductors.com/media/ip_modules/pdf_2/m_can/mcan_users_manual_v331.pdf#page=69) · [Linux SocketCAN의 CAN FD 인터페이스](https://docs.kernel.org/networking/can.html)

## 계산 예제 · 비트 길이, 샘플 지점, 종단

컨트롤러는 한 비트의 시간을 여러 작은 단위인 tq(time quantum)로 나눕니다. 아래 표의 분주비는 하드웨어 레지스터 값이 아니라 실제로 클록을 나누는 비율입니다. 예를 들어 분주비가 4이고 기준 클록이 40 MHz라면 `tq = 4 ÷ 40 MHz = 100 ns`입니다. 비트 타임은 `(Sync + TSEG1 + TSEG2) × tq`이고, 샘플 지점은 `(Sync + TSEG1) ÷ 전체 tq` 위치에 있습니다. 여기서 TSEG1은 전파 구간과 첫 위상 보정 구간을 합쳐 표기한 것입니다. [Bosch M_CAN 비트 타이밍 설명](https://www.bosch-semiconductors.com/media/ip_modules/pdf_2/m_can/mcan_users_manual_v331.pdf#page=18)

| 40 MHz 기준의 가상 조건 | 실제 분주비 | Sync + TSEG1 + TSEG2 | 비트 시간·속도 | 샘플 지점 |
| --- | ---: | --- | --- | --- |
| 공칭 구간 | 4 | 1 + 15 + 4 = 20 tq | 2 µs, 500 kbit/s | 16/20 = 80%, 시작부터 1.6 µs |
| 데이터 구간 | 2 | 1 + 7 + 2 = 10 tq | 0.5 µs, 2 Mbit/s | 8/10 = 80%, 시작부터 0.4 µs |

샘플 지점이 모두 80%여도 물리적인 시간 여유는 다릅니다. 신호의 전파 지연, 트랜시버 지연, 클록 차이와 반사가 같은 시간 규모라면 더 짧은 비트에서 영향을 크게 받을 수 있습니다. TDC(Transmitter Delay Compensation)는 지원하는 컨트롤러에서 송신기가 자신의 전송 비트를 확인할 때 트랜시버 경로의 지연을 고려하는 기능입니다. 표의 숫자만으로 특정 컨트롤러나 네트워크의 타이밍 적합성을 판단할 수 없습니다. [Bosch의 TDC와 2차 샘플 지점 설명](https://www.bosch-semiconductors.com/media/ip_modules/pdf_2/papers/icc14_2013_paper_hartwich_1.pdf)

교육용으로 단순화한 무전원 회로에서 120 Ω 종단 두 개만 CAN_H와 CAN_L 사이에 병렬로 놓이면 등가 저항은 `1 ÷ (1/120 + 1/120) = 60 Ω`입니다. 종단은 선로 끝의 반사를 줄입니다. 실험용 회로를 판단할 때는 전원과 다른 회로 경로가 분리됐는지 확인하고, 문서의 회로와 기존 측정 기록을 대조합니다. 60 Ω이라는 등가값만으로 종단의 실제 위치나 동작 중의 파형은 알 수 없습니다. [TI 물리 계층 지침, 종단과 토폴로지](https://www.ti.com/lit/an/slla270/slla270.pdf)

## 선로와 호스트, 응용의 증거를 나눠 봅니다

| 관측 위치 | 무엇을 볼 수 있는가 | 다음으로 비교할 자료 |
| --- | --- | --- |
| 선로 또는 저장된 파형 | 차동 신호 모양, 에지의 위치, BRS 전후의 변화, 분석기가 해석한 프레임 | BRS 전후의 오류 분포와 각 구간의 설정 |
| CAN 컨트롤러 | 논리 상태, 송수신 오류 카운터, 드라이버가 제공하는 경우 최근 오류 종류 | 상태 전이가 시작된 시각, 이전 구간의 값, 드라이버와 트랜시버의 관측 |
| 호스트 드라이버와 SocketCAN | 인터페이스 상태·통계, 드라이버에 따라 수신 누락이나 오버런 | 같은 기간·같은 프레임 집합의 분석기 자료와 호스트 큐·필터 |
| 응용 프로그램 | 받은 바이트 수, 예상 형식, 값의 범위와 갱신 시한 | 실제 수신 시각과 사용 시각, 테스트에서 정한 유효 조건 |

TEC(Transmit Error Counter)와 REC(Receive Error Counter)는 컨트롤러의 송신·수신 오류 상태를 추적하는 값입니다. 에러 활성(error-active), 에러 수동(error-passive), 버스 오프(bus-off)는 CAN 프로토콜의 오류 격리 동작과 관련됩니다. 버스 오프는 컨트롤러가 오류로 통신 참여를 중단한 상태입니다. 누적 버스 오류 통계나 최근 오류는 컨트롤러의 상태 카운터와 집계 방식이 다릅니다. 동일한 구간을 비교하고, 드라이버가 노출하는 필드와 컨트롤러 문서의 읽기 효과를 확인합니다. 예를 들어 M_CAN의 일부 오류 기록 필드는 읽힐 때 초기화됩니다. [Bosch M_CAN 3.3.1 오류 카운터와 상태 설명](https://www.bosch-semiconductors.com/media/ip_modules/pdf_2/m_can/mcan_users_manual_v331.pdf#page=26) · [Linux SocketCAN 상태·통계](https://docs.kernel.org/networking/can.html)

승인된 교육용 환경에서 이미 준비된 CAN 인터페이스의 상태·통계를 읽는 명령입니다. 필드는 지원하는 드라이버와 인터페이스 설정에 따라 달라집니다.

```sh
ip -details -statistics link show dev can0  # 설정된 인터페이스의 상태, 비트 타이밍과 누적 통계를 조회합니다.
```

## 연습 · 저장된 기록으로 다음 조사 위치 고르기

가상의 세 구간에서 같은 교육용 프레임 집합을 세었습니다. 분석기는 프레임 형식이 유효한 건수, 호스트는 전달 건수, 응용 프로그램은 읽은 건수와 기한 내 사용 가능한 건수를 기록했습니다. 어떤 프레임을 집계에 포함할지, 중복은 어떻게 처리할지, 서로 다른 시계의 기록을 비교할 수 있는지 먼저 정합니다.

```python
runs = {  # 각 행은 데이터 구간 오류 수와 분석기·호스트·응용 수신·유효 건수입니다.
    "A": (20, 80, 80, 80, 80),  # 물리 또는 컨트롤러 구간에서 오류 신호가 보입니다.
    "B": (0, 100, 92, 92, 92),  # 분석기와 호스트에서 집계한 건수가 다릅니다.
    "C": (0, 100, 100, 100, 83),  # 수신은 같지만 시간·내용 조건을 만족한 건수가 줄었습니다.
}

for name, (data_errors, wire, host, app, fresh) in runs.items():  # 같은 구간의 값을 함께 읽습니다.
    checks = []  # 원인으로 확정하지 않고 비교할 구간을 모읍니다.
    if data_errors:  # 데이터 구간에서 컨트롤러의 오류 기록이 있는지 봅니다.
        checks.append("DATA_TIMING")  # FD의 데이터 타이밍과 파형을 확인합니다.
    if wire != host or host != app:  # 전달 경계마다 같은 집합의 건수가 같은지 확인합니다.
        checks.append("DELIVERY_PATH")  # 수신 필터·큐·프로그램의 경계를 대조합니다.
    if app != fresh:  # 응용이 도착 뒤에 제외한 건수가 있는지 확인합니다.
        checks.append("APP_CONTRACT")  # 시간·길이·값의 조건을 따로 읽습니다.
    print(name, ",".join(checks) or "NO_FLAG")  # 후보 구간을 표시합니다.
```

```text
A DATA_TIMING
B DELIVERY_PATH
C APP_CONTRACT
```

A처럼 데이터 구간의 오류가 증가하면 공칭과 데이터 구간의 설정을 따로 확인하고, 파형의 BRS 경계 전후를 비교합니다. B는 필터 조건이나 관측 경계의 차이일 수도 있으므로 호스트 누락을 확정하기 전에 같은 집합을 세었는지 봅니다. C는 프레임을 받았다는 사실과 올바른 값을 기한 내 사용했다는 결과의 차이입니다. 가상 분류기는 조사 위치를 골라 줍니다. 실제 원인은 각 지점의 추가 증거로 확인합니다.

## 리셋 뒤에는 복구의 기준을 따로 확인합니다

버스 오프에서 돌아왔다는 컨트롤러 상태만으로 서비스 복구를 판정하지 않습니다. 제품에서 정한 복구 정책이 있다면 상태 전이와 원인이 남았는지, 오류가 반복되는 동안 다시 실패한 사실을 구분했는지, 새 입력이 요구된 갱신 시간과 형식을 만족하는지 차례로 확인합니다. 리셋 전 데이터가 큐에 남았다면 새 상태에서 받아들여도 되는지 응용 계약에 따릅니다. 담당 제품의 정책을 재현하는 교육용 모델에서는 컨트롤러의 상태 복귀, 새 데이터 도착, 응용의 정상 판정을 서로 다른 시각으로 기록합니다. [CAN ACK와 복구 정책 사례](../../설계와검증사례_engineering-cases/CAN의ACK와복구정책_can-recovery-policy.md) · [CAN 수신값의 형식과 신선도 사례](../../설계와검증사례_engineering-cases/CAN수신값의형식과신선도_can-payload-contract.md)

## English summary

CAN FD can use separate nominal and data bit timing inside one frame. A fixture calculation explains sample points and termination. Offline records separate controller errors, host delivery, and application validity, with distinct checks for recovery after a controller fault.
