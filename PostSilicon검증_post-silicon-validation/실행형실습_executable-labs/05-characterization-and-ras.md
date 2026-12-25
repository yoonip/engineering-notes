# 특성 분석·신뢰성·양산

현재 상태가 계획이면 해당 시험은 미구현 또는 미실행입니다. 모델의 PASS는 물리 장치 PASS가 아닙니다.

## 18. Power / Thermal

**개념:** 전압·전류·전력·에너지와 DVFS 및 thermal throttling을 구분한다.

**검증 케이스:** 정전력 적분; 전류 변화 적분; 시간 역행 입력 거부.

**도구/증거:** validation_lab.py:test_energy; 실측 데이터는 SMU/전력계 필요.

**현재 상태:** 계산 PASS; 물리 전력 미측정.

## 41. Signal Integrity

**개념:** impedance, reflection, crosstalk, jitter와 eye margin의 관계를 이해한다.

**검증 케이스:** 전송선 모델 반사 비교; 종단 변화; eye width/height 측정.

**도구/증거:** SI simulator/고속 계측기; 보드 규격 준수.

**현재 상태:** 계획.

## 42. Power Integrity

**개념:** PDN impedance, transient droop와 decoupling의 영향을 구분한다.

**검증 케이스:** 부하 step 응답; 허용 droop 비교; 반복 측정 불확도.

**도구/증거:** SPICE 및 적절한 프로브/전원 장비.

**현재 상태:** 계획.

## 43. PVT

**개념:** process는 칩 제조 편차, voltage/temperature는 허용 범위 내 시험 조건이다.

**검증 케이스:** 조건별 pass/fail; 샘플 간 편차; 조건 및 측정 오차 기록.

**도구/증거:** 복수 샘플·온도/전압 장비; 정격 준수.

**현재 상태:** 계획.

## 44. Shmoo

**개념:** 두 독립 조건의 pass/fail/missing을 구분하고 비연속 영역을 확인한다.

**검증 케이스:** 중앙 FAIL 검출; missing 이웃은 hole 판정 제외; 비정형 grid 거부.

**도구/증거:** validation_lab.py:test_shmoo; 실제 측정표 별도.

**현재 상태:** 합성 데이터 PASS.

## 45. RAS

**개념:** 오류 검출, containment, 복구 및 보고 경로를 구분한다.

**검증 케이스:** 검출 가능 오류와 미검출 오류; timeout/missing 분리; 재시작 후 상태 비교.

**도구/증거:** parity/classify 모델; 실제 AER/EDAC 로그 별도.

**현재 상태:** 호스트 기초 PASS.

## 46. ECC / Parity

**개념:** parity는 홀수 bit 오류를 검출하지만 ECC의 정정 기능을 대신하지 못한다.

**검증 케이스:** 정상 parity; 1bit 변화 검출; 2bit 변화 미검출.

**도구/증거:** validation_lab.py:test_parity; SECDED와 실물 ECC 별도.

**현재 상태:** parity PASS; ECC 미구현.

## 47. Fault Injection

**개념:** 주입 오류는 실제 결함과 구별하고 주입 지점 및 기대 판정을 기록한다.

**검증 케이스:** 버퍼 1bit flip; 순서 오류; 원래 데이터 복구 후 검사.

**도구/증거:** core_lab.c:memory_patterns/integrity; test_sequence.

**현재 상태:** 호스트 PASS.

## 48. Silent Data Corruption

**개념:** 오류 보고 없이 값이 달라지는 문제는 golden reference 또는 end-to-end 검사로 찾아야 한다.

**검증 케이스:** CRC golden vector; 데이터 변조 검출; 정수 행렬 결과 bit flip.

**도구/증거:** core_lab.c:integrity/accelerator.

**현재 상태:** 호스트 PASS.

## 49. Stress / Soak

**개념:** 실행 횟수, 기간, 환경, 최초 실패와 timeout을 모두 남긴다.

**검증 케이스:** 100000개 SPSC 메시지; wrap-around; 외부 timeout watchdog.

**도구/증거:** run_host.sh; 실제 장시간 soak 별도.

**현재 상태:** 호스트 반복 PASS; 장시간 물리 미실행.

## 50. DFT / ATE / SLT / Yield / OSAT

**개념:** scan, MBIST, LBIST, ATE 및 SLT는 생산 시험과 연결되지만 OSAT 실무에는 별도 설비가 필요하다.

**검증 케이스:** 같은 device ID별 PP/PF/FP/FF 비교; unmatched ID 거부; fail bin 해석.

**도구/증거:** validation_lab.py:test_correlation; 실제 ATE/OSAT 없음.

**현재 상태:** 합성 데이터 PASS; 생산 검증 미수행.

[실행형 실습 목차](README.md) · [검증 기록](RESULTS.md)
