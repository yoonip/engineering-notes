# 320. devres & Device Links — 자원 정리와 supplier/consumer

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

devres는 Linux device에 연결된 managed resource의 정리를 지원하는 framework다. device links는 device 간 supplier/consumer dependency와 lifecycle 관계를 표현하는 데 활용된다. 자동 관리가 모든 hardware 정리를 대체하지는 않는다.

## 2. 내부 구조와 동작

```text
Register device → Acquire managed resources / establish dependencies → Probe → Use → Quiesce → Managed release
```

- devm_* API는 해당 자원의 release를 device lifecycle과 연결할 수 있다. 정확한 release order와 registration 시점, 실패 반환의 의미를 확인한다.
- device link는 supplier의 준비와 consumer의 probe, PM ordering 등에 영향을 줄 수 있다. DT phandle 자체와 실제 kernel dependency 관계를 구분한다.
- hardware engine을 중지하거나 IRQ/workqueue를 동기화하는 device-specific 절차는 devres만으로 충분하지 않을 수 있다. release 전 in-flight DMA 및 reference를 확인한다.

## 3. 세 가지 이해 사례

1. devm_ioremap_resource로 얻은 mapping은 해당 자원 수명에서 정리될 수 있지만 device가 DMA를 계속 수행하면 별도 stop이 필요하다.
2. clock provider가 준비되지 않아 consumer가 defer되는 상태에서 supplier 등록 및 dependency 해결을 관찰할 수 있다.
3. supplier가 suspend된 동안 consumer가 MMIO를 접근하지 않도록 PM dependency가 올바르게 연결돼야 한다.

## 4. 실무에서 보는 증거와 오류 판단

resource acquisition order, managed/unmanaged lifetime, device links, probe error, runtime PM, quiesce/release 및 late completion을 확인한다.

## 5. 면접에서 설명하기

**질문:** devm_ API를 사용하면 remove callback에서 할 일이 전혀 없는가?

**답:** 아니다. device-specific shutdown, synchronization 및 외부 reference 처리 등이 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[96-driver-probe-defer](96-driver-probe-defer.md) · [99-kernel-locking](99-kernel-locking.md) · [107-runtime-pm](107-runtime-pm.md) · [285-linux-resource-frameworks](285-linux-resource-frameworks.md)

- <https://docs.kernel.org/driver-api/driver-model/devres.html>
- <https://docs.kernel.org/driver-api/device_link.html>

[전체 개념 목차](README.md)
