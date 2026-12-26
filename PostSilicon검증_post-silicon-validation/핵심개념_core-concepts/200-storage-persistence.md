# 200. Storage Persistence — Cache Flush·FUA·Journaling·Power Loss

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

storage write의 완료는 데이터가 어떤 persistence boundary까지 도달했는지에 따라 의미가 달라진다. OS page cache, filesystem journal, block layer, controller write cache 및 nonvolatile medium을 구분한다.

## 2. 내부 구조와 동작

```text
Application write → Page cache/filesystem → Block request → Device cache → Durable medium → Recovery
```

- write() 성공은 일반적으로 데이터가 물리 medium에 영속적으로 기록되었음을 항상 뜻하지 않는다. fsync/fdatasync 등은 정의된 범위의 persistence 요청과 관계되며 filesystem/device 계약을 확인한다.
- cache flush와 FUA(Force Unit Access)는 지원 block/device interface에서 write ordering 및 durable completion 조건에 관련된다. 장치 cache 정책과 power-loss protection에 따라 의미가 달라진다.
- journal은 filesystem metadata 또는 설정에 따라 data update의 crash consistency를 돕는다. application transaction의 atomicity와 모든 파일 내용의 최신 persistence를 자동 보장하지 않는다.

## 3. 세 가지 이해 사례

1. application이 파일에 write한 뒤 fsync 없이 전원이 끊긴 가상 사례에서는 이전 내용이 남거나 업데이트가 손실될 수 있다.
2. 파일을 새 이름으로 rename해도 crash-consistency 요구에 따라 file 및 directory sync가 필요할 수 있다. filesystem 계약을 확인한다.
3. NVMe write completion이 정상이어도 volatile write cache에 남아 있다면 명시적 flush 정책이 필요할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

application acknowledgment, filesystem mode, sync/flush/FUA, device cache/PLP capability, transaction order, crash point 및 recovery expected state를 구분한다. 실제 장치에 파괴적 시험을 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** journaling filesystem을 사용하면 어떤 데이터도 전원 장애로 손실되지 않는가?

**답:** 아니다. journal이 보장하는 consistency 범위와 application/device persistence 계약은 서로 다르다.

## 6. 관련 개념과 참고 자료

[24-root-filesystem](24-root-filesystem.md) · [56-sd-emmc-ufs](56-sd-emmc-ufs.md) · [57-nvme](57-nvme.md) · [93-firmware-update](93-firmware-update.md)

- <https://docs.kernel.org/block/writeback_cache_control.html>
- <https://docs.kernel.org/filesystems/ext4/journal.html>
- <https://man7.org/linux/man-pages/man2/fsync.2.html>

[전체 개념 목차](README.md)
