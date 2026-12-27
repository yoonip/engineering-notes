# 340. End-to-End Data Protection — CRC·Sequence·Freshness

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

end-to-end protection은 여러 transport, bridge 또는 software layer를 통과하는 data의 정확성, identity, ordering 및 freshness 등의 요구를 송신·수신 endpoint 관점에서 확인하는 approach다. 개별 link CRC의 보호 범위를 넘어선 오류를 대상으로 할 수 있다.

## 2. 내부 구조와 동작

```text
Producer adds protection metadata → Multiple data-path stages → Consumer checks identity/sequence/data/freshness → Accept or reject
```

- link-level CRC는 해당 hop/frame의 특정 오류 검출을 제공하지만 다른 layer의 wrong address, duplicate, stale message, routing error 또는 semantic corruption을 자동 검출하지 못할 수 있다.
- E2E protection에는 message ID, sequence counter, length, payload check value 및 timeout/freshness condition 등이 사용될 수 있다. profile별 coverage와 counter wrap 규칙을 정의한다.
- CRC, cryptographic MAC/signature 및 replay protection의 보안 속성은 다르다. accidental error detection을 adversarial authentication으로 과장하지 않는다.

## 3. 세 가지 이해 사례

1. 동일한 정상 packet을 두 번 전달하면 link CRC가 맞아도 E2E sequence contract 위반일 수 있다.
2. 메시지가 잘못된 destination에 전달된 경우 payload CRC만으로는 검출하지 못할 수 있다.
3. counter가 wrap되는 정상 경우와 stale/replayed message를 구분하려면 허용 sequence window 및 session/epoch 정책이 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

protection boundary, message ID, sequence width/window, checksum/algorithm, length, time/freshness, expected reject/recovery 및 raw evidence를 기록한다.

## 5. 면접에서 설명하기

**질문:** 각 통신 link의 CRC가 정상이면 end-to-end protection이 불필요한가?

**답:** 아니다. 개별 link 밖의 경로 및 의미·순서·주소 관련 오류가 남을 수 있다.

## 6. 관련 개념과 참고 자료

[46-silent-data-corruption](46-silent-data-corruption.md) · [210-crc-hash](210-crc-hash.md) · [232-functional-safety](232-functional-safety.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md)

- <https://www.autosar.org/standards>
- <https://www.rfc-editor.org/rfc/rfc9293>

[전체 개념 목차](README.md)
