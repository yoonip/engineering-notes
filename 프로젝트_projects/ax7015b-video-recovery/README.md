# 영상 신호 복귀 뒤 718행만 들어온 첫 프레임 | The first frame returned with 718 lines

유효 화면 표시가 돌아오면 곧바로 정상 프레임을 받았다고 판단해도 될까요? AX7015B의 영상 출력과 입력을 케이블로 직접 연결했습니다. 일부 구간만 신호를 생략하고 복귀한 뒤에 첫 두 행이 빠진 프레임을 관측했습니다. [실측 표](frames.csv)와 [검산 프로그램](replay.py)은 시간과 색상 두 가지 단서로 누락 위치를 확인합니다.

The first frame after each of two deliberate data-enable gaps carried 718 active lines. The next frame carried all 720. This experiment used a cable from the video output to the input of one AX7015B. The replay compares two explanations for the missing lines and checks when the circuit accepted another frame record.

## 신호가 돌아온 시점과 데이터가 온전해진 시점

활성 영상 크기는 1,280 × 720입니다. 빈 구간을 포함하면 한 행은 1,650픽셀 클록, 한 프레임은 750행입니다. 설계의 픽셀 클록은 74.25 MHz입니다. 송신기는 계속 클록과 수평 동기(Horizontal Sync, HS)를 내보냈습니다. 수신기는 긴 공백 다음 첫 유효 데이터 표시(Data Enable, DE)가 올라오면 새 기록을 시작합니다. 그다음 기록의 시작까지 걸린 시간도 함께 저장합니다.

| 바꾼 신호 / Deliberate change | 관측한 결과 / Observation | 정상 재진입 / First accepted return |
|---|---|---|
| 4·5번 수직 동기(Vertical Sync, VS) 생략 | 720행, VS 0회 / 720 lines without VS | 6 |
| 11·12번 DE 생략 | 13번에서 718행 / 718 lines at 13 | 14 |
| 18~20번 DE와 VS 생략 | 21번에서 718행 / 718 lines at 21 | 22 |

11·12번에 유효 영상이 없으므로 10번과 13번 사이에는 정상 주기의 세 배가 걸릴 것으로 예상했습니다. 송신 기록은 3,712,500클록이었지만 수신 기록은 3,715,800클록이었습니다. 차이 3,300클록은 정확히 두 행입니다. 13번은 정상 길이보다 3,300클록 짧았습니다. 21번도 같은 양상을 보였습니다.

Each complete raster occupies 1,650 × 750 pixel clocks at a nominal 74.25 MHz. The transmitter keeps the pixel clock and horizontal sync running. A new measurement starts at the first data-enable edge after a long blank. Five deliberately blank slots contribute to longer intervals, leaving 27 observations across 32 numbered slots. The excess of 3,300 receiver clocks before frame 13 matches the shortfall in frame 13.

## 첫 행의 색으로 위치를 찾는 방법

[회로](streams.sv)는 프레임 번호를 빨강에 넣고, 프레임 번호와 행 번호의 하위 8비트를 배타적 논리합(XOR)으로 조합해 초록에 넣습니다. 파랑에는 프레임 번호와 가로 좌표를 더한 값의 하위 8비트를 넣습니다.

13번에서 들어온 첫 화소의 16진수 값은 `0d0f0d`입니다. 초록의 `0f`와 표식 `0d`를 XOR로 조합하면 행 2가 나옵니다. 이어지는 세 행도 3, 4, 5입니다. 검산기는 남은 718행의 합계와 입력 순서에 민감한 회전 검사값을 재구성합니다.

| 13번에서 비교한 경우 / Frame 13 | 합계 / Sum | 회전 검사 / Fold |
|---|---|---|
| 수신 실측 / Measured | f3f6fd00 | 79b05059 |
| 앞 두 행 누락 / Leading rows omitted | f3f6fd00 | 79b05059 |
| 뒤 두 행 누락 / Trailing rows omitted | ecdafd00 | d312ecaa |

수신기가 첫 도착 행을 0번으로 표시하면 이후 919,040화소에서 예상 색이 어긋납니다. 이 값은 위치가 맞지 않은 횟수입니다. 전송 중 독립적으로 손상된 화소 수나 비트 오류율을 나타내지 않습니다.

Red carries the frame number. Green carries that number XOR the low byte of the row index. The first four row headers decode to 2, 3, 4 and 5. The sum and fold computed for the leading-loss case match the receiver. The trailing-loss case differs. These checks constrain where the loss occurred. They cannot establish the internal cause in a video receiver.

## 재계산 | Replay

Python 3.10 이상으로 이 폴더에서 실행합니다. [SystemVerilog 소스](streams.sv)는 영상 생성기와 송·수신을 관측하는 모듈입니다. 판정 시 매 행의 폭, 처음 네 행의 첫 화소, 유효 화소 수, 위치별 내용과 동기 주기를 확인합니다. 검산기는 공개 표에 있는 계수와 검사값을 대조합니다.

~~~console
python -I -B replay.py
short [13, 21]
held [4, 5, 10, 13, 17, 21]
reentry [6, 14, 22]
frames=27 released=21 rejected_mutations=27
~~~

각 구간이 끝날 때 회로는 정상이라면 프레임 표식과 검사값을 갱신하고, 요건이 맞지 않으면 이전 값을 유지합니다. 긴 공백을 포함한 10번과 17번도 시간 요건을 벗어났습니다. `reentry`는 정상으로 다시 채택한 첫 프레임입니다. 실제 판정값은 그 구간이 닫힐 때 확정됩니다. `rejected_mutations`는 표의 보존된 검사값 한 비트만 바꾼 사본을 각 행마다 하나씩 만들어 거절한 결과입니다.

The hardware publishes a tag and a digest only after checking a complete interval. It retains the previous pair if the data or cadence fails. The replay checks the saved decision and rejects 27 one-bit changes to separate copies of the retained digest. This folder contains the generator, monitor, selected measurements and offline checker. Board integration and vendor code are excluded. The experiment did not measure external display blanking or implement full-frame playback.

사용자가 장비와 배선을 준비했고 AI 에이전트가 설계·실험·검산에 참여했습니다. An AI agent assisted with implementation, testing and analysis.
