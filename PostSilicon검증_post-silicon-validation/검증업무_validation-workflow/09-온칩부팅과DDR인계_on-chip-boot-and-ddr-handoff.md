# 온칩 부팅과 DDR 인계 검증 | On-Chip Boot and DDR Handoff Validation

부팅에서 “DDR 준비 완료”가 마지막으로 보였다고 가정합니다. 먼저 그 문구가 PHY 훈련 성공인지, CPU가 DDR에 값을 써서 다시 읽은 결과인지 확인합니다. 두 단계가 통과했더라도 다음 이미지가 실행됐는지는 그 이미지가 남긴 별도 표시로 확인해야 합니다. 이 실습은 한 장의 타임라인에 관측 지점을 올려 첫 누락 지점을 찾는 방법을 다룹니다.

일부 SoC는 내장 Boot ROM이 첫 부트로더를 온칩 SRAM에 올립니다. 이 코드는 외부 DDR이 준비되기 전에도 온칩 메모리의 스택과 공간을 이용해 클록·DDR 컨트롤러·PHY를 초기화할 수 있습니다. 예를 들어 AMD Zynq-7000의 보통 부팅 경로는 첫 부트로더(FSBL)를 온칩 메모리(OCM)에 적재한 뒤 다음 이미지를 DDR에 올리고 제어를 넘깁니다. 같은 문서는 저장 위치에서 직접 실행하는 XIP 예외도 설명합니다. U-Boot의 xPL 문서는 구성에 따라 앞 단계들이 생략될 수 있고, SPL이 SDRAM을 준비해 다음 소프트웨어를 올리는 예를 보여 줍니다. 실제 보드의 단계 이름과 실행 위치는 부팅 문서와 해당 이미지의 링커 맵에서 확인합니다. [AMD UG585 v1.15, FSBL/User Code Execution](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/FSBL/User-Code-Execution) · [U-Boot Generic xPL Framework](https://docs.u-boot.org/en/stable/develop/spl.html#u-boot-boot-phases)

## 관측 지점과 판정 범위

| 표시 | 관측 지점 | 확인할 수 있는 범위 |
| --- | --- | --- |
| `reset_release` | 보드 회로도가 가리키는 리셋 신호를 전원 및 기준 클록과 같은 시간축에 둡니다. | 기준으로 삼은 리셋의 해제 시각입니다. 전원 LED는 전체 전원 레일과 기동 순서를 대표하지 않습니다. |
| `onchip_enter` | DDR 초기화 전 첫 부트로더의 단계 코드 또는 검증된 초기 GPIO 표식을 관측합니다. | 해당 코드가 표식을 남길 만큼 실행됐습니다. 코드와 스택이 실제로 온칩에 있다는 근거는 이미지의 링커 맵에서 확인합니다. |
| `train_start` / `train_done` | 초기화 진입 및 PHY 보정 결과를 기록합니다. 실패 시 지원되는 상태를 최초 오류로 저장합니다. | 시작과 성공이 확인되는 경계입니다. 성공 표시는 해당 프로파일의 보정 절차 결과를 뜻합니다. |
| `probe_pass` | CPU에서 예약된 DDR 검사 영역에 알려진 값을 쓰고 다시 읽어 일치했을 때만 기록합니다. | 해당 주소·길이·패턴에서 읽기와 쓰기가 관측됐습니다. 캐시 안에서만 왕복한 경우를 구별하는 근거가 필요합니다. |
| `handoff_call` | 적재기에서 이미지·인계 조건을 확인한 뒤 제어를 넘기기 직전에 기록합니다. | 호출 지점까지 도달했습니다. CPU가 목적지 코드에서 실행 중이라는 사실은 다음 표시로 확인합니다. |
| `next_enter` | 다음 단계가 진입점 근처에서 서로 구별되는 표시를 직접 남깁니다. | 그 단계에서 자체 표식을 내보낼 수 있었습니다. 다음 이미지 전체의 실행 성공은 별도 시험 항목입니다. |

초기 로그와 다음 단계 로그는 서로 다른 콘솔 설정이나 클록을 사용할 수 있습니다. GPIO·초기 UART·하드웨어 트레이스 중 실제 캡처한 경로를 기록하고, 동일한 시간 기준과 해당 부팅의 식별자를 연결합니다. 정상 이미지에서 모든 표시가 포착되는지 대조하고, GPIO라면 트리거·채널·최소 펄스 폭·샘플링 설정을 남깁니다. 장비와 회로도에 따라 접근 가능한 관측점이 다릅니다. 이 글의 표식은 모두 가상입니다.

## DDR 훈련과 실제 읽기·쓰기

DDR PHY의 훈련은 외부 메모리에서 데이터 스트로브와 데이터의 도착 시간 등을 맞추는 과정입니다. AMD PG353 v1.0의 Versal Soft DDR4 IP 예시에서 `init_calib_complete`는 보정 성공을, `cal_r*_status`는 랭크별 단계 상태를 나타냅니다. 이 신호들은 문서의 특정 IP에서 쓰는 예입니다. 보드의 실제 컨트롤러 문서에서 성공·실패·진행 표시와 읽을 수 있는 진단 항목을 확인합니다. [AMD PG353 v1.0, DDR4 Debug Signals 표](https://docs.amd.com/r/en-US/pg353-versal-acap-soft-ddr4-mem-ip/DDR4-Debug-Signals-Used-in-Vivado-Design-Suite-Debug-Feature)

예약 영역 시험은 소유권이 확보된 범위에서만 수행합니다. 다음 이미지 적재 위치, 스택, 인계 정보, 다른 코어·장치가 쓰는 영역과 겹치지 않는지 메모리 맵과 초기화 로그에서 확인합니다. 플랫폼에서 지원하는 접근 방식으로 쓰기와 읽기가 외부 DDR까지 갔는지 확인한 뒤, 기대값과 실제값이 일치하면 `probe_pass`를 남깁니다. 예를 들어 쓰고 읽은 값이 같더라도 캐시 적중만으로 읽기가 끝날 수 있습니다. 캐시·메모리 속성의 설정 이력, 지원되는 컨트롤러 관측, ECC·메모리 초기화 상태를 같이 기록합니다. 실제 주소나 캐시 처리 순서는 타깃의 메모리 맵과 소프트웨어 계약을 따릅니다. AMD UG1209의 예시처럼 DDR 초기화 전에는 접근을 제한하고 초기화 뒤 DDR 영역의 메모리 속성을 바꾸는 구현도 있습니다. [AMD UG1209 2025.2, First Stage Boot Loader](https://docs.amd.com/r/2025.2-English/ug1209-embedded-design-tutorial/First-Stage-Boot-Loader)

다음 이미지에 인계할 때는 실제 적재 위치와 진입 주소, 실행 상태와 인수, 양쪽이 전제하는 MMU·캐시 상태, 부트로더가 사용한 저장 매체 및 이미지 빌드를 대조합니다. `handoff_call`이 보이고 `next_enter`만 누락됐으면, 위 조건과 다음 이미지의 표식 출력 경로를 우선 확인합니다. 단일 DDR 영역 검사가 통과해도 다음 이미지의 전체 영역이나 저장 매체에서 읽은 데이터에는 별도 문제가 생길 수 있습니다. [AMD UG821 v13.0, First Stage Bootloader의 인계 설명](https://docs.amd.com/r/en-US/ug821-zynq-7000-swdev/First-Stage-Bootloader)

## 합성 파형 읽기

![온칩 SRAM 진입부터 다음 이미지까지의 가상 표식. 정상, DDR 훈련 완료 누락, 다음 단계 표식 누락, 관측 조기 종료를 같은 0–125 ms 축에서 비교합니다.](실습_examples/ddr_handoff/boot-timing-synthetic.png)

이 그림은 [합성 입력](실습_examples/ddr_handoff/captures.json)으로 만든 시간 그림입니다. 짧은 펄스의 시작은 로그에 넣은 순간이고, 펄스 길이는 가독성을 위한 표시입니다. 훈련 행은 시작부터 완료까지의 구간을 연결합니다. B처럼 완료가 없으면 관측 끝까지 연결해서 보여 주며, 하드웨어가 그 내내 실제 훈련 중이었다는 정보는 주지 않습니다. 점선은 단계 마감, 회색은 관측하지 않은 구간입니다.

| 경우 | 관측 값과 독립 계산 | 다음에 확인할 위치 |
| --- | --- | --- |
| A 정상 | 첫 코드 10 ms, 훈련 20–54 ms, 검사 성공 65 ms, 인계 호출 75 ms, 다음 단계 진입 94 ms입니다. 인계 뒤 허용 25 ms이므로 94 ms는 마감 100 ms 내에 있습니다. | 정상 캡처가 현재 이미지와 같은 표식을 제공하는지 기준 기록으로 보존합니다. |
| B 훈련 완료 누락 | 훈련은 20 ms에 시작했고 허용 시간은 50 ms입니다. 70 ms를 지나 125 ms까지 기록했으나 완료·실패 비트가 없습니다. | PHY 상태의 진행 여부, 가장 먼저 어긋난 채널과 랭크, 훈련 설정, 리셋을 확인합니다. |
| C 인계 표식 누락 | 75 ms 인계가 보이고 125 ms까지 기록했지만 100 ms 기한 안에 다음 이미지의 표시가 없습니다. | 진입 주소와 호출 계약, 적재 이미지, 진입 직후 예외 또는 관측 채널 변경을 봅니다. |
| D 관측 조기 종료 | 인계 호출은 같지만 관측이 83 ms에 끝났습니다. 마감까지 남은 17 ms의 기록이 없습니다. | 같은 트리거로 관측 길이를 늘려 마감까지 포착합니다. |

진단 자료에는 재현 당시의 이미지·메모리 설정 빌드, 물리 보드·DRAM 조합, 부팅 방식, 첫 오류 시각과 상태를 같이 남깁니다. 가상 사례의 P1에서는 40 ms에 CH1·R0의 읽기 게이트 오류가 최초로 기록됩니다. 반복해서 같은 위치가 나오면 같은 보드와 이미지에서 지원되는 대조 프로파일 P0와 비교하며, 주파수 외에 바뀐 타이밍·트레이닝 항목도 표에 넣습니다. P1에서만 오류가 나더라도 배선이나 메모리 부품 하나를 곧바로 지목하기 어렵습니다. 어떤 조건에서 처음 오류가 나고 어느 관측에서 사라지는지부터 확인합니다. [DDR 훈련과 메모리 진단](../심화검증_advanced/19-DDR훈련과메모리진단_ddr-training-and-debug.md)

## 디버거가 부팅 경로를 바꾼 경우

실패가 나온 부팅을 관측하기 전에 디버거가 리셋을 걸거나 코어를 정지시키면 부팅 경로와 시간이 달라질 수 있습니다. 일부 디버그 초기화 절차는 클록과 DRAM을 직접 준비하므로, 원래 부트로더가 해야 할 일이 이미 끝나 보일 수 있습니다. 먼저 독립 캡처로 자연 부팅의 조건을 기록하고, 디버거를 사용한 획득은 리셋 종류·정지 여부·초기화 스크립트 사용 여부와 함께 표기합니다. 실습에서 39 ms 디버그 리셋이 있는 입력은 별도 결과로 분류합니다. 125 ms 길이의 기록이라도 그 안에 관측기 공백이 있었다면 표식 누락만으로 실패를 확정할 수 없습니다. [OpenOCD User’s Guide, Reset Configuration](https://openocd.org/doc/html/Reset-Configuration.html)

## 실행과 결과

[판정 코드](실습_examples/ddr_handoff/check_handoff.py)와 합성 입력만 있으면 Python 3.10 이상에서 실행할 수 있습니다. GitHub에서 두 파일을 같은 디렉터리에 두고 아래 명령을 실행합니다. 판정은 표준 라이브러리만 사용하고, 파형을 다시 만들 때만 `matplotlib`가 필요합니다. 입력의 기대값은 각 사례의 시각과 마감에서 미리 계산해 작성했습니다.

```bash
python -X utf8 -B check_handoff.py  # -X utf8은 UTF-8 모드, -B는 바이트코드 캐시 생성을 끕니다.
python -X utf8 -B -O check_handoff.py  # -O는 최적화 모드에서도 기대값 검사가 실행되는지 확인합니다.
python -X utf8 -B check_handoff.py --plot boot-timing-local.png  # --plot에 생성할 합성 파형의 파일 이름을 전달합니다.
```

판정은 관측이 이어진 범위와 단계 마감을 비교합니다. 마침 표시가 없을 때 캡처가 마감을 포함했는지가 C와 D를 가르는 부분입니다.

```python
deadline = previous + budget  # 이전에 관측한 단계 시각에 이번 단계 예산을 더합니다.
if time is None:  # is None으로 현재 단계의 표식이 기록되지 않았는지 확인합니다.
    verdict = "milestone_missing" if end >= deadline else "insufficient_capture"  # 조건 표현식으로 마감까지 관측했는지 구별합니다.
    return verdict, step, deadline  # 결과, 최초 누락 단계, 그 단계의 마감 시각을 반환합니다.
```

Python 3.13.14의 기본 모드와 최적화 모드에서 각각 10/10 사례가 기대값과 일치했습니다. 아래는 기본 실행의 일부입니다. 정상·실패·시간 조건을 모두 실행했으며, 물리 보드에 명령을 보내거나 계측하지 않았습니다.

```text
training_explicit_failure: training_failed [train_done @ 40 ms] CH1/R0/read gate (P1)
training_stalled: milestone_missing [train_done @ 70 ms]
probe_mismatch: probe_failed [probe_pass @ 65 ms]
handoff_marker_missing: milestone_missing [next_enter @ 100 ms]
handoff_partial_capture: insufficient_capture [next_enter @ 100 ms]
handoff_recorder_gap: ambiguous_coverage_gap [- @ - ms]
debug_reset_during_training: debug_perturbed [- @ 39 ms]
handoff_at_deadline: complete [- @ - ms]
handoff_after_deadline: milestone_late [next_enter @ 100 ms]
PASS 10/10 synthetic captures
```

## English summary

This lab ties reset release, on-chip loader entry, DDR training, a reserved DDR write/read probe, and next-stage execution to separate observations. The host-only classifier distinguishes a missing marker after its deadline from a capture that ended early, a recording gap, and a debugger reset. A synthetic timing plot and independent expected results make each case reproducible. On hardware, verify memory ownership and cache behavior, capture the earliest PHY error, and use a marker emitted by the destination image.
