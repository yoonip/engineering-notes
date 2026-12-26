# 236. I/O Isolation & Bus Firewall — DMA·보안 도메인·접근 제어

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

system I/O isolation은 CPU 및 device master가 허용된 address/resource 범위만 접근하도록 hardware와 software 정책을 구성하는 개념이다. IOMMU, bus firewall, security attribution 및 interrupt routing은 관련되지만 동일 기능은 아니다.

## 2. 내부 구조와 동작

```text
Master identity / security attributes → Access control / IOMMU / firewall → Target range → Allow or reject/report
```

- IOMMU는 지원 device address translation과 DMA isolation을 제공할 수 있다. bus firewall은 master/security attributes 및 address region 등의 규칙으로 접근을 제어하는 implementation-specific 구조일 수 있다.
- CPU MPU/MMU, device IOMMU 및 peripheral security attribution의 보호 범위는 다르다. CPU permission만으로 모든 bus master의 접근을 제한한다고 가정하지 않는다.
- configuration lock, reset default, firmware ownership, error logging 및 policy update ordering이 중요하다. deny 응답은 정의된 보안 동작일 수 있다.

## 3. 세 가지 이해 사례

1. 가상의 device A가 자기 DMA buffer 밖의 주소에 접근하면 mapping 또는 firewall 정책에 따라 거부되어야 한다.
2. CPU에서는 register read가 허용되지만 nonsecure device master에서는 거부될 수 있다. requester identity와 attributes를 비교한다.
3. reset 이후 protection region이 초기 상태로 돌아올 수 있으므로 firmware가 의도된 access policy를 설정하는 시점을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

master/stream ID, security attributes, allowed range, translation context, access direction, response/fault log 및 reset/provisioning policy를 검토한다. 접근 제어 우회는 다루지 않는다.

## 5. 면접에서 설명하기

**질문:** IOMMU와 bus firewall은 같은 것인가?

**답:** 아니다. 전자는 device address translation/isolation을 제공하는 규격·구현에 관련되고 후자는 별도의 bus access-control mechanism일 수 있다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [78-mpu](78-mpu.md) · [112-smmu-faults](112-smmu-faults.md) · [233-hardware-security-lifecycle](233-hardware-security-lifecycle.md)

- <https://developer.arm.com/Architectures>
- <https://docs.kernel.org/core-api/dma-api.html>

[전체 개념 목차](README.md)
