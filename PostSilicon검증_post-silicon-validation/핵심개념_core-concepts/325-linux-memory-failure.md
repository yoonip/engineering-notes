# 325. Memory Failure & hwpoison — 손상된 페이지의 격리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

지원되는 Linux platform에서 hardware memory error가 보고되면 kernel은 오류가 있는 physical page를 격리하고 관련 application 또는 system에 적절한 fault response를 제공할 수 있다. hwpoison은 이러한 memory failure 관리 infrastructure와 관련된다.

## 2. 내부 구조와 동작

```text
Hardware error address/metadata → OS memory failure handler → Identify affected page/mappings → Isolate/notify/recover
```

- correctable error와 uncorrectable error를 구분하고 address validity 및 severity를 확인한다. 모든 error가 page-level recovery 가능한 것은 아니다.
- page의 용도(anonymous/file-backed/kernel/device), valid copy 유무, pin/lifetime 및 fault context에 따라 처리 가능성이 다르다.
- 지원되는 경우 process에 SIGBUS 등이 전달될 수 있다. isolation과 recovery는 platform 및 OS 정책에 따르며 data가 원래대로 복원된다는 보장이 아니다.

## 3. 세 가지 이해 사례

1. 가상 파일 기반 page에 valid backing copy가 있는 경우 재로딩이 가능한 상황과 그렇지 않은 anonymous data corruption은 대응이 다를 수 있다.
2. 오류 주소가 확인되더라도 device DMA가 pin한 page는 isolation 및 cleanup이 복잡할 수 있다.
3. process termination으로 다른 service의 data integrity를 지키는 동작이 요구된 containment 결과일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

error class/address validity, affected page type, process mappings, pinned resources, OS disposition, signal/log 및 service recovery evidence를 기록한다. 실제 error injection은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** hwpoison으로 page를 격리하면 원래 data가 자동 복구되는가?

**답:** 아니다. 추가 손상 확산을 줄이고 해당 page의 사용을 제한하는 데 관련되며 복구 여부는 valid copy와 정책에 달려 있다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [65-ras](65-ras.md) · [238-ecc-scrubbing](238-ecc-scrubbing.md) · [243-page-pinning](243-page-pinning.md)

- <https://docs.kernel.org/mm/hwpoison.html>
- <https://docs.kernel.org/admin-guide/RAS/main.html>

[전체 개념 목차](README.md)
