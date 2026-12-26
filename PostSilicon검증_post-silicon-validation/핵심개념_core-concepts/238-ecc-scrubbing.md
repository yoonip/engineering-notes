# 238. Memory RAS & Scrubbing — CE·UE·patrol·poison

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

memory RAS는 memory에서 발생하는 오류를 검출·정정·보고하고 영향 범위를 관리하는 mechanism과 policy를 포함한다. scrubbing은 지원 system에서 memory를 주기적으로 읽어 correctable error를 처리하는 등 누적 오류 위험을 줄이는 데 활용될 수 있다.

## 2. 내부 구조와 동작

```text
Memory access / scrub engine → ECC decode → CE correction or UE report → Update/log/poison → OS recovery
```

- demand scrub과 patrol scrub은 일반 access에 관련된 정정/writeback 또는 별도 background scan 등 구현에 따라 다르게 정의될 수 있다. ECC correction이 자동으로 physical memory update를 의미하지는 않는다.
- correctable error(CE)와 uncorrectable error(UE)는 ECC code의 보장 범위 및 system severity policy를 반영한다. poison은 오류가 있는 data의 전파를 표시하거나 제한하는 mechanism에 관련된다.
- scrub rate는 error exposure와 bandwidth/power overhead의 tradeoff를 가질 수 있다. error address translation과 DIMM/channel/row localization은 platform 정보가 필요하다.

## 3. 세 가지 이해 사례

1. 단일 bit 오류가 정정되었더라도 같은 codeword에 추가 오류가 누적되지 않도록 지원 scrub 정책을 고려한다.
2. CE count가 특정 memory region에서 반복 증가한다면 sample, address, syndrome 및 workload/temperature와의 관계를 분석한다.
3. UE 이후 OS가 page를 offline하거나 오류를 전달하는 가상 경우는 platform과 OS 정책에 따라 달라진다.

## 4. 실무에서 보는 증거와 오류 판단

ECC mode/codeword, CE/UE, address validity, syndrome, scrub configuration/rate, poison, memory-controller log 및 OS disposition을 기록한다.

## 5. 면접에서 설명하기

**질문:** ECC가 enabled이면 메모리 scrub이 반드시 활성화되는가?

**답:** 아니다. ECC와 scrub 지원·설정·정책은 각각 확인해야 한다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [39-ecc-ras](39-ecc-ras.md) · [119-secded](119-secded.md) · [65-ras](65-ras.md)

- <https://docs.kernel.org/driver-api/edac.html>
- <https://docs.kernel.org/admin-guide/ras.html>

[전체 개념 목차](README.md)
