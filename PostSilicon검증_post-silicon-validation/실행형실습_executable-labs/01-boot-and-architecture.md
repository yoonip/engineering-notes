# 부팅·ARM·저수준 시스템

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 1. Bootloader

**개념:** Reset vector부터 BootROM→FSBL/SPL→U-Boot→OS까지 단계별 책임을 구분한다.

**검증 케이스:** 정상 이미지와 잘린 이미지 비교; UART 단계별 로그; 복구 부팅 경로 확인.

**도구/증거:** QEMU 또는 Zynq/RPi; 부팅 단계 로그 및 이미지 해시.

**현재 상태:** 계획 (별도 부트로더 실습과 연결).

## 2. ARM Architecture

**개념:** Cortex-A9 ARMv7-A, Cortex-A72 AArch64, Cortex-M7 ARMv7E-M의 시스템 레지스터와 예외 모델은 서로 다르다.

**검증 케이스:** CPSR/CurrentEL/IPSR 읽기 코드를 각 타깃에서 컴파일; ELF class 비교; 실제 예외 핸들러 진입 검증.

**도구/증거:** arm_registers.c; readelf; 향후 JTAG/QEMU.

**현재 상태:** 교차 빌드 PASS; 실행 미검증.

## 3. Bare-metal

**개념:** Startup은 초기 스택과 벡터, .data 복사, .bss 초기화 후 C 코드에 제어권을 넘긴다.

**검증 케이스:** 링커 맵으로 영역 확인; 초기화 전후 변수 비교; 의도적 예외에서 PC 저장 확인.

**도구/증거:** STM32/Zynq; startup 코드 및 UART/JTAG.

**현재 상태:** 계획.

## 4. Register / MMIO

**개념:** volatile은 접근의 제거를 막는 데 쓰지만 원자성·캐시 정책·장치 순서를 혼자 보장하지 않는다. W1C는 일반 RMW와 다르다.

**검증 케이스:** W1C 선택 비트 clear; 예약 비트 보존; 0 쓰기 후 상태 유지.

**도구/증거:** core_lab.c:mmio; arm_registers.c; TRM에 따른 실물 검증.

**현재 상태:** 호스트 모델 PASS; ARM 빌드 PASS.

## 21. ELF / Linker

**개념:** ELF header, section, program header, relocation과 linker script를 구분한다.

**검증 케이스:** ELF64 식별; 짧은 header 거부; 잘못된 endian 거부; 실제 오브젝트 readelf 확인.

**도구/증거:** core_lab.c:elf; readelf -h/-s.

**현재 상태:** 호스트 PASS; 오브젝트 검사 PASS.

## 22. Toolchain

**개념:** 컴파일러 최적화, ABI, cross target은 바이너리 및 디버깅 가능성에 영향을 준다.

**검증 케이스:** GCC/Clang -O2 비교; sanitizer 빌드; 세 ARM 타깃 ELF 비교.

**도구/증거:** run_host.sh; 컴파일러 버전 및 blob SHA.

**현재 상태:** 빌드·호스트 실행 PASS.

## 23. Build System

**개념:** 빌드 의존성과 설정을 고정하여 재현 가능하게 한다.

**검증 케이스:** 깨끗한 임시 디렉터리 빌드; Kbuild 모듈 생성; 잘못된 옵션의 종료 코드 확인.

**도구/증거:** run_host.sh; kernel/Makefile.

**현재 상태:** 스크립트 및 Kbuild PASS; CI 미설정.

## 29. Secure Boot

**개념:** 서명 검증·신뢰 앵커·anti-rollback은 단순 CRC와 구별한다.

**검증 케이스:** 정상 서명과 변조 이미지 비교; 오래된 버전 거부; 키가 없는 경우 실패 처리.

**도구/증거:** 격리된 테스트 키와 가상 이미지; 실제 보안 퓨즈 미사용.

**현재 상태:** 계획.

## 30. TrustZone / TF-A

**개념:** Secure/Non-secure 세계와 EL, SMC, PSCI의 책임을 분리한다.

**검증 케이스:** 정상 SMC와 미지원 호출; 권한 위반; CPU on/off 전후 로그.

**도구/증거:** QEMU virt/TF-A; 해당 ARMv8 플랫폼.

**현재 상태:** 계획.

## 51. QEMU

**개념:** 가상 장치 모델은 기능 테스트에 유용하나 실제 전기·온도·아날로그 타이밍과 동일하지 않다.

**검증 케이스:** 정상 부팅/실패 로그; 미지원 MMIO; 가상 PCI 열거.

**도구/증거:** QEMU ARM/AArch64; 고정 이미지 및 버전.

**현재 상태:** 계획; 현재 실행기 없음.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
