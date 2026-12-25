# 주변장치·RTL·디버깅

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 17. Clock / Reset

**개념:** clock lock, reset assert/deassert, domain crossing 및 장치 초기화 순서를 관찰한다.

**검증 케이스:** 정상 순서; rail 안정화 누락; clock lock 전에 reset release.

**도구/증거:** validation_lab.py:test_reset; 실제 보드 TRM에 맞춘 순서.

**현재 상태:** 합성 로그 모델 PASS; 물리 미검증.

## 19. Hardware Debug

**개념:** JTAG, OpenOCD, GDB, ILA, logic analyzer의 관측 계층과 침습성을 구분한다.

**검증 케이스:** breakpoint와 register snapshot; RTL handshake 캡처; JTAG 연결 실패 기록.

**도구/증거:** STM32 OpenOCD 및 AX7015B Vivado; 실물 로그.

**현재 상태:** 계획.

## 31. UART

**개념:** baud, framing, FIFO와 timeout을 분석한다.

**검증 케이스:** 정상 loopback; 수신 지연/overrun; baud mismatch.

**도구/증거:** STM32/ESP32; UART 캡처.

**현재 상태:** 계획.

## 32. SPI / QSPI

**개념:** CPOL/CPHA, CS, read command 및 flash addressing을 구분한다.

**검증 케이스:** read ID; mode mismatch; 경계 주소 read; 쓰기는 별도 승인.

**도구/증거:** STM32/Zynq; 로직 분석기.

**현재 상태:** 계획.

## 33. I2C

**개념:** open-drain, ACK/NACK, clock stretching과 arbitration을 이해한다.

**검증 케이스:** 정상 주소 응답; 존재하지 않는 주소 NACK; bus recovery 조건.

**도구/증거:** STM32/ESP32; known-safe peripheral.

**현재 상태:** 계획.

## 34. Ethernet

**개념:** MAC/PHY, MDIO, descriptor, frame 및 transport 계층을 구분한다.

**검증 케이스:** frame/packet ID 손실·중복·순서 검사; CRC 비교; TCP/UDP 동시 부하.

**도구/증거:** test_sequence; core_lab.c:integrity; 실제 MAC/PHY 별도.

**현재 상태:** 호스트 기초 PASS; Ethernet 실험 미실행.

## 35. USB

**개념:** enumeration, descriptors, endpoints와 transfer type을 구분한다.

**검증 케이스:** descriptor 읽기; 열거 실패; disconnect/reconnect.

**도구/증거:** STM32/RPi; lsusb와 로그.

**현재 상태:** 계획.

## 36. CAN / CAN-FD

**개념:** arbitration ID, bit timing, error counters, bus-off를 구분한다.

**검증 케이스:** 정상 loopback; 서로 다른 priority frame; 오류 카운터/복구.

**도구/증거:** 적절한 CAN transceiver/종단 장비; 실차 미연결.

**현재 상태:** 계획.

## 37. SD / eMMC / UFS

**개념:** block device 초기화, 주소 및 지속성을 구분한다.

**검증 케이스:** 별도 테스트 파일 write/read hash; 경계 길이; 정상 unmount와 재읽기.

**도구/증거:** 전용 테스트 매체; 원시 시스템 디스크 쓰기 금지.

**현재 상태:** 계획.

## 39. CDC / RDC

**개념:** metastability, synchronizer, async FIFO와 reset release는 synchronous FIFO와 다른 문제다.

**검증 케이스:** FIFO full/empty 기초; 추후 독립 clock과 reset 위상 변화; CDC report 검토.

**도구/증거:** validation_lab.py:test_fifo는 기초만; FPGA/Vivado CDC.

**현재 상태:** 호스트 기초 PASS; CDC/RDC 미검증.

## 40. Static Timing Analysis

**개념:** setup/hold slack, clock skew, uncertainty 및 실제 timing constraints를 구분한다.

**검증 케이스:** 양의 slack; setup/hold violation; skew 변화 영향.

**도구/증거:** validation_lab.py:test_timing; 실제 STA report 별도.

**현재 상태:** 단순 계산 PASS; FPGA STA 미실행.

## 52. RTL Simulation

**개념:** clocked RTL의 handshake, reset, scoreboard 및 waveform으로 기능을 검증한다.

**검증 케이스:** AXI backpressure; FIFO wrap; reset during transaction.

**도구/증거:** Verilator/Icarus 또는 Vivado simulator.

**현재 상태:** 계획; 실행기 없음.

## 53. Formal Verification

**개념:** property와 assumption, bounded proof와 coverage를 구분한다.

**검증 케이스:** FIFO overflow 금지; handshake 동안 payload 안정; cover reachability.

**도구/증거:** SymbiYosys/상용 도구.

**현재 상태:** 계획.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
