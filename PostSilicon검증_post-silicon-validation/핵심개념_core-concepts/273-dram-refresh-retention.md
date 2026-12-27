# 273. DRAM Refresh & Retention — 셀 전하 보존과 온도

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DRAM cell은 저장된 전하가 시간에 따라 감소할 수 있어 refresh가 필요하다. retention time은 cell과 환경에 따라 달라질 수 있으며 memory controller 및 DRAM은 규격상 요구되는 refresh 정책을 준수해야 한다.

## 2. 내부 구조와 동작

```text
Stored charge → Leakage over time → Periodic refresh → Data retention under specified conditions
```

- refresh interval과 refresh command가 memory operation을 제한하는 시간은 서로 다른 timing 개념이다. all-bank/per-bank 및 temperature-dependent refresh 등의 지원 여부는 generation에 따른다.
- self-refresh에서는 DRAM 내부가 정의된 방식으로 refresh를 유지할 수 있다. 진입/이탈 timing, power supply 조건 및 controller context restore를 확인한다.
- retention failure와 read/write timing error, ECC correction 및 address path 오류는 동일 증상으로 나타날 수 있다. pattern과 dwell, temperature, controller state를 분리한다.

## 3. 세 가지 이해 사례

1. 가상 pattern을 기록한 후 즉시 읽기는 PASS지만 긴 idle 이후 mismatch가 생기면 retention, self-refresh exit 및 software cache 가설을 비교한다.
2. 온도 상승에 따라 refresh 정책이 변경되는 시스템에서는 정상적인 bandwidth 변화도 나타날 수 있다.
3. resume 뒤 특정 address range만 오류가 발생하면 유지된 memory 영역과 초기화/overwrite된 영역을 구별한다.

## 4. 실무에서 보는 증거와 오류 판단

memory part, refresh mode/timing, actual temperature, dwell, low-power state, ECC/error location, expected retention range 및 readout 조건을 기록한다. 실제 refresh 설정을 위험하게 변경하지 않는다.

## 5. 면접에서 설명하기

**질문:** Refresh가 있으면 데이터가 무한히 보존되는가?

**답:** 아니다. 정해진 전원·온도·refresh 조건에서의 retention이며 DRAM은 휘발성 memory다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [115-dram-bank-scheduling](115-dram-bank-scheduling.md) · [153-power-states](153-power-states.md) · [157-thermal-characterization](157-thermal-characterization.md)

- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
