# 실행형 Post-Silicon Validation 실습 | Executable Validation Labs

기존 기초·심화 노트를 보완하는 재현 가능한 코드 실습입니다. 60개 기술 분야에 대해 개념, 정상·경계·오류 시험, 도구 및 현재 증거를 연결합니다. 이번 배치는 60개 독립 실물 프로젝트를 완성했다는 의미가 아닙니다.

## 실행 검증 상태

| 산출물 | 검증 |
| --- | --- |
| [core_lab.c](core_lab.c) | C11 호스트 실습 12개: GCC/Clang 일반·ASan/UBSan 총 4회, 각 12개 PASS |
| [validation_lab.py](validation_lab.py) | Python unittest 11개 PASS |
| [arm_registers.c](arm_registers.c) | Cortex-A9, Cortex-A72, Cortex-M7 교차 컴파일 및 ELF 확인 PASS (실행하지 않음) |
| [kernel/validation_counter.c](kernel/validation_counter.c) | Linux 6.12.107 x86-64 커널 모듈 빌드 PASS (로드하지 않음) |
| [run_host.sh](run_host.sh) | 로컬 통합 runner 실제 실행 PASS |
| [RESULTS.md](RESULTS.md) | 실제 결과, 버전, 소스 blob SHA, 제한 사항 |

## 분야별 60개 시험 계획

- [부팅·ARM·저수준 시스템](01-boot-and-architecture.md) — 10개 분야
- [Linux·RTOS·펌웨어](02-os-and-firmware.md) — 11개 분야
- [메모리·DMA·고속 인터커넥트](03-memory-and-interconnect.md) — 10개 분야
- [주변장치·RTL·디버깅](04-interfaces-and-rtl.md) — 13개 분야
- [특성 분석·신뢰성·양산](05-characterization-and-ras.md) — 11개 분야
- [자동화·성능·가속기·기여](06-infrastructure-and-ai.md) — 5개 분야

## 재현

Linux 환경 또는 WSL에서 GCC, Clang, Python 3.10 이상, GNU coreutils, binutils 및 pthread 개발 환경을 준비합니다. 커널 모듈은 별도로 호환되는 kernel headers와 make가 필요합니다.

```bash
bash run_host.sh
```

runner는 임시 디렉터리만 사용하고 오류 시 종료합니다. 실제 MMIO 접근, flash 쓰기, reboot, kernel module load를 수행하지 않습니다.

커널 빌드(실행 중인 커널의 헤더가 설치된 경우):

```bash
make -C /lib/modules/$(uname -r)/build M="$PWD/kernel" W=1 modules
```

모듈 로드는 호스트에서 자동 실행하지 않습니다. 별도 테스트 VM에서만 /dev/validation_counter 읽기, inc/reset 명령, 잘못된 명령 및 부분 읽기를 검증합니다. 카운터는 가상 소프트웨어 상태이며 실제 장치 레지스터가 아닙니다.

## 코드 읽기

- W1C의 쓰기 값은 지울 비트의 mask입니다. 실제 레지스터에서는 TRM의 접근 권한, reset value와 reserved-bit 규칙이 우선입니다.
- DMA cache 실습은 RAM/cache 두 값으로 표현한 교육용 모델입니다. 실제 Linux 드라이버는 DMA API와 적절한 장치 ordering을 사용합니다.
- SPSC 큐는 실제 pthread 두 개의 release/acquire 접근을 검증합니다. x86-64 실행 통과만으로 ARM 약한 메모리 모델의 모든 동작을 보증하지 않습니다.
- AXI 검사는 aligned INCR burst의 제한된 규칙만 다루며 전체 프로토콜 checker가 아닙니다.
- BER은 독립적인 bit error와 고정된 표본 크기를 가정합니다. zero observed errors는 실제 BER=0을 의미하지 않습니다.
- Shmoo/PVT/ATE/전력 계산은 synthetic input이며 실물 제품의 마진, 수율, 전력 특성을 증명하지 않습니다.

## Upstream 기여 원칙

실제 공식 프로젝트 버전을 고정한 뒤 사양과 관측의 불일치를 최소 재현으로 분리합니다. 최초 실패 raw log, 환경, 기대/실제 결과, 수정 전후 재현, regression 결과를 포함합니다. 교육용 fault injection을 upstream 결함으로 보고하지 않습니다. 미확인 이슈는 가설 상태로 유지하며 보고나 패치는 별도 실제 증거가 확보된 경우에만 진행합니다.

## 공식 문서 / 시작점

- [Arm Architecture Reference Manuals](https://developer.arm.com/Architectures)
- [AMD Zynq-7000 TRM UG585](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM)
- [U-Boot documentation](https://docs.u-boot.org/)
- [Linux device I/O](https://docs.kernel.org/driver-api/device-io.html)
- [Linux DMA API HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html)
- [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)
- [Devicetree Specification](https://www.devicetree.org/specifications/)
- [Linux PCI documentation](https://docs.kernel.org/PCI/index.html)
- [QEMU system emulation](https://www.qemu.org/docs/master/system/index.html)
- [Linux KUnit](https://docs.kernel.org/dev-tools/kunit/index.html)
- [Linux kselftest](https://docs.kernel.org/dev-tools/kselftest.html)

