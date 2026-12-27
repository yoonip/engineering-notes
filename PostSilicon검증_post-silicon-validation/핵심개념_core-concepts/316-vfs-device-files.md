# 316. VFS & Device Files — major/minor·character·block device

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux Virtual Filesystem(VFS)는 여러 filesystem 및 file-like object를 공통 interface로 접근하도록 추상화한다. character device와 block device는 서로 다른 I/O 모델을 제공하며 /dev node 자체와 실제 hardware driver는 구분된다.

## 2. 내부 구조와 동작

```text
open(path) → VFS lookup → Inode/file operations or block layer → Device driver → Hardware
```

- character device는 stream 또는 device-specific operations를 제공할 수 있고 block device는 block-addressed storage I/O 및 block layer와 연계된다. 장치 유형과 bus 유형은 별개다.
- major/minor device number는 kernel의 device interface 식별과 연결된다. /dev node의 존재가 실제 device readiness 또는 driver binding을 보장하지 않는다.
- open file의 reference와 device removal, permission, file offset 및 partial I/O semantics를 고려한다. close와 실제 hardware completion의 의미도 다를 수 있다.

## 3. 세 가지 이해 사례

1. PCIe endpoint가 인식되어도 driver가 character interface를 등록하지 않았다면 해당 /dev node가 없을 수 있다.
2. read()가 requested length보다 작은 positive value를 반환하는 것은 API 계약에 따라 정상일 수 있다.
3. device node는 남아 있지만 hardware가 제거된 상태에서는 이후 access가 오류를 반환할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

path/major/minor, file type, driver binding, open flags, permission, file operations, actual returned byte count, errno 및 remove lifecycle을 확인한다.

## 5. 면접에서 설명하기

**질문:** /dev에 파일이 있으면 연결된 hardware가 정상이라는 뜻인가?

**답:** 아니다. device node는 접근 interface이며 driver·hardware 상태와 실제 I/O 결과를 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [06-linux-device-driver](06-linux-device-driver.md) · [97-kernel-modules](97-kernel-modules.md) · [251-block-mq](251-block-mq.md)

- <https://docs.kernel.org/filesystems/vfs.html>
- <https://docs.kernel.org/admin-guide/devices.html>

[전체 개념 목차](README.md)
