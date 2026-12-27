# 358. SD/eMMC Tuning & RPMB — 데이터 timing과 보호 저장소

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SD 및 eMMC는 지원되는 high-speed mode에서 timing 조정(tuning) 절차를 사용해 host/target의 data sampling 조건을 맞출 수 있다. RPMB(Replay Protected Memory Block)는 지원되는 storage device에서 authenticated access와 replay protection에 관련된 영역이다.

## 2. 내부 구조와 동작

```text
Device init → Negotiate supported mode → Timing tuning → Data transfer | Authorized RPMB protocol → Protected storage operations
```

- high-speed mode 및 tuning sequence, sampling point, voltage/bus width 설정은 SD/eMMC generation 및 device capability에 따른다. 모든 mode에서 동일한 training을 수행하지 않는다.
- tuning PASS는 해당 조건에서 sampling 설정을 찾았다는 의미이며 data integrity, temperature variation, resume 및 long-term error는 별도 확인한다.
- RPMB는 일반 filesystem partition과 다른 접근·authentication/counter semantics를 가질 수 있다. key provisioning은 비가역적일 수 있으므로 개념 설명에서는 실행하지 않는다.

## 3. 세 가지 이해 사례

1. 저속 mode에서는 정상이나 특정 high-speed mode에서 CRC 오류가 생기면 tuning, clock, signal integrity 및 power 조건을 비교한다.
2. resume 이후 timing 설정이 복원되지 않으면 최초 access가 실패할 수 있다.
3. RPMB에서 authentication/counter 오류가 발생한 경우 일반 block I/O error와 구분하여 지원 policy 및 identity를 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

device/generation, mode/bus width/clock, tuning result, CRC/timeout, power/reset transition, RPMB capability 및 documented auth/status를 분리한다. 실제 key 설정·매체 수정은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** RPMB는 단순히 비밀번호로 보호된 일반 파일인가?

**답:** 아니다. 지원 storage의 별도 authenticated/replay-protected access contract에 관련된 영역이다.

## 6. 관련 개념과 참고 자료

[56-sd-emmc-ufs](56-sd-emmc-ufs.md) · [29-secure-boot](29-secure-boot.md) · [93-firmware-update](93-firmware-update.md) · [116-ddr-phy-training](116-ddr-phy-training.md)

- <https://www.sdcard.org/>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
