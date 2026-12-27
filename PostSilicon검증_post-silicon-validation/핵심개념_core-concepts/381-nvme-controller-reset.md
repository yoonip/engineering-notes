# 381. NVMe Controller State & Reset — CC·CSTS·queue 재구성

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NVMe controller의 initialization/reset은 controller configuration, ready status, admin queue 구성 및 I/O queue lifecycle의 명시된 순서를 통해 수행된다. PCIe link reset과 controller-level reset은 동일 scope가 아니다.

## 2. 내부 구조와 동작

```text
PCIe resource accessible → Configure controller/admin queues → Enable/observe ready → Create I/O queues → On reset stop/reinitialize
```

- CC(controller configuration), CSTS(controller status), CAP 및 admin queue address/configuration register 등의 의미는 적용 NVMe specification에 따른다.
- enable/disable와 ready transition 사이에는 규격과 controller의 timeout 조건이 있다. ready indication과 특정 command의 성공은 별도 evidence다.
- controller reset 이후 old queue entry, completion, DMA mapping 및 namespace state를 어떻게 정리하고 재구성하는지 확인한다. 다른 reset mechanism의 scope를 혼용하지 않는다.

## 3. 세 가지 이해 사례

1. PCIe BAR read는 정상인데 controller ready가 되지 않는 경우 controller firmware, configuration 및 initialization 조건을 검토한다.
2. controller reset 뒤 이전 command ID의 completion을 새 queue의 completion으로 해석하지 않아야 한다.
3. ready 상태가 올라와도 I/O queue를 생성하지 못하면 일반 data I/O는 아직 준비되지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PCIe state, CAP/CC/CSTS transitions, admin queue setup, timeout, queue lifecycle, namespace discovery 및 first successful I/O를 기록한다. 실장치 reset을 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** NVMe controller reset은 반드시 PCIe link를 다시 training하는가?

**답:** 아니다. reset 종류와 controller/link 범위가 다르다.

## 6. 관련 개념과 참고 자료

[57-nvme](57-nvme.md) · [138-pcie-reset](138-pcie-reset.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md) · [380-nvme-admin-io-queues](380-nvme-admin-io-queues.md)

- <https://nvmexpress.org/specifications/>

[전체 개념 목차](README.md)
