# 04. 추가 실무 도구 및 검증 인프라 | Advanced Toolkit and Workflow

[실습실 목차](README.md) · [기존 197개 도구](../검증도구와실행환경_validation-toolchain.md)

기존 카탈로그의 부족한 분야와 하위 도구를 보강하는 76개 항목이다. 이전 도구군의 세부 기능(예: U-Boot sandbox, perf c2c)도 독립적인 활용 사례로 포함하므로 모두 기존과 중복되지 않는 새로운 제품 수로 계산하지 않는다. 일부 링크는 상세 제품 매뉴얼이 아닌 공식 프로젝트/벤더 진입점이다. 지원 버전, 장치, license 및 privilege는 개별 확인한다. 특정 회사의 내부 사용을 확인한 목록은 아니다.

## 1. ELF·디버그·커널 분석

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [gdbserver](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Server.html) | Linux 사용자 프로세스 원격 디버그 | 승인한 test process에 연결. OpenOCD와 구분. |
| [Ghidra](https://ghidra-sre.org/) | 소유/사용 허가된 firmware의 정적 분석 | 정확한 ISA/base address, 추정 심볼과 실제 심볼 구분. |
| [LIEF](https://lief.re/) | ELF/PE 등 바이너리 구조의 프로그램 분석 | ELF header/segment 검사 자동화. |
| [LLVM lld](https://lld.llvm.org/) | LLVM 계열 링커 | 링커 맵, relocation, GNU ld 결과 비교. |
| [pahole](https://git.kernel.org/pub/scm/devel/pahole/pahole.git/) | DWARF/BTF 기반 struct 배치/padding 확인 | pahole -C 구조체명 vmlinux; 디버그 정보 필요. |
| [elfutils / eu-stack](https://sourceware.org/elfutils/) | ELF/DWARF 및 stack 분석 | core와 정확히 같은 바이너리/심볼 사용. |
| [coredumpctl](https://www.freedesktop.org/software/systemd/man/latest/coredumpctl.html) | systemd application crash 조회 | coredumpctl list; 승인된 core만 분석. |
| [drgn](https://drgn.readthedocs.io/en/latest/) | Python 기반 커널 crash/live state 탐색 | 정확한 vmlinux, vmcore/권한 및 DWARF/BTF 지원 확인. |
| [bpftool / libbpf](https://docs.kernel.org/bpf/) | 지원 eBPF 프로그램·맵·BTF 및 계측 코드 | bpftool prog show, bpftool map show; attach는 승인 후. |
| [rtla](https://docs.kernel.org/tools/rtla/index.html) | 실시간 Linux 지연 및 OS/hardware noise | rtla --help; timerlat/osnoise 선택, 전용 호스트. |
| [rt-tests / cyclictest](https://git.kernel.org/pub/scm/utils/rt-tests/rt-tests.git/) | 스케줄링 wake-up latency 분포 | cyclictest --help; 실시간 우선순위가 호스트에 영향. |
| [osnoise tracer](https://docs.kernel.org/trace/osnoise-tracer.html) | IRQ·thread 등의 실행 간섭 관측 | 지원 tracefs/tracer, 측정 오버헤드 기록. |
| [perf c2c](https://perf.wiki.kernel.org/) | 지원 PMU의 cache-line sharing/경합 분석 | 지원 이벤트/권한 확인, coherency 버그 확정과 구분. |

## 2. 부팅·펌웨어 관리·원격 보드

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [U-Boot sandbox](https://docs.u-boot.org/en/latest/arch/sandbox/sandbox.html) | 실물 없이 공통 bootloader logic 시험 | make sandbox_defconfig; make; ./u-boot. |
| [tio](https://tio.github.io/) | serial console/log | tio --help; 실제 tty/baud 확인. |
| [dfu-util](https://dfu-util.sourceforge.net/) | USB DFU 식별 및 지원 firmware 전송 | dfu-util -l; flash는 승인 후. |
| [fastboot / Android platform-tools](https://developer.android.com/tools/releases/platform-tools) | 지원 기기 bootloader/USB 확인 | fastboot devices; unlock/flash/erase는 데이터 영향. |
| [NXP UUU](https://github.com/nxp-imx/mfgtools) | 지원 i.MX BootROM/프로그램 환경 | 승인된 script/대상 확인, STM32/Zynq 공통 툴 아님. |
| [flashrom](https://www.flashrom.org/) | 지원 flash programmer 및 장치 관리 | 호스트 flash probe/write도 영향 가능. 대상/전압 확인. |
| [fwupd / fwupdmgr](https://fwupd.org/) | 지원 장치 firmware 조회/관리 | fwupdmgr get-devices; update는 승인 후. |
| [tpm2-tools](https://tpm2-tools.readthedocs.io/) | 지원 TPM capability/PCR 확인 | tpm2_getcap properties-fixed; clear/ownership 변경 금지. |
| [swtpm](https://github.com/stefanberger/swtpm) | TPM software emulator | VM 통합; 실제 TPM silicon 시험과 구분. |
| [OpenBMC](https://github.com/openbmc/openbmc) | 지원 BMC Linux 펌웨어 환경 | 서버 sensor/event/management 검증 환경. |
| [IPMItool](https://github.com/ipmitool/ipmitool) | 지원 BMC sensor/status/SEL | ipmitool sensor list; 승인된 BMC/credential. |
| [Redfish API](https://www.dmtf.org/standards/redfish) | 서버 관리 표준 API | 승인 endpoint GET/telemetry, 토큰 공개 금지. |
| [U-Boot dumpimage](https://docs.u-boot.org/) | boot image metadata/구조 확인 | dumpimage -l image.ub; 서명 검증과 metadata 구분. |

## 3. 성능·메모리·가상화

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [LIKWID](https://github.com/RRZE-HPC/likwid) | 지원 CPU topology/performance counter | likwid-topology; CPU별 event 지원 확인. |
| [Intel PCM](https://github.com/intel/pcm) | 지원 Intel CPU PMU·메모리 대역폭 | 권한/CPU 모델 확인, Arm에 일반화 금지. |
| [Intel Memory Latency Checker](https://www.intel.com/) | 지원 플랫폼 memory latency/bandwidth | NUMA/load/측정 위치 및 배포 조건 확인. |
| [pmu-tools](https://github.com/andikleen/pmu-tools) | 지원 PMU event/성능 분석 | 해당 CPU 모델/event 확인. |
| [kvm-unit-tests](https://gitlab.com/kvm-unit-tests/kvm-unit-tests) | 지원 KVM/CPU 가상화 인터페이스 시험 | 전용 VM에서 지원 suite 실행. |
| [hwlat tracer](https://docs.kernel.org/trace/hwlat_detector.html) | hardware-related latency gap 관측 | IRQ/CPU 상태 영향 고려, 전용 호스트. |
| [LTP 세부 suite](https://linux-test-project.github.io/) | 커널 기능 및 오류 경로 회귀 | prerequisites/destructive 조건 및 SKIP 확인. |
| [Open MPI](https://www.open-mpi.org/) | 다중 프로세스/노드 통신 workload | NUMA/NIC/workload 병목 분리. |

## 4. 네트워크·센서·스토리지

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [devlink](https://docs.kernel.org/networking/devlink/index.html) | 지원 NIC/switch ASIC 상태/health | devlink dev show; devlink health show. |
| [netperf](https://github.com/HewlettPackard/netperf) | TCP/UDP 요청-응답 성능 | 승인된 실험 네트워크/서버. |
| [sockperf](https://github.com/Mellanox/sockperf) | 소켓 latency/throughput | timestamp/percentile 및 server/client 설정 기록. |
| [TRex](https://trex-tgn.cisco.com/) | 실험용 packet traffic generator | 격리된 승인 NIC/포트만 사용. |
| [DPDK testpmd](https://doc.dpdk.org/guides/testpmd_app_ug/) | 지원 poll-mode NIC 경로 시험 | 전용 포트/hugepages; 관리 NIC 바인딩 변경 금지. |
| [libiio / iio_info](https://github.com/analogdevicesinc/libiio) | 지원 IIO ADC/DAC/sensor 접근 | iio_info --help; context/대상 확인. |
| [mmc-utils](https://git.kernel.org/pub/scm/utils/mmc/mmc-utils.git/) | 지원 MMC/eMMC metadata/상태 | irreversible 설정 명령 주의, 조회 절차 우선. |
| [mtd-utils](https://git.infraroot.at/mtd-utils.git/) | MTD flash 정보/관리 | mtdinfo --help; erase/format/write 금지. |
| [sg3_utils](https://sg.danny.cz/sg/sg3_utils.html) | 지원 SCSI 장치 상태/명령 | sg_inq 등 실제 device/권한 확인. |
| [uhubctl](https://github.com/mvp/uhubctl) | 지원 USB hub port 전원 관리 | 조회부터; port power cycle은 장비/데이터 영향. |
| [Total Phase Data Center](https://www.totalphase.com/) | 지원 USB/I2C/SPI protocol capture | analyzer/속도 확인, payload 보안 주의. |
| [libsigrok / sigrok-cli](https://sigrok.org/) | 계측 capture/decode 자동화 | sigrok-cli --scan; 장비/전압/capture config 확인. |

## 5. 상용 디버그·계측·SI/PI

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [SEGGER Ozone](https://www.segger.com/products/development-tools/ozone-j-link-debugger/) | 지원 target GUI 디버그/trace | ELF와 firmware 버전 일치. |
| [Percepio Tracealyzer](https://percepio.com/tracealyzer/) | 지원 RTOS 이벤트 시각화 | event recorder, buffer loss, timing overhead. |
| [STM32CubeMonitor](https://www.st.com/en/development-tools/stm32cubemonitor.html) | 지원 STM32 변수 모니터링 | 프로브 호환, RAM 접근 영향 확인. |
| [XJTAG](https://www.xjtag.com/) | 지원 BSDL/board boundary scan | netlist/TAP/BSDL 및 안전 drive 조건. |
| [ASSET ScanWorks](https://www.asset-intertech.com/) | 상용 board/processor debug·검사 | 지원 target/fixture/license 확인. |
| [Tektronix DPOJET](https://www.tek.com/) | 지원 scope의 jitter/eye 분석 | 옵션/규격/reference clock/측정 조건. |
| [Keysight FlexDCA](https://www.keysight.com/) | 지원 DCA 및 eye/waveform 분석 | 호환 장비 및 calibration. |
| [Anritsu MP1900A 계열](https://www.anritsu.com/) | 지원 고속 serial BERT/신호 품질 | rate/NRZ·PAM4/module/option 검토. |
| [Siemens HyperLynx](https://eda.sw.siemens.com/) | PCB SI/PI/EM 모델 해석 | stackup/material/model 및 실측 correlation. |
| [NI InstrumentStudio](https://www.ni.com/) | 지원 modular instrumentation 설정/측정 | driver/module/calibration/trigger. |
| [Nordic Power Profiler Kit II](https://www.nordicsemi.com/Products/Development-hardware/Power-Profiler-Kit-2) | 지원 범위 저전력 current profiling | 전압/전류/측정 모드 확인. |
| [Joulescope](https://www.joulescope.com/) | 지원 범위 current/voltage/energy 시간 기록 | range/배선 및 대상 전원 조건. |
| [TI Fusion Digital Power Designer](https://www.ti.com/tool/FUSION_DIGITAL_POWER_DESIGNER) | 지원 TI PMBus/digital power 설정·telemetry | 읽기와 설정 쓰기 구분. |
| [ADI LTpowerPlay](https://www.analog.com/) | 지원 digital power management 관리 | PMIC/interface 확인; 설정 변경 승인. |

## 6. 검증 인프라·재현성

| 도구/공식 진입점 | 해결하는 실무 문제 | 사용 예와 주의사항 |
| --- | --- | --- |
| [OpenHTF](https://github.com/google/openhtf) | 하드웨어 시험 phase/measurement/result | plug를 mock으로 바꾸고 판정부터 검사. |
| [PyVISA-sim](https://pyvisa.readthedocs.io/projects/pyvisa-sim/en/latest/) | VISA backend 모의 실행 | ResourceManager('@sim') 및 YAML model, 실측 아님. |
| [QCoDeS](https://microsoft.github.io/Qcodes/) | 지원 장비 driver/parameter sweep/dataset | limits/ownership/cleanup 별도 정의. |
| [PyMeasure](https://pymeasure.readthedocs.io/) | 계측기 제어/procedure | dummy/mock instrument 먼저 시험. |
| [pytest-timeout](https://github.com/pytest-dev/pytest-timeout) | 테스트 시간 제한 | 강제 종료가 hardware cleanup 보장하지 않음. |
| [pytest-xdist](https://pytest-xdist.readthedocs.io/) | 병렬 software test | 동일 board/계측기 동시 사용 금지. |
| [Allure Report](https://allurereport.org/) | 구조화 test report 시각화 | raw log/version/testcase ID 보존. |
| [tmt](https://tmt.readthedocs.io/) | test metadata/환경/실행 | 격리 환경 및 실행 정책 명시. |
| [Ansible](https://docs.ansible.com/) | 시험 호스트 dependency/configuration | check mode 지원 범위, 승인된 inventory. |
| [Nix](https://nix.dev/) | 재현 환경 및 software dependency 고정 | hardware 접근까지 재현하는 것은 아님. |
| [pre-commit](https://pre-commit.com/) | commit 전 lint/test/format | hook 버전 고정; hardware test 별도. |
| [DVC](https://dvc.org/doc) | 대형 dataset version/pipeline | 원격 저장소 권한/PII 확인. |
| [Syft / CycloneDX](https://github.com/anchore/syft) | SBOM 생성/표준 형식 | firmware/OS dependency 기록. |
| [Cosign](https://docs.sigstore.dev/cosign/) | artifact 서명·검증 | 승인된 key/identity/trust policy. |
| [Polars](https://docs.pola.rs/) | 측정 데이터 대규모 집계 | timestamp/단위/schema/결측 처리. |
| [tshark](https://www.wireshark.org/docs/man-pages/tshark.html) | CLI pcap 분석 | tshark -r capture.pcapng -q -z io,stat,1; 민감 payload 주의. |

## 7. 실무에서는 어떤 도구 조합을 쓰는가

| 업무 | 기본 조합 | 분석할 증거 |
| --- | --- | --- |
| First silicon bring-up | DMM/scope + UART + JTAG + ELF/objdump | rail/reset/clock, ROM/FSBL stage, PC |
| ARM boot regression | U-Boot sandbox/QEMU + serial + dtc + kselftest | boot stage, DT/ACPI, kernel/device |
| DMA integrity | lspci + sysfs + driver trace + pattern oracle + ILA | link/BAR, DMA direction, IRQ, first mismatch |
| Real-time interrupt | cyclictest + rtla + ftrace + scope | wakeup latency, IRQ distribution, GPIO marker |
| SerDes characterization | IBERT + BERT/scope/VNA + Python | bits/errors, lock, eye, calibration |
| System-level power | power analyzer/SMU + SCPI + workload + telemetry | rail power, joules/task, temperature |
| GPU accelerator | golden reference + device runtime + sanitizer + profiler | accuracy, queue/latency, memory, ECC |
| Manufacturing correlation | ATE/STDF + SLT + statistics + FA | unit/lot/bin, test coverage, defect evidence |

하나의 도구를 사용했다고 해당 영역 전체를 검증한 것은 아니다. 조합은 요구사항에서 도출하고 접근할 수 없으면 BLOCKED로 기록한다.

## 8. 계측기 없이 먼저 검증하는 방법

PyVISA-sim은 계측기 통신 소프트웨어를 장비 없이 개발하는 방법이다. 가상 자원의 명령과 응답은 구성에 정의된다. 실제 계측기의 측정 정확도, 전기적 오차 또는 calibration을 제공하는 것은 아니다.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyvisa pyvisa-sim
~~~

~~~python
import pyvisa
rm = pyvisa.ResourceManager("@sim")
try:
    print(rm.list_resources())
    # 사용하는 mock YAML/기본 설정의 자원명과 명령을 확인한 뒤
    # 해당 자원을 open_resource 한다. 장비 주소를 추정하지 않는다.
finally:
    rm.close()
~~~

이 예제는 mock resource enumeration 설명이며 여기서 실행하지 않았다. 실제 mock에는 정상 응답, timeout, malformed numeric response, wrong identity, out-of-range를 넣고 판정기를 검사한다.

## 9. HIL과 CI를 어떻게 연결하는가

~~~mermaid
flowchart LR
  G["Git commit / PR"] --> C["Host CI: build · lint · unit test"]
  C --> A["Versioned artifacts + SHA256"]
  A --> Q["Lab scheduler / approved resource"]
  Q --> B["Board + JTAG + UART + instrumentation"]
  B --> R["Raw outputs + first failure + cleanup"]
  R --> S["Result schema / review / regression report"]
~~~

일반 CI runner는 실제 board USB/JTAG를 보유한다는 보장이 없다. 실제 장비는 별도 HIL runner와 독점 자원 예약, firmware/bitstream의 버전 검증, 안전한 provisioning, 로그 수집, 실패 시 정리와 사람의 검토를 요구한다. 공개 repository에서 임의 외부 PR 코드를 self-hosted lab runner에서 실행하지 않는다.

다음 YAML은 GitHub Actions의 host-only 예시이며 실제 repository workflow를 자동 활성화하지 않는다.

~~~yaml
name: Host validation
on:
  workflow_dispatch:
jobs:
  host:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - name: Build tools
        run: |
          sudo apt-get update
          sudo apt-get install -y build-essential clang
      - name: Host-only tests
        run: |
          cd PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs
          python3 -m unittest -v
          python3 lab.py suite ci-run
      - name: Keep host evidence
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: host-validation
          path: PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/ci-run/
~~~

YAML은 실행하지 않았다. 실제 배포에서는 검토한 action commit SHA로 pinning하고 permissions 최소화, dependency version 고정 및 artifact 공개 범위 확인을 추가한다. firmware upload, reset, 전압 변경 등은 이 host job에 넣지 않는다.

## 10. PowerShell에서 원격 Ubuntu 결과를 수집하는 실무 방식

이미 SSH 접속이 구성된 본인 소유/승인 호스트의 기존 결과 파일을 복사하는 예시다.

~~~powershell
$Remote = "validation-host"
$RunId = "run-001"
$Local = Join-Path $PWD $RunId
if (Test-Path -LiteralPath $Local) {
    throw "Result directory already exists; choose a new RunId."
}
New-Item -ItemType Directory -Path $Local | Out-Null
$Source = "{0}:~/validation/{1}/report.json" -f $Remote,$RunId
scp $Source $Local
if ($LASTEXITCODE -ne 0) { throw "scp failed" }
Get-FileHash -Algorithm SHA256 (Join-Path $Local "report.json")
~~~

SSH alias와 원격 경로는 실제 구성에 맞게 설정한다. 이 스크립트는 원격 보드에서 실행하지 않았다. 원격 manifest의 SHA256과 파일 hash를 대조한다. secret/token/SSH key는 repository에 저장하지 않는다. 같은 run ID로 결과를 덮어쓰지 않는다.

## 11. 실제 엔지니어가 다음 엔지니어에게 전달하는 결과물

~~~
run-001/
  manifest.json       # source/board/config/tool versions, expected limits
  report.json         # verdict, observed/expected, duration, first failure
  serial.log          # 실제 수집한 경우
  kernel.log
  pcie-before.json
  pcie-after.json
  trace.dat           # 실제 capture가 존재하는 경우
  instrument.csv      # 실제 측정한 경우
  sha256.json         # 실제 존재하는 artifact hashes
~~~

파일이 실제로 생성되지 않았으면 목록에 있다고 증거가 생긴 것이 아니다. 요구 증거의 존재 여부와 상태를 manifest에 기록한다. 환경 또는 도구가 없으면 BLOCKED, 모델 검증은 MODEL, 실제 FPGA는 FPGA_HW, 제품 실리콘은 SILICON_HW로 구분한다. 데이터가 누락된 시험을 PASS로 바꾸지 않는다.

### 실패 분석 템플릿

1. 문제 제목: 무엇이 어떤 조건에서 사양과 다르게 동작했는가.
2. 재현 조건: hardware revision, firmware/bitstream/kernel commit/hash, tool versions, host, 전원/온도/clock.
3. 재현 단계: 필요한 사전 상태, 최소 명령, 기대와 실제 결과.
4. 관측 증거: first failure, actual error, timestamp, raw trace/ILA, register snapshot(읽기 안전 확인).
5. 대조 시험: known-good image, 하나씩 바꾼 변수.
6. 원인 가설: 근거와 반증 가능성. 확인되지 않으면 suspected로 표시.
7. 영향 범위/복구: 실패 시 안전 상태, workaround, regression.
8. 첨부: 최소 코드와 로그. 고객 데이터, 사내 IP, credential, 장치 식별 정보는 외부 공개 전 제거.

공급사 또는 오픈소스 프로젝트에 보고할 때 원본 출처, SW/HW revision 및 공개 가능한 최소 재현을 제공한다. 공식 버그로 인정받았다는 표현은 maintainer 확인 또는 issue 상태가 이를 실제 지지할 때만 사용한다.

## 12. 다음 실습

[01 컴파일러·부팅](01-build-debug-boot.md) → [02 Linux·PCIe·DMA](02-kernel-pcie-dma.md) → [03 전기·시스템](03-electrical-system.md) → [실제 실행 결과](README.md#실제-수행한-검증-기록).

공개 자료에서 확인한 핵심 확장 도구: [RTLA](https://docs.kernel.org/tools/rtla/index.html), [devlink](https://docs.kernel.org/networking/devlink/index.html), [drgn](https://drgn.readthedocs.io/en/latest/), [BPF](https://docs.kernel.org/bpf/), [U-Boot sandbox](https://docs.u-boot.org/en/latest/arch/sandbox/sandbox.html), [PyVISA-sim](https://pyvisa.readthedocs.io/projects/pyvisa-sim/en/latest/), [OpenHTF](https://github.com/google/openhtf), [libiio](https://github.com/analogdevicesinc/libiio), [OpenBMC](https://github.com/openbmc/openbmc). 나머지 항목은 프로젝트/벤더 진입점과 적용 방향이며, 전체 링크와 옵션을 개별 실행 검증한 것은 아니다.
