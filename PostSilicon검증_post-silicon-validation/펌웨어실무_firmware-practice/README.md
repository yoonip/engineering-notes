# 펌웨어 실무 | Firmware Practice

[Post-Silicon 검증 목차](../README.md)

펌웨어의 첫 명령부터 호스트가 결과를 읽을 때까지 따라갑니다. 초기화와 메모리 배치, 주변 장치 접근, RTOS의 시간과 버퍼, 배포와 업그레이드에 필요한 파일을 각 단계에서 다룹니다.

| 주제 | 실무에서 확인할 산출물 |
| --- | --- |
| [부팅 코드와 링커 맵](01-부팅코드와메모리맵_startup-and-linker.md) | 시작 코드, ELF와 링커 맵, 초기값 복사와 초기화 범위, 첫 로그의 위치 |
| [레지스터와 인터럽트 드라이버](02-레지스터와인터럽트드라이버_register-and-interrupt-drivers.md) | 레지스터 명세, 읽기·쓰기의 부수 효과, IRQ 핸들러, 상태를 지우는 규칙 |
| [RTOS와 실시간 작업](03-RTOS와실시간작업_rtos-scheduling-and-work.md) | 작업·우선순위·큐·버퍼 소유권, 응답 시간과 일시적 블로킹 |
| [펌웨어 판본과 업데이트 검증](04-펌웨어판본과업데이트검증_firmware-build-and-update-validation.md) | 서로 맞는 이미지·빌드·로그, 시험 부팅과 확정, 중단과 복구 |
| [호스트 인터페이스와 드라이버 계약](05-호스트인터페이스와드라이버계약_host-driver-contracts.md) | MMIO·DMA·사용자 ABI를 나누는 계약, 완료 헤더의 바이트·판본·요청 세대 |
| [보드 지원 패키지와 장치 구성](06-BSP와장치구성_bsp-device-configuration.md) | Devicetree·Kconfig·핀 설정, 최종 빌드 구성과 드라이버 초기화 |
| [워치독과 리셋 원인 검증](07-워치독과리셋원인_watchdogs-and-reset-causes.md) | 유휴 상태와 작업 정체 구별, 리셋 원인 플래그, 부팅 번호와 최초 실패 기록 |

부팅이 막히면 01장과 [새 보드의 첫 전원과 고장 분리](../하드웨어실무_hardware-practice/02-새보드첫전원과고장분리_board-first-power-and-debug.md)를 함께 읽습니다. 부팅 뒤 응답이 오지 않는다면 IRQ·큐·완료 기록을 따라가며 [가상 센서 보드 통합 실습](../검증업무_validation-workflow/05-가상센서보드통합실습_sensor-board-acceptance.md)의 시간 판정과 데이터 판정을 비교합니다.

## English summary

Follow the firmware from the reset code and memory map through interrupts, RTOS tasks, image updates, and the host driver contract. Trace the configuration used in a board build and preserve the first failure across watchdog resets.
