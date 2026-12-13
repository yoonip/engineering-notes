# AX7015B의 HDMI 영상 표본을 이더넷 응답에서 복원하기 | Recovering sampled HDMI pixels over Ethernet

2026년 12월 13일 AX7015B에서 만든 시험 영상 한 장을 케이블로 되받고, 그중 2,304픽셀을 골라 이더넷으로 읽었습니다. 아래 그림은 수신한 응답에서 복원한 색을 가로세로 열 배로 키워 표시합니다. 오른쪽 아래의 마지막 칸도 회로가 읽어 보낸 실제 표본입니다.

![실물에서 되받은 무늬의 64열 36행 색 표본](frame.svg)

[실물 표본](rows.csv) · [검산기](verify.py) · [반례 시험](controls.py) · [그림 검산](draw.py) · [프로젝트 목록](../README.md)

## 케이블 두 개가 맡은 역할

HDMI(High-Definition Multimedia Interface)는 디지털 영상과 음성을 전달하는 인터페이스입니다. 이 시험에서는 영상만 다뤘습니다. FPGA(Field-Programmable Gate Array)는 회로 구성을 바꿀 수 있는 반도체입니다. 그 안에 패턴 생성기, 수신 검사기, 표본 저장 회로, 이더넷 요청에 답하는 회로를 함께 넣었습니다.

~~~text
1280 × 720 시험 무늬 → J8 출력 ── HDMI 케이블 ──→ J7 입력
                                                │
                                      한 프레임을 선택
                                     ┌──────────┴─────────┐
                             20픽셀마다 색 추출        전체 화소 검사
                               64 × 36 표본           측정값 16개
                                     └──────────┬─────────┘
                                         메모리 고정
                                                │
요청 순번 0~386 ───── 이더넷 스위치 ──────→ J4 응답 회로
표본과 측정값  ←──── 이더넷 스위치 ──────────────┘
~~~

호스트는 UDP(User Datagram Protocol, 사용자 데이터그램 프로토콜)로 한 번에 한 행씩 요청했습니다. 순번은 영상의 세로 좌표와 독립된 전송 단위입니다. 실제 회로가 정상 요청 387건과 송신 완료 387건을 기록했고, 호스트가 응답 387건을 확인했습니다. 이 시험에서 순번 건너뜀, 늦은 도착, 직전 순번 반복, 송신 중 다음 요청 도착은 모두 0건이었습니다.

|응답 순번|공개한 24바이트의 해석|검사 방법|
|---|---|---|
|0~383|빨강·초록·파랑과 표식 0xA5를 여섯 번 반복|좌표마다 색을 다시 계산해 표본과 대조합니다.|
|384~385|측정값의 앞 48바이트|식별 문자, 수신 순번, 크기, 오류, 양 끝 화소, 합계와 순서 검사값을 확인합니다.|
|386|남은 측정값 16바이트와 여백 8바이트|프레임 주기, 동기 펄스, 폭 오류, 공백과 여백을 확인합니다.|

[공개 자료](rows.csv)는 각 응답에 들어 있던 16비트 값 열두 개를 전송 순서로 모았습니다. 순번과 24바이트의 16진수 표현만 남겼습니다. 주소, 헤더, 회차 값, 각 단어 뒤에 붙였던 비트 반전 사본과 마지막 검사 단어는 제외했습니다. 공개 파일은 387 × 24 = 9,288바이트의 내용을 담습니다. 원본 프레임의 모든 화소, 링크의 전기적 특성, 실시간 영상 전송률, 원래 패킷 전체의 무결성은 이 파일로 검증할 수 없습니다.

## 표본 좌표를 직접 찾기

순번 0의 처음 네 바이트는 `0c 60 60 a5`입니다. RGB(Red, Green, Blue)는 빨강 12, 초록 96, 파랑 96을 뜻합니다. 이 무늬에서는 첫 화소의 파랑이 프레임 태그 96입니다. 태그는 송신기가 무늬를 바꿀 때 쓰는 값입니다. 수신기가 기록한 프레임 일련번호 92는 수신기 자체의 계수입니다.

순번 10은 앞에서 10 × 6 = 60픽셀을 건너뛴 자리부터 시작합니다. 한 줄의 표본은 64개이므로 처음 네 픽셀은 첫 줄 끝이고 다섯째 픽셀은 다음 줄의 시작입니다. 이 다섯째 값 `ac 74 60 a5`는 원본의 (0, 20)입니다. 두 방향으로 20픽셀씩 건너뛰므로 마지막 표본은 (1260, 700)입니다. 측정값에 들어 있는 원본의 마지막 화소 (1279, 719)와는 위치가 다릅니다.

측정값 영역에서는 낮은 16비트 단어가 먼저 도착하고, 한 단어 안에서는 높은 바이트가 먼저 도착합니다. 순번 384의 첫 네 바이트 `44 35 56 49`를 두 단어로 해석하면 0x4435와 0x5649입니다. 높은 단어를 왼쪽에 놓으면 식별값 0x56494435가 됩니다.

## 같은 검사값을 가진 서로 다른 그림

[검산기](verify.py)는 첫 화소에서 얻은 태그로 원래 무늬 921,600픽셀을 한 번씩 계산합니다. 24비트 색 값을 더하며 32비트를 넘으면 버립니다. 별도의 순서 검사값은 매 픽셀마다 기존 값을 왼쪽으로 5비트 순환시킨 뒤 새 색 값과 배타적 논리합을 취합니다.

|입력|32비트 합계|순서 검사값|첫 색의 파랑|
|---|---:|---:|---:|
|실물 응답의 태그 96|0xFFF8F800|0|96|
|소프트웨어로 계산한 태그 97|0xFFF8F800|0|97|

두 값만 비교했다면 다른 무늬를 구별하지 못했을 것입니다. [반례 시험](controls.py)은 두 무늬의 검사값이 실제로 같고 표본이 달라지는지 확인합니다. 그리고 공개한 순번 10에서 다섯째 화소의 빨강 한 비트만 바꾼 복사본을 만듭니다. 저장된 두 검사값은 그대로지만 좌표별 대조에서 실패합니다. 이 비교가 직접 확인하는 부분은 전체의 1/400에 해당하는 2,304픽셀입니다. 표본 밖의 모든 화소가 정확했다는 증명으로 확대할 수 없습니다.

## 파일만으로 재생하기

Python 3.10 이상에서 이 폴더를 열고 세 명령을 실행합니다. 표준 라이브러리만 사용하며 장비와 네트워크에 접근하지 않습니다.

~~~sh
python -I -B verify.py
python -I -B controls.py
python -I -B draw.py
~~~

첫 명령은 파일의 SHA-256(Secure Hash Algorithm 256-bit, 256비트 해시 함수) 지문을 확인한 뒤 행 수, 표본 2,304개, 측정값 16개를 검사합니다. 수신 순번 92는 원래 기록에서 고정한 값입니다. 색으로 재계산할 수 있는 항목과 구분했습니다. 두 번째 명령은 메모리 안의 복사본에서 마지막 행 손실, 행 순서 교환, 표식 손상, 색 변경, 합계 변경, 여백 손상 여섯 건을 예상한 이유로 거절합니다. 세 번째 명령은 그림을 다시 계산하여 저장한 파일과 대조합니다. 그림 파일이 없을 때만 새로 생성합니다.

실물 시험과 별도로 디지털 모의시험에서 가상의 순번 387과 65535를 요청했을 때 응답하지 않는지 확인했습니다. 모의시험의 두 요청은 실물 387건에 포함하지 않았습니다. 회로 설계, 시험 코드, 실행 자동화, 자료 검산과 문서 작성에 인공지능 도구를 사용했습니다.

## English

An AX7015B generated a 1280 × 720 test pattern and received it through a physical HDMI cable. A second cable carried 387 Ethernet replies from the same board. The first 384 replies held six sampled pixels each. The last three contained measurements from the same frozen frame. The public rows retain 24 bytes per reply after removing network headers, session data and redundant words.

The Python programs above check all 2,304 samples, compare the recorded fields with a scalar model, and rebuild the displayed image. Tags 96 and 97 produce different colors with identical sum and rotate-XOR signatures. Tag 96 was measured on hardware. Tag 97 is an offline counterexample. The exported samples cover one pixel in 400 and cannot establish the correctness of every original pixel. AI tools assisted with design, automation, verification and writing.
