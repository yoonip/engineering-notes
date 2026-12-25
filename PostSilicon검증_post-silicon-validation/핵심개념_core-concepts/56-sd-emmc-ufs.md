# 56. SD·eMMC·UFS — 플래시 기반 저장장치

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

비휘발성 flash storage를 host가 logical block 또는 command interface로 사용하는 제품·규격이다. SD는 removable 카드 형태가 일반적이고 eMMC와 UFS는 embedded storage에 널리 쓰인다. 각 interface와 내부 controller는 구분한다.

## 2. 구조와 흐름

```text
Host block I/O → Protocol controller → Managed flash controller/FTL → NAND → Data / status
```

- SD 및 eMMC는 명령·데이터 기반의 interface와 card/device 초기화 과정이 있다. bus width, voltage, speed mode 및 tuning 조건은 세대와 지원 기능에 따른다.
- UFS는 MIPI M-PHY/UniPro 기반의 직렬 연결과 command/queue 구조를 사용한다. eMMC와 UFS의 protocol·전송 구조를 동일하게 보지 않는다.
- managed flash의 FTL은 logical-to-physical mapping, wear leveling, garbage collection, bad-block 관리 등을 담당할 수 있다. host의 logical block 주소는 NAND cell의 직접 주소와 다르다.

## 3. 이해를 돕는 사례

1. logical block 100을 다시 기록해도 내부에서 같은 NAND physical page를 덮어쓰는 방식일 필요는 없다.
2. storage가 부팅 중 인식되어도 고속 mode 전환이나 tuning 이후에만 오류가 발생할 수 있다.
3. write 완료와 예상한 영속성은 동일하지 않을 수 있다. cache flush, power-loss 조건 및 device의 명시적 보장 범위를 구분한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- device ID, negotiated mode, command response, block address, transfer size, latency, retry, readback 및 power-loss 관련 정책을 기록한다.
- 개념 문서의 예시를 실제 저장장치의 destructive write 또는 erase에 사용하지 않는다.

## 5. 스스로 설명하기

**질문:** SD와 eMMC는 단순히 동일 NAND flash의 포장 형태만 다른가?

**답:** 아니다. interface와 초기화·지원 기능·제품 구성도 다를 수 있으며 내부 flash controller의 동작을 host가 직접 제어하는 것은 아니다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [24-root-filesystem](24-root-filesystem.md) · [32-spi-qspi](32-spi-qspi.md) · [57-nvme](57-nvme.md)

- [SD Association](https://www.sdcard.org/)
- [JEDEC standards](https://www.jedec.org/standards-documents)
- [MIPI UniPro](https://www.mipi.org/specifications/unipro)

[전체 개념 목차](README.md)
