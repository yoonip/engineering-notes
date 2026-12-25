# 06. Linux Device Driver — 장치 드라이버

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

장치의 register, interrupt, DMA, 전원 상태를 운영체제의 표준 인터페이스와 연결하는 커널 소프트웨어다. 장치 자체와 드라이버는 별개의 객체이며 bus 유형별로 probe와 resource 관리 방식이 다르다.

## 2. 구조와 흐름

```text
Bus/device match → probe → Map resources → I/O/IRQ/DMA → remove
```

- platform driver는 일반적으로 펌웨어가 기술한 플랫폼 장치와 연결되고 PCI driver는 PCI ID 등의 match로 bind한다. character device는 사용자 공간의 파일형 인터페이스이지 bus 종류가 아니다.
- probe는 자원 확보·초기화·등록을 수행하고 실패 시 부분 초기화 상태를 정리한다. managed resource가 있어도 DMA 정지 등 장치 특유의 수명 규칙은 필요하다.
- read/write/ioctl/mmap은 경계 검사와 권한을 갖춰야 한다. user pointer를 직접 역참조하지 않고 copy_from_user 등의 API를 사용한다. IRQ·DMA·remove의 동시성도 고려한다.

## 3. 이해를 돕는 사례

1. 장치가 sysfs에 있지만 /dev 노드가 없다면 bus enumeration, driver binding, 인터페이스 등록 단계를 구분한다.
2. probe에서 IRQ 요청이 실패하면 이미 매핑한 자원과 동작시킨 장치를 적절히 정리해야 한다.
3. DMA completion 이전에 buffer를 free하면 장치의 늦은 쓰기가 다른 메모리를 손상할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- probe return code, resource range, driver log, interrupt count 및 DMA ownership 전환을 시간순으로 대조한다.
- 장치가 인식된 것과 end-to-end 데이터 전송이 정확한 것은 다르다.

## 5. 스스로 설명하기

**질문:** platform driver와 character driver는 서로 배타적인가?

**답:** 아니다. 플랫폼 장치를 관리하는 드라이버가 character device 인터페이스를 제공할 수 있다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [07-device-tree](07-device-tree.md) · [10-dma](10-dma.md) · [13-pcie](13-pcie.md)

- [Linux driver API](https://docs.kernel.org/driver-api/index.html)
- [Linux PCI drivers](https://docs.kernel.org/PCI/pci.html)

[전체 개념 목차](README.md)
