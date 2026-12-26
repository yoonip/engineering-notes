# 102. mmap & Userspace Mapping — 주소 공간과 장치 공유

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

mmap은 file 또는 anonymous memory 등을 process virtual address space에 mapping하는 OS interface다. driver가 지원하는 경우 장치 memory 또는 DMA buffer를 사용자 공간에 mapping할 수도 있다. 주소와 ownership, permission을 분명히 해야 한다.

## 2. 내부 구조와 동작

```text
User mmap request → VMA / mapping permissions → Page tables / driver mapping → User load/store
```

- MAP_SHARED와 MAP_PRIVATE는 변경의 공유 및 copy-on-write 등 관찰 규칙이 다르다. file offset, page alignment, protection 및 mapping length를 확인한다.
- device MMIO mapping은 memory attribute와 access side effect, register 폭, 권한이 중요하다. 일반 RAM mapping과 동일하게 다루지 않는다.
- DMA buffer를 user space와 공유하려면 device/CPU synchronization, cache policy, lifetime, mapping invalidation 및 보안 경계를 고려한다.

## 3. 세 가지 이해 사례

1. file의 offset 0x1000부터 mapping할 때 실제 page alignment 요구를 확인해야 한다.
2. device BAR 전체를 사용자에게 무제한 노출하면 register 접근 권한과 다른 기능의 격리가 깨질 수 있다.
3. buffer가 device 소유 중인데 user space가 읽으면 stale data 또는 진행 중인 값을 볼 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

VMA range, mapped object, access permission, offset, memory attributes, owner 및 unmap/remove 시점을 검토한다.

## 5. 면접에서 설명하기

**질문:** mmap으로 얻은 포인터는 physical address인가?

**답:** 아니다. process의 virtual address이며 mapping을 통해 실제 memory 또는 device 영역에 연결된다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [09-mmu-iommu](09-mmu-iommu.md) · [06-linux-device-driver](06-linux-device-driver.md) · [110-linux-dma-api](110-linux-dma-api.md)

- <https://man7.org/linux/man-pages/man2/mmap.2.html>
- <https://docs.kernel.org/driver-api/device-io.html>

[전체 개념 목차](README.md)
