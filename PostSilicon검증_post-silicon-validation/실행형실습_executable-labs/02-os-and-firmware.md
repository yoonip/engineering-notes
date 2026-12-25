# Linux·RTOS·펌웨어

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 5. Linux Kernel

**개념:** 커널 초기화, 메모리·스케줄러·시스템 호출의 경계를 이해한다.

**검증 케이스:** Kbuild 모듈 빌드; VM에서 모듈 로드·해제; dmesg의 예상 로그 비교.

**도구/증거:** kernel/validation_counter.c; Linux 6.12 headers.

**현재 상태:** 모듈 빌드 PASS; 런타임 미검증.

## 6. Device Driver

**개념:** file_operations, user/kernel 경계, 자원 수명 및 동시성은 장치 드라이버의 기본이다.

**검증 케이스:** inc/reset 명령 처리; 잘못된 길이/내용 -EINVAL; 부분 read와 동시 접근.

**도구/증거:** kernel/validation_counter.c; 격리 VM의 /dev/validation_counter.

**현재 상태:** 빌드 PASS; 런타임 미검증.

## 7. Device Tree

**개념:** compatible, reg, interrupts, clocks, resets, dma-ranges를 드라이버와 연결한다.

**검증 케이스:** DTS→DTB→DTS 비교; compatible 불일치로 probe 안 됨; reg 범위와 IRQ 일치 검사.

**도구/증거:** dtc; QEMU/Zynq; 커널 로그.

**현재 상태:** 계획.

## 11. Interrupt

**개념:** IRQ controller의 mask, pending, acknowledge/EOI와 장치 상태는 구분한다.

**검증 케이스:** mask 상태에서 미처리; W1C acknowledge; pending 활성화 후 처리.

**도구/증거:** core_lab.c:interrupt_model; NVIC/GIC/MSI 후속.

**현재 상태:** 호스트 모델 PASS.

## 24. Root Filesystem

**개념:** initramfs, rootfs, PID 1 및 커널 명령행의 관계를 확인한다.

**검증 케이스:** 정상 /init; 누락된 실행 파일; 잘못된 root=에서 부팅 실패.

**도구/증거:** BusyBox/initramfs; QEMU.

**현재 상태:** 계획.

## 25. Yocto / Buildroot

**개념:** toolchain, package, image 및 재현 가능한 구성의 차이를 이해한다.

**검증 케이스:** 최소 이미지 빌드; 패키지 추가 비교; manifest와 이미지 해시 기록.

**도구/증거:** Buildroot/Yocto; 별도 빌드 호스트.

**현재 상태:** 계획.

## 26. RTOS

**개념:** task priority, scheduler, queue 및 ISR context API를 구분한다.

**검증 케이스:** 주기 태스크 deadline; 큐 full/empty; priority inversion 및 inheritance.

**도구/증거:** FreeRTOS/Zephyr; STM32/ESP32.

**현재 상태:** 계획.

## 27. Multicore

**개념:** 공유 메모리 접근, CPU affinity와 atomic 동기화의 경계를 이해한다.

**검증 케이스:** 두 실제 host thread의 100000개 메시지 전달; 큐 wrap; 최종 카운터 일치.

**도구/증거:** core_lab.c:ordering; 추후 ARM 실행.

**현재 상태:** 호스트 PASS; ARM 런타임 미검증.

## 28. IPC / Shared Memory

**개념:** 메시지 소유권과 producer-consumer publication 규칙을 분리한다.

**검증 케이스:** SPSC release/acquire; FIFO full/empty; 첫 손실 위치 확인.

**도구/증거:** core_lab.c:ordering; validation_lab.py:test_fifo/test_sequence.

**현재 상태:** 호스트 PASS.

## 54. Linux Kernel Testing

**개념:** KUnit은 커널 내 단위시험, kselftest는 시스템 인터페이스 검증에 활용한다.

**검증 케이스:** 단위 테스트 작성; 실패 케이스 보고; 누락·skip·fail 구분.

**도구/증거:** Linux KUnit/kselftest.

**현재 상태:** 계획 (현재 코드는 별도 unittest).

## 59. Virtualization

**개념:** 게스트/호스트 자원과 VirtIO/VFIO/IOMMU 경계를 이해한다.

**검증 케이스:** 가상 장치 열거; 잘못된 guest 주소; reset/rebind 후 데이터 확인.

**도구/증거:** QEMU/KVM; 지원 호스트.

**현재 상태:** 계획.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
