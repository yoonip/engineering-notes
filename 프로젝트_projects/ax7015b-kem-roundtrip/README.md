# ML-KEM-768의 정상 복원과 묵시적 거절 | Checking ML-KEM-768 decapsulation and implicit rejection

같은 수신 회로가 시험 입력 52건 중 25건에서 송신자가 기대한 비밀값을 복원하고, 27건에서는 대체값을 선택했습니다. 두 결과 모두 공개 정답과 일치했습니다. 이 문서에서는 선택의 의미와 함께 사례별 처리 시간이 설계에서 예상한 값과 맞는지 살펴봅니다.

The receiver recovered the expected shared secret in 25 of 52 decapsulation cases and selected a fallback in the other 27. Both outcomes matched the reference answers. This study examines the two paths and reconstructs each case’s cycle count from the hardware schedule.

## 왜 암호문을 한 번 더 만드는가

ML-KEM은 모듈 격자 기반 키 캡슐화 메커니즘(Module-Lattice-Based Key-Encapsulation Mechanism)입니다. 송신자는 공개키와 새 입력에서 공유 비밀값과 암호문을 만듭니다. 수신자는 비밀키로 입력을 복원한 뒤 같은 절차로 암호문을 다시 만듭니다. 두 암호문이 다르면 수신한 암호문과 비밀키에 들어 있는 별도 난수로부터 대체값을 계산합니다. 이를 묵시적 거절이라고 합니다. [미국 국립표준기술연구소 FIPS 203, 6.3절과 알고리즘 18](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf#page=42)에서 이 선택과 내부 표시의 처리 방법을 설명합니다.

공개 정답을 이용한 기능 시험에서 결과가 달라진 경우와 회로가 올바르게 거절한 경우를 구분하기 위해 대체 후보, 선택 결과, 재암호문의 요약값을 수집했습니다. 공개 시험용 입력만 사용했습니다. 실제 구현에서는 이 내부 선택 표시가 외부에 드러나면 안 됩니다.

## 같은 회로에 넣은 시험

| 시험 / Operation | 사례 수 / Cases | 관측 / Observation | 클록 / Cycles |
|---|---:|---|---:|
| 키 생성 / Key generation | 25 | 키 쌍의 지문 일치 / Both key digests matched | 1,937,291 |
| 캡슐화 / Encapsulation | 50 | 암호문과 공유 비밀 일치 / Full ciphertext and secret matched | 4,927,207 |
| 비밀키로 역캡슐화 / Direct decapsulation | 37 | 정상 15, 대체 22 / 15 normal, 22 fallback | 5,658,658 |
| 비밀키 검사 / Decapsulation key check | 20 | 부적합 10 / 10 invalid | 205,580 |
| 공개키 검사 / Encapsulation key check | 20 | 부적합 10 / 10 invalid | 171,180 |
| 시드부터 역캡슐화 / Decapsulation from seed | 15 | 정상 10, 대체 5 / 10 normal, 5 fallback | 3,258,705 |

[이전 키 생성 실습](https://github.com/yoonip/engineering-notes/tree/b88ee687870042bd16eadf62e53c8113a026029c/프로젝트_projects/ax7015b-polynomial-keygen)의 공개 입력을 다시 사용했습니다. 공개 정답은 [NIST ACVP 시험 자료의 고정 판본](https://github.com/usnistgov/ACVP-Server/tree/c719d09ba78c58c8a2083f0967c23fafb2e088bc/gen-val/json-files)에 있는 ML-KEM-768 항목에서 골랐습니다. ACVP는 Automated Cryptographic Validation Protocol, 암호 검증 자동화 프로토콜입니다. FPGA(Field-Programmable Gate Array, 구성 가능한 디지털 회로)는 입력과 연산 순서를 저장하고 직접 계산했습니다. 외부 Python 모델은 다항식의 짝수 항과 홀수 항을 128개 근에서 직접 평가한 뒤 공개 정답 및 회로 출력과 대조했습니다.

첫 구성은 논리용 룩업 테이블(Look-Up Table, LUT) 48,360개를 요구해 46,200개 한도를 초과했고 배치에 실패했습니다. 입력 70,104단어를 1,024단어짜리 69개 메모리로 나눠 다시 구현하니 논리용 LUT 11,356개와 블록 메모리 95개 중 86개를 사용했습니다. 두 설계의 디지털 모의시험 출력은 4,079페이지가 같았습니다. 분할 회로만 보드에서 실행했습니다.

## 공개 기록으로 다시 계산하기

이 폴더에서 Python 표준 라이브러리만으로 실행할 수 있습니다.

```text
python -I -B replay.py
```

- [cycles.csv](cycles.csv)의 순번과 시작·종료 클록, 경로는 실물 결과의 요약입니다. 마지막 두 열은 독립 모델이 실제 공개 입력을 확장하며 센 미채택 행렬 계수와 순열 횟수입니다. 회로에서는 이 항목들의 전체 횟수를 따로 읽었습니다.
- [replay.py](replay.py)의 `model`은 명령별 소요 시간을 더합니다. 순방향 수론 변환 한 번은 896개 버터플라이에 각각 7클록과 공통 제어 3클록이 들어가 6,275클록입니다. `verify`는 각 종료 시각에서 시작 시각을 빼고 양 끝을 포함하도록 1을 더한 값과 비교합니다. `main`은 각 종료 시각의 마지막 한 비트를 바꾼 사본 167개가 모두 거절되는지 확인합니다.
- [observed.json](observed.json)은 보드의 집계값과 지문을 보존합니다. 공개 CSV의 지문과 처리 시간을 다시 확인할 수 있습니다. 원본 128비트 응답 4,079개의 지문은 비공개 보관본과의 대조용입니다. 공개 파일만으로 암호 연산 결과 전체를 다시 검증할 수는 없습니다.

총 16,158,621클록을 설계 주파수 50 MHz로 환산하면 약 323.17 ms입니다. 시험 실행기와 데이터 이동이 포함되고 보드 구성 및 디버거의 판독 시간은 빠집니다. 대체 결과를 선택한 횟수와 행렬의 난수 후보를 버린 횟수는 의미가 다릅니다. 입력별 행렬 전개량이 달라져 총 클록 수가 변할 수 있습니다. 일정 시간 동작과 부채널 안전성은 평가하지 않았습니다. 장비 연결은 사용자가 준비했고 설계와 검산에 AI 에이전트가 참여했습니다.

## Why the receiver encrypts again

ML-KEM stands for Module-Lattice-Based Key-Encapsulation Mechanism. The receiver uses the recovered message to generate a candidate ciphertext. If the candidate differs from the received ciphertext, the receiver selects a fallback derived from that ciphertext and a separate secret value. [FIPS 203, Section 6.3 and Algorithm 18](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf#page=42) describes this decision. The laboratory instrument exposes the branch internally for known-answer tests. A deployed implementation must keep that decision secret.

The 167 cases use [published ACVP examples at a fixed revision](https://github.com/usnistgov/ACVP-Server/tree/c719d09ba78c58c8a2083f0967c23fafb2e088bc/gen-val/json-files). The 25 key-generation inputs overlap the earlier study. The independent model evaluates even and odd polynomial terms directly at 128 roots. It compares the computation with the published answers and the hardware results.

The initial input memory exceeded the target’s logic capacity. Splitting it into 69 banks of 1,024 words reduced the logic lookup table count from a projected 48,360 to 11,356 and used 86 of 95 block-memory tiles. Both simulated designs returned identical 128-bit records. The banked design ran on hardware and matched all 4,079 records, including the case headers. The host repeated 128 page reads and separately rejected 4,079 altered copies of those records in an offline test.

## What the replay establishes

Run `python -I -B replay.py` in this directory. The CSV contains observed case boundaries and branch categories. Its last two columns come from an independent expansion of the public inputs. The script reconstructs the cost of every operation from the schedule and checks totals against the hardware counters. For example, a forward transform requires 896 butterflies at seven clocks each, plus three control clocks. A separate negative test flips the low bit of each ending timestamp and rejects all 167 modified copies.

At a nominal 50 MHz, 16,158,621 clocks correspond to about 323.17 ms for this batch. Configuration and debug readout fall outside that interval. The public files support a timing and counter audit. The digest of the private response stream is a reference for the original capture. This release omits test vectors and raw responses. It makes no claim of certification, constant-time operation or side-channel resistance. The user supplied the hardware setup and an AI agent assisted with implementation and verification.
