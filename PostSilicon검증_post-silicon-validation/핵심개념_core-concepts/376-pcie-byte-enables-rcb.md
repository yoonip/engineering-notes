# 376. PCIe Byte Enable & Read Completion Boundary — 유효 byte와 응답 분할

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe request의 address와 length만으로 모든 payload byte가 유효한 것은 아니다. first/last byte enable과 read completion의 boundary 조건은 실제 읽고 쓰는 byte 범위와 completion 분할을 해석하는 데 중요하다.

## 2. 내부 구조와 동작

```text
Request address/length + byte enables → Target memory operation → Completion chunks / byte count → Reassemble valid bytes
```

- first/last DWORD byte enable은 해당 request type에서 시작·끝 DWORD의 유효 byte lane을 표현할 수 있다. length의 단위와 규격의 특수 조건을 구분한다.
- Read Completion Boundary(RCB)는 지원되는 read completion 분할의 정렬 관련 제약에 관여한다. MPS, remaining byte count 및 lower address 등 별도 field도 함께 해석해야 한다.
- scoreboard는 requested valid bytes, tag/requester identity, completion order 및 total returned bytes를 matching한다. padding이나 invalid byte를 유효 payload에 포함하지 않는다.

## 3. 세 가지 이해 사례

1. 가상의 DWORD에서 byte enable 0011은 bit 0이 lowest-address byte를 나타내는 규칙 아래 첫 두 byte를 선택한다.
2. read 요청 하나가 두 개의 completion으로 나뉘어도 전체 유효 byte와 address sequence가 맞으면 정상일 수 있다.
3. byte enable을 무시한 register write는 인접 field를 예상과 다르게 바꿀 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

request type, address/length units, first/last byte enable, RCB/MPS, completion tag/byte count/lower address 및 실제 data comparison을 확인한다.

## 5. 면접에서 설명하기

**질문:** PCIe length field가 1이면 언제나 유효 data가 정확히 4 byte인가?

**답:** 아니다. DWORD length와 byte enable, 해당 request 규칙을 함께 해석해야 한다.

## 6. 관련 개념과 참고 자료

[130-pci-bar](130-pci-bar.md) · [132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [133-pcie-completions](133-pcie-completions.md) · [351-pcie-mps-mrrs](351-pcie-mps-mrrs.md)

- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
