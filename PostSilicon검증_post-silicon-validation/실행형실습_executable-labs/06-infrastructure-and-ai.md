# 자동화·성능·가속기·기여

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 20. Validation Framework

**개념:** 요구사항 ID, oracle, 정상/경계/오류 케이스와 증거를 연결한다.

**검증 케이스:** PASS/MISMATCH/MISSING/TIMEOUT 구분; 첫 divergence 기록; 실패 시 종료.

**도구/증거:** run_host.sh; validation_lab.py:test_result/test_sequence.

**현재 상태:** 호스트 PASS.

## 55. Hardware-in-the-Loop

**개념:** 호스트가 명령, DUT가 응답, 계측기가 관측하는 구조에서 DUT와 fixture의 실패를 분리한다.

**검증 케이스:** 정상 DUT 응답; 연결 끊김; timeout 이후 첫 로그 보존.

**도구/증거:** RPi/PC+STM32/AX7015B/ESP32; 전원 안전 설계.

**현재 상태:** 계획.

## 56. Performance Profiling

**개념:** throughput, latency 분포, PMU, perf 및 ftrace의 측정 대상을 분리한다.

**검증 케이스:** 고정 workload p50/p95/p99; CPU affinity 비교; cold/warm cache 조건 비교.

**도구/증거:** Linux perf/ftrace; 실험 조건 및 raw data.

**현재 상태:** 계획.

## 57. Validation Automation

**개념:** 동일 코드·조건을 재실행하고 실패·skip·미실행을 구분하는 runner를 만든다.

**검증 케이스:** 두 컴파일러 + sanitizer; Python unittest; ARM 교차 컴파일과 ELF 검사.

**도구/증거:** run_host.sh; RESULTS.md; GitHub CI는 별도.

**현재 상태:** 로컬 실행 PASS.

## 58. GPU / NPU Architecture

**개념:** MAC array, 데이터 배치와 accumulator 폭을 이해하고 hardware output을 golden reference로 확인한다.

**검증 케이스:** int8 입력·int32 accumulation; 독립 예상값 비교; 오류 주입.

**도구/증거:** core_lab.c:accelerator; 실제 GPU/NPU 또는 FPGA accelerator 별도.

**현재 상태:** 호스트 계산 PASS; 가속기 물리 미검증.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
