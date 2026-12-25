# 메모리·DMA·고속 인터커넥트

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 8. Cache / Coherency

**개념:** write-back 캐시는 메모리와 값이 달라질 수 있으며 coherence와 ordering은 별개다.

**검증 케이스:** CPU dirty data를 장치가 stale read; clean 모델 후 일치; device write 후 invalidate 모델.

**도구/증거:** core_lab.c:dma_cache; 실제 HP/ACP 비교는 별도.

**현재 상태:** 호스트 모델 PASS.

## 9. MMU / IOMMU

**개념:** CPU 가상 주소, 물리 주소, DMA 주소를 구분하고 mapping 범위와 권한을 확인한다.

**검증 케이스:** 정상 범위 변환; mapping 끝 초과 거부; uint64 주소 overflow 거부.

**도구/증거:** core_lab.c:address_translation; 실제 페이지 테이블/IOMMU는 별도.

**현재 상태:** 호스트 범위 모델 PASS.

## 10. DMA

**개념:** descriptor 소유권, 주소 mapping, 방향별 sync, completion과 timeout을 검증한다.

**검증 케이스:** clean/invalidate 누락 모델; 버퍼 bit flip 검출; 종료 시간 초과 판정.

**도구/증거:** core_lab.c:dma_cache/memory_patterns/timeout_wrap; Linux DMA API.

**현재 상태:** 호스트 모델 PASS; 실제 DMA 미검증.

## 12. Memory Ordering

**개념:** release/acquire는 publication과 재사용 순서에 필요하며 volatile은 대체물이 아니다.

**검증 케이스:** 100000회 SPSC 전달; wrap 및 종료 카운터 확인; DMB/DSB/ISB 세 ARM 타깃 컴파일.

**도구/증거:** core_lab.c:ordering; arm_registers.c.

**현재 상태:** 호스트 PASS; ARM 빌드 PASS.

## 13. PCIe

**개념:** configuration space의 vendor/device ID와 BAR 형식, link 및 오류 기록을 구분한다.

**검증 케이스:** LE ID 읽기; absent 0xffff 모델; 64-bit BAR low half 검사; sysfs inventory fixture.

**도구/증거:** core_lab.c:pci_config; validation_lab.py:test_pci_inventory.

**현재 상태:** 호스트 PASS; 실물 열거 미실행.

## 14. AXI / AMBA

**개념:** VALID/READY handshake와 backpressure, ID, burst 종류 및 4KiB 경계 규칙을 구분한다.

**검증 케이스:** 4KiB 경계에 맞는 aligned INCR; 한 beat 초과 거부; 비정상 beat size/length 거부.

**도구/증거:** core_lab.c:axi; 추후 RTL scoreboard.

**현재 상태:** 호스트 모델 PASS; RTL 미검증.

## 15. DDR / Memory Controller

**개념:** DRAM 초기화·training·refresh와 OS 메모리 테스트는 서로 다른 검증 계층이다.

**검증 케이스:** 패턴 일치; 1bit 손상 주입; 복구 후 재확인.

**도구/증거:** core_lab.c:memory_patterns; 실제 DDR training 로그 별도.

**현재 상태:** 호스트 버퍼 PASS.

## 16. SerDes

**개념:** PRBS, BER, eye scan, CDR lock 및 측정 조건을 기록한다.

**검증 케이스:** 0-error 이항 상한 계산; 1bit 표본 비교; 관측 bit 수 0 거부.

**도구/증거:** validation_lab.py:test_ber; AX7015B IBERT 후속.

**현재 상태:** 수학 계산 PASS; 물리 측정 미실행.

## 38. NVMe

**개념:** SQ/CQ, doorbell, completion phase와 DMA 주소를 구분한다.

**검증 케이스:** queue wrap; completion ID 중복/누락; timeout 후 복구.

**도구/증거:** core_lab.c:ordering 및 test_sequence는 관련 기초 모델; 실제 NVMe driver/QEMU 별도.

**현재 상태:** 관련 호스트 모델 PASS; NVMe 미검증.

## 60. Advanced Interconnect

**개념:** CXL cache/mem, RDMA와 NoC/CHI의 일관성·주소·전송 모델은 각각 다르다.

**검증 케이스:** 지원 장치 기능 열거; 요청/응답 ordering; 오류 시 transaction correlation.

**도구/증거:** 지원 하드웨어 또는 프로토콜 모델.

**현재 상태:** 계획.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
