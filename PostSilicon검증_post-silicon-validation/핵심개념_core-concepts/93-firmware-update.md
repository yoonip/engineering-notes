# 93. Firmware Update & A/B — 안전한 이미지 교체

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

firmware update는 새 image를 설치하고 검증·활성화하는 상태 전이 과정이다. A/B slot은 이전 정상 image를 보존하면서 새 slot으로 전환하고 실패 시 복구할 수 있게 설계하는 대표적인 방식이다.

## 2. 내부 구조와 동작

```text
Download → Authenticate → Write inactive slot → Verify → Mark pending → Boot → Health confirmation / rollback
```

- update metadata는 active/pending/confirmed 상태, version, attempt count 등을 표현할 수 있다. power loss 중에도 일관된 판단이 가능하도록 atomicity와 persistence를 고려한다.
- image authentication, anti-rollback 및 recovery 정책은 구분한다. CRC만으로 공격자가 바꾼 image의 인증을 보장하지 않는다.
- health confirmation은 단순 boot banner가 아니라 필요한 service와 기능이 정상인지 요구사항으로 정한다. rollback 가능한 범위는 데이터 migration과 호환성에 의존한다.

## 3. 세 가지 이해 사례

1. 새 slot 기록 중 전원이 끊기면 이전 정상 slot으로 부팅할 수 있도록 activation 순서를 설계한다.
2. 새 image가 kernel까지 부팅하나 필수 service가 실패하면 pending 상태가 확정되지 않도록 할 수 있다.
3. persistent data schema가 변경되면 firmware만 rollback해도 이전 버전이 데이터를 읽지 못할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

image hash/signature, slot metadata, power-loss point, boot attempt, health criteria 및 rollback 결과를 분리한다. 실제 장치 flash는 수정하지 않는다.

## 5. 면접에서 설명하기

**질문:** A/B가 있으면 업데이트 실패가 절대 없는가?

**답:** 아니다. shared boot component, metadata corruption, incompatible data 및 recovery 정책 등 별도 실패가 가능하다.

## 6. 관련 개념과 참고 자료

[29-secure-boot](29-secure-boot.md) · [89-bootrom-straps](89-bootrom-straps.md) · [91-uboot-fit-environment](91-uboot-fit-environment.md) · [200-storage-persistence](200-storage-persistence.md)

- <https://docs.u-boot.org/>
- <https://theupdateframework.io/>

[전체 개념 목차](README.md)
