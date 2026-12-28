# Intel 기술 리뷰 VI-E — BMC·Redfish·Platform Telemetry·Crash Evidence·서버 운영 신뢰성

2026-12-28 기준. Intel 서버 관리 관련 공개 자료 및 DMTF 표준 자료를 기반으로 한 독립 설계/검증 리뷰. 보안은 정상적인 management-plane 보호와 승인된 운영 요구사항만 다룬다. 실제 BMC, management network, 서버 firmware에는 접속하거나 변경하지 않았다.

## 1. 제품과 유지보수의 상태

Intel의 server management 소개 [B1]는 integrated BMC, Redfish, IPMI, KVM 및 crash health collection을 설명한다. 그러나 과거 Intel Data Center Manager(DCM)를 현재 유지보수 제품이라고 주장하면 안 된다. [B2]의 2024-10-11 검토 문서는 DCM이 단종되었고 다운로드되지 않는다고 안내한다. AMI는 2023-10-17 개발·판매·지원의 이전 계약을 발표했다 [B3].

Intel-BMC/OpenBMC 공개 fork [B4]는 더 이상 Intel이 유지보수하지 않음을 공지한다. 이는 해당 fork의 상태이지 OpenBMC upstream 전체의 상태가 아니다. 보관된 코드와 현재 지원되는 server firmware는 구분한다. 실제 Intel CPU가 들어갔다고 motherboard, BMC chip, BIOS 및 관리 API가 모두 Intel 개발이라는 뜻은 아니다.

| 구성 | 주체/역할 |
|---|---|
| Xeon CPU | workload execution |
| motherboard/BMC | platform OEM or approved firmware vendor |
| Redfish | DMTF의 management interface 표준 |
| OpenBMC | upstream open-source firmware ecosystem |
| legacy Intel-BMC fork | 유지보수 중단, 참조용 |
| Intel DCM | 단종, 관리 도구 지원 경로 별도 확인 |

## 2. In-band와 out-of-band 관리

In-band는 host OS 및 driver/agent를 통한 관측. Out-of-band는 BMC 같은 독립적인 관리 controller의 관측 및 관리 기능이다. BMC가 host boot 실패 상황에도 일부 telemetry를 제공할 수 있지만 standby power, management network, firmware 및 sensor visibility가 정상이어야 한다.

```mermaid
flowchart TD
  U[Authorized management service] --> B[BMC / management controller]
  B --> S[Sensors and platform inventory]
  B --> F[Approved platform firmware interfaces]
  B --> L[Event and crash logs]
  H[Host CPU and OS] --> A[Host agent / kernel telemetry]
  A --> C[Evidence correlation]
  L --> C
  S --> C
```

이 그림은 신뢰 경계와 관측 계층의 개념도다. 실제 management access 절차나 privileged commands를 제공하지 않는다. BMC 독립성은 host의 모든 failure를 감지한다는 뜻이 아니다. management network의 least privilege, isolation, vendor-supported updates, certificate/credential lifecycle 및 authorized access policy가 필요하다.

## 3. Redfish data model의 엔지니어링 의미

Redfish는 DMTF의 표준화된 management resource 표현을 제공한다 [B5]. 구현별 schema version, resource availability, OEM extensions, permissions 및 supported actions가 다르다. API의 존재를 모든 OEM에서 동일한 field 및 기능이 제공된다는 의미로 해석하지 않는다.

| resource concept | 정보 | 검증 |
|---|---|---|
| system | server identity, state | actual BOM correlation |
| chassis | enclosure and environment | sensor location/scope |
| manager | controller and version | support lifecycle |
| inventory | CPU/DIMM/storage/device | exact part and serial |
| event/log | health and timestamps | event completeness |
| telemetry | sampled readings | units, source, stale samples |

DMTF developer hub는 public mockups 및 schema index를 제공한다. 본 분석의 실습은 실제 BMC 접근 없이 synthetic resource records 또는 public mock data의 parsing/validation에 한정한다.

## 4. Telemetry, stale data, scope

센서 value만 저장하면 잘못된 의사결정을 할 수 있다. sensor ID, unit, time, validity, source domain, update interval, accuracy/uncertainty, warning threshold version이 필요하다. stale data를 정상 current value로 간주하지 않는다.

MODEL: 센서 A가 12:00:00에 70°C, 센서 B가 12:00:02에 75°C를 읽었다고 해도 2초 차이의 온도 상승이라고 할 수 없다. 서로 다른 sensor의 location 및 calibration이 다르기 때문이다.

Sampling의 한계: 1Hz snapshot은 10ms transient를 놓칠 수 있다. 이 사실만으로 transient가 존재했다고 주장하지 않는다. rail oscilloscope, package energy counter, server input meter, BMC thermal sensor는 관측 대상·대역폭이 다르다.

### 4.1 시간 상관 분석

독립 clock A/B의 timestamp error bounds가 ±5ms와 ±10ms라면 단순 worst-case pairwise alignment uncertainty는 ±15ms이다. 두 사건의 timestamp 차이가 8ms라면 그 순서를 확정하기 어렵다. 시간 동기화 방식과 clock offset drift를 기록한다.

| timestamp | source | uncertainty | event |
|---|---|---|---|
| 10.000s | host | ±5ms | workload issue observed |
| 10.008s | BMC | ±10ms | thermal alert |

위 합성 기록에서 실제 원인이 thermal이라고 결론내리지 않는다. power/temperature/workload, firmware, OS log를 같은 run ID와 함께 조사한다.

## 5. Crash evidence: reset 전에 무엇을 남길 것인가

[B1]의 Intel server management 설명은 crash 시 시스템 정보 수집을 위한 autonomous debug 기능을 소개한다. 지원되는 제품과 firmware에 의존하며 crash dump 형식과 access policy는 제품별 확인이 필요하다. 실제 private dump decoder 또는 debug register access를 추측하지 않는다.

```mermaid
flowchart TD
  E[Observed failure] --> P[Preserve authorized logs and run identity]
  P --> C[Correlate host and management telemetry]
  C --> Q{Evidence sufficient?}
  Q -- No --> H[HOLD and approved diagnosis]
  Q -- Yes --> R[Review and approved recovery]
  R --> T[Known-good regression]
  T --> A[Review failure and recovery separately]
```

Recovery 후 PASS는 최초 failure가 없었다는 뜻이 아니다. 모든 attempt의 상태, configuration, partial artifacts 및 recovery result를 유지한다. 사전 승인 없는 reset, power cycle 또는 firmware update는 수행하지 않는다.

## 6. Synthetic telemetry schema 예제

```json
{
  "run_id": "LAB-MODEL-001",
  "sample_id": "temp-0001",
  "source": "synthetic_bmc",
  "time_ms": 10008,
  "uncertainty_ms": 10,
  "metric": "example_temperature",
  "unit": "C",
  "value": 75,
  "validity": "valid",
  "device_id": "synthetic-device",
  "firmware": "not_applicable"
}
```

실제 BMC data나 고객의 serial/credential을 포함하지 않는다. schema version, metric type 및 numeric finite validation을 적용한다. missing/null과 0은 다르다.

## 7. Platform qualification (16개)

| ID | 시험 | evidence |
|---|---|---|
| B01 | actual CPU/board/BMC inventory | approved configuration |
| B02 | supported firmware lifecycle | version and vendor support |
| B03 | schema and capabilities | supported resource coverage |
| B04 | host vs BMC sensor mapping | source, scope and units |
| B05 | sensor calibration correlation | measurement uncertainty |
| B06 | timestamps | offset and uncertainty |
| B07 | stale data | correct validity handling |
| B08 | missing telemetry | explicit unavailable status |
| B09 | normal authorized access | policy conformance evidence |
| B10 | health event collection | completeness and IDs |
| B11 | approved simulated host failure | evidence retained |
| B12 | recovery lifecycle | known-good regression |
| B13 | approved update review | compatible signed artifacts |
| B14 | alert aggregation | duplicate handling |
| B15 | service availability | defined metrics and exposure |
| B16 | fleet traceability | lot/serial/version correlation |

PROPOSED. 실제 server firmware/Redfish access 또는 보안 취약점 시험을 진행하지 않았다. 제품화에서는 management stack도 데이터 path와 마찬가지로 versioned qualification 대상이다.

## 출처
- [B1 Intel server management](https://www.intel.com/content/www/us/en/server-management/intel-server-management.html)
- [B2 Intel DCM support note](https://www.intel.com/content/www/us/en/support/articles/000057534/server-products.html)
- [B3 AMI DCM transition announcement 2023-10-17](https://www.prnewswire.com/news-releases/ami-to-drive-intel-dcms-future-and-broaden-manageability-solutions-for-sustainable-data-centers-301956771.html)
- [B4 Intel-BMC legacy repository maintenance notice](https://github.com/Intel-BMC/openbmc)
- [B5 DMTF Redfish developer hub and mockups](https://redfish.dmtf.org/)

확인일 2026-12-28. 구형 도구의 public download와 support status를 구분했다.
