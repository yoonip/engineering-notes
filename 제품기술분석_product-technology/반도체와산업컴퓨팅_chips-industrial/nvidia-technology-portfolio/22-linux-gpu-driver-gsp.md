# 22. NVIDIA Linux GPU Driver·GSP·DRM·UVM: 커널과 펌웨어 설계

기준일 2026-12-28. NVIDIA 공개 kernel module repository 기반 독립 소프트웨어/하드웨어 경계 리뷰. 실제 NVIDIA driver build/load, module replacement, firmware update는 NOT_RUN. [목차](README.md).

## 1. GPU driver는 하나의 파일이 아니다

~~~mermaid
flowchart TD
    A[Application: CUDA / graphics / compute] --> B[User-mode runtime and driver libraries]
    B --> C[Linux kernel driver interface]
    C --> D[GPU resource management]
    C --> E[UVM memory management]
    C --> F[DRM / modeset / display]
    D --> G[GPU / GSP firmware interface]
    E --> H[Host and GPU memory subsystem]
    F --> I[Display pipeline where supported]
    G --> J[GPU execution engines]
~~~

GPU Driver는 application의 allocation, context, command submission, synchronization 및 device lifecycle을 OS와 연결한다. GPU firmware는 device 안에서 수행되는 management/control 기능과 관계된다. 실제 기능 분할은 세대·driver branch별로 달라지므로 공개 인터페이스를 기준으로 설명한다.

## 2. 공개 repository의 범위

2026-12-28 확인한 NVIDIA open-gpu-kernel-modules README는 version **620.85.02**의 소스라고 명시한다 [1]. 대응하는 GSP firmware 및 user-space driver component가 같은 release에 맞아야 한다. Turing 이후 GPU 및 x86_64/AArch64 대상 build를 설명하지만 제품별 feature support는 별도 README를 확인해야 한다.

| 경로 또는 모듈 | 분석 범위 |
|---|---|
| kernel-open/nvidia/ | Linux kernel interface layer for nvidia.ko |
| kernel-open/nvidia-uvm/ | UVM kernel integration |
| kernel-open/nvidia-drm/ | Linux DRM integration |
| kernel-open/nvidia-modeset/ | modeset integration |
| src/nvidia/ | OS-agnostic resource-management code |
| src/nvidia-modeset/ | modeset code |
| src/common/ | shared utility code |

Open GPU kernel modules가 공개되어 있다고 CUDA user-space driver와 GSP firmware 전체, GPU RTL까지 open source라고 해석할 수 없다. Nouveau와 NVIDIA open modules는 별도 driver ecosystem이며 동일한 binary compatibility를 가정하지 않는다.

## 3. Kernel vs user-space vs firmware

| 기능 | 핵심 계약 | 장애 시 확인할 항목 |
|---|---|---|
| PCI device probe | device identity and OS binding | BDF, expected driver, kernel log |
| GPU init | driver ↔ firmware compatibility | exact versions, initialization status |
| resource allocation | context and memory ownership | API error and allocation accounting |
| command submission | valid queue/work submission | application and driver completion |
| synchronization | CUDA events / fences / interrupts | dependency and completion evidence |
| memory translation | mapping and fault handling | UVM state and approved telemetry |
| display | DRM/modesetting | connector/display configuration |
| shutdown | cleanup of resources | lifecycle, errors, reference state |

GSP(GPU System Processor)는 지원되는 NVIDIA GPU에서 일부 GPU resource management 기능을 수행하는 firmware processor다. Firmware에 일부 작업을 위임해도 host kernel이 OS resource ownership, permissions, memory mappings 및 application-facing contract에서 없어지는 것은 아니다.

## 4. Linux device lifecycle과 Post-Silicon bring-up

~~~mermaid
stateDiagram-v2
    [*] --> PCIEnumerated
    PCIEnumerated --> DriverBound
    DriverBound --> FirmwareReady
    FirmwareReady --> DeviceReady
    DeviceReady --> ContextCreated
    ContextCreated --> WorkSubmitted
    WorkSubmitted --> WorkCompleted
    WorkCompleted --> ContextCreated
    ContextCreated --> ContextDestroyed
    ContextDestroyed --> DeviceReady
~~~

이 상태도는 검증을 위한 개념 모델이며 실제 proprietary driver state machine이 아니다. PCI enumeration이 완료되어도 GSP initialization 또는 context 생성이 실패할 수 있다. 반대로 GPU kernel 실행이 성공해도 display path와 UVM의 모든 기능을 검증한 것은 아니다.

Failure classification:
| 관측 | 우선 확인 |
|---|---|
| lspci에 GPU 없음 | 플랫폼 power/clock/reset, link 및 board 상태 |
| GPU는 보이지만 driver 없음 | supported device, module binding, kernel ABI |
| driver load 후 nvidia-smi 실패 | matching driver/firmware/user libraries, init log |
| CUDA context 실패 | runtime compatibility, resource availability |
| compute 성공·display 실패 | DRM/modeset path, display configuration |
| managed memory만 실패 | allocation type, UVM capability, synchronization |

각 행은 가능한 원인 분류이며 실제 원인을 확정하지 않는다.

## 5. 버전 관리와 reproducible build

Kernel modules는 Linux kernel headers/configuration, compiler, symbol version, module signature policy 및 user-mode version에 의존할 수 있다. Driver source release와 실제 loaded module version, GSP firmware 및 installed user libraries를 별도 evidence로 남긴다.

| metadata | 목적 |
|---|---|
| OS/kernel release and config | build/ABI boundary |
| CPU architecture | x86_64 vs AArch64 |
| module version/source tag | reproducibility |
| firmware and user-space version | compatibility |
| GPU PCI ID and SKU | supported hardware |
| compiler toolchain | build traceability |
| artifact hash | exact source/build identity |

이 보고서는 driver를 교체하거나 kernel module을 실제로 build/install하지 않았다. 운영체제 보안 설정을 변경하거나 module signature를 우회하는 절차도 포함하지 않는다.

## 6. 읽기 전용 상태 확인

본인이 관리하는 Linux GPU host에서만:
~~~bash
uname -r
uname -m
lspci -nnk
lsmod
modinfo nvidia
modinfo nvidia_uvm
nvidia-smi -L
nvidia-smi -q
journalctl -k -b --no-pager
~~~

설치되지 않은 command/module은 환경 제약으로 기록한다. 로그에는 GPU UUID, host identity 등의 정보가 포함될 수 있으므로 공개 업로드 전 필요한 항목만 추출하고 식별 정보를 마스킹한다. 명령 실환경 실행은 NOT_RUN.

## 7. Driver qualification matrix

| ID | layer | required evidence |
|---|---|---|
| DR01 | PCI identity | expected enumeration and driver binding |
| DR02 | version | compatible kernel/GSP/user components |
| DR03 | init | documented successful initialization |
| DR04 | context | create/destroy on supported runtime |
| DR05 | memory | allocation/data correctness |
| DR06 | execution | known-answer test |
| DR07 | sync | expected completion and event ordering |
| DR08 | UVM | supported behavior and reference |
| DR09 | DRM | authorized display configuration |
| DR10 | resource lifecycle | repeated normal start/stop |
| DR11 | recovery | vendor-supported controlled recovery plan |
| DR12 | regression | kernel/driver/firmware version evidence |

## 8. 리더 판단

하드웨어 검증의 관점에서 driver failure를 곧 silicon defect로 분류하면 안 된다. 먼저 hardware discovery, driver version, firmware initialization, context lifecycle, memory contract 및 application correctness를 차례로 확인한다. 이후 hardware-specific logs와 실제 실패 조건이 일관되게 재현될 때 root cause 후보를 좁힌다.

## 원문
- [1] [NVIDIA Linux Open GPU Kernel Modules](https://github.com/NVIDIA/open-gpu-kernel-modules)
- [2] [620.85.02 Linux driver: open kernel modules](https://us.download.nvidia.com/XFree86/Linux-x86_64/620.85.02/README/kernel_open.html)
- [3] [Linux DRM documentation](https://docs.kernel.org/gpu/drm-internals.html)
