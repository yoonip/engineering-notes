# Linux 커널과 장치 드라이버 | Linux Kernel and Device Drivers

[Post-Silicon 검증 목차](README.md)

Ubuntu에서 PCIe 장치가 목록에 나와도 테스트 프로그램이 장치를 열지 못할 수 있습니다. 반대로 장치를 열 수 있어도 전송이 끝나지 않을 수 있습니다. Linux가 장치를 찾는 단계, 드라이버를 연결하는 단계, I/O가 완료되는 단계를 나누면 어느 경계에서 멈췄는지 확인할 수 있습니다.

## 사용자 공간과 커널 공간

사용자 공간은 일반 프로그램이 실행되는 영역입니다. 커널은 메모리, CPU 시간, 장치 접근을 관리합니다. 파일이나 장치에 접근하려면 일반 프로그램은 시스템 호출을 통해 커널에 일을 요청합니다. 예를 들어 C 라이브러리 함수 `open()`은 시스템 호출을 통해 대상 경로를 열고, 성공하면 열린 대상을 가리키는 파일 디스크립터를 반환합니다. 드라이버는 장치에 따라 `read()`, `write()`, `ioctl()`, `mmap()` 등에 대응하는 기능을 제공합니다. 실제로 지원하는 인터페이스는 드라이버의 명세에서 확인합니다. [Linux man-pages의 시스템 호출](https://man7.org/linux/man-pages/man2/syscalls.2.html), [Linux man-pages의 open(2)](https://man7.org/linux/man-pages/man2/open.2.html), [Linux man-pages의 mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html)

프로세스는 프로그램 실행과 주소 공간 같은 자원을 묶는 단위입니다. 같은 프로세스의 스레드는 주소 공간을 공유하고 각자 실행 흐름과 스택을 갖습니다. Linux 스케줄러는 실행 가능한 태스크 중 어느 것을 어느 CPU에서 실행할지 정합니다. 스레드가 I/O 완료를 기다리며 잠들면 그동안 다른 태스크가 실행될 수 있습니다. 완료 이벤트가 들어와 스레드가 실행 가능해진 뒤에도 CPU를 배정받기까지 시간이 걸릴 수 있습니다. 사용자 프로그램에서 잰 전체 경과 시간에는 장치 동작뿐 아니라 커널 진입, 대기, 알림 처리와 스케줄링도 포함됩니다. [Linux 스케줄러 문서](https://docs.kernel.org/scheduler/), [Linux man-pages의 POSIX 스레드](https://man7.org/linux/man-pages/man7/pthreads.7.html)

| 경로 | 볼 수 있는 내용 | 검증에서 필요한 이유 |
| --- | --- | --- |
| `/dev` | 프로그램이 열 수 있는 문자·블록 장치 노드입니다. 노드의 기능과 권한은 드라이버와 시스템 설정에 따라 정해집니다. | 사용자 프로그램이 열어야 할 경로와 권한을 확인합니다. |
| `/sys` | 커널이 sysfs에 공개한 장치, 버스, 드라이버의 관계와 속성입니다. | PCI 장치의 ID, 배정된 자원, 연결된 드라이버 등을 확인합니다. |
| `/proc` | 프로세스 정보와 커널 상태를 내보내는 가상 파일시스템입니다. | `/proc/interrupts`에서 CPU별 인터럽트 집계를 확인합니다. |

각 파일의 의미는 커널이 공개한 인터페이스 문서에서 확인할 수 있습니다. [Linux sysfs 문서](https://docs.kernel.org/filesystems/sysfs.html), [Linux PCI sysfs 문서](https://docs.kernel.org/PCI/sysfs-pci.html), [Linux proc 문서](https://docs.kernel.org/filesystems/proc.html)

## 장치를 찾은 뒤 드라이버가 하는 일

1. 커널의 PCI 계층은 연결된 장치의 구성 공간을 읽고 공급업체 ID와 장치 ID, 자원 정보를 확인합니다. BDF(Bus, Device, Function)를 쓰면 같은 모델의 장치나 같은 장치의 여러 기능을 구분할 수 있습니다. Linux에서는 앞에 도메인을 붙여 표시하기도 합니다.
2. 대응하는 드라이버를 찾으면 커널이 드라이버의 초기화 진입점인 `probe()`를 호출할 수 있습니다. 드라이버는 필요한 장치 자원을 확보하고, 해당 설계에 맞춰 레지스터 접근과 DMA 주소 폭, 인터럽트 등을 설정합니다.
3. 드라이버가 사용자 공간 인터페이스를 공개한 뒤 응용 프로그램은 요청을 보낼 수 있습니다. 요청의 전달과 장치의 완료는 별개의 사건입니다. 큐에 들어갔다는 응답을 실제 데이터 도착으로 해석하면 오류가 발생한 위치를 놓칠 수 있습니다.

PCI 자원과 인터럽트 설정 순서는 드라이버 작성 지침에서 정리합니다. [Linux PCI 드라이버 작성 지침](https://docs.kernel.org/PCI/pci.html), [Linux 드라이버 바인딩](https://docs.kernel.org/driver-api/driver-model/binding.html)

```mermaid
flowchart LR
    A["사용자 프로그램"] -->|"시스템 호출"| B["커널 드라이버"]
    B -->|"MMIO 접근으로 시작 알림"| C["장치"]
    B -->|"DMA 버퍼 매핑과 소유권 관리"| D["시스템 메모리"]
    C -->|"DMA 데이터 전송"| D
    C -->|"완료 인터럽트"| E["커널의 인터럽트 처리"]
    E -->|"대기 태스크를 깨움"| A
```

그림은 DMA와 완료 인터럽트를 사용하는 구성의 논리적 흐름입니다. 요청 하나가 완료될 때 인터럽트가 하나씩 오는지는 장치와 드라이버가 정합니다. 여러 완료를 묶어 알리거나, 프로그램이 주기적으로 완료를 확인할 수도 있습니다. [Linux Generic IRQ 문서](https://docs.kernel.org/core-api/genericirq.html), [Linux DMA 매핑 가이드](https://docs.kernel.org/core-api/dma-api-howto.html)

## MMIO 매핑과 DMA 매핑

PCI BAR는 장치의 레지스터나 장치 메모리에 접근할 수 있는 주소 창을 나타냅니다. 커널 드라이버는 PCI 자원을 확인하고, MMIO 자원을 매핑한 뒤 `readl()` 또는 `writel()` 같은 장치 접근 함수를 사용합니다. 접근 폭, 오프셋, 바이트 순서, 읽기나 쓰기에 따라 상태가 바뀌는지 여부는 장치 문서에서 확인합니다. [Linux PCI 드라이버 작성 지침](https://docs.kernel.org/PCI/pci.html), [Linux 장치 I/O 접근 문서](https://docs.kernel.org/driver-api/device-io.html)

| 매핑 | 매핑한 뒤 사용하는 주소 | 구분할 점 |
| --- | --- | --- |
| 커널의 MMIO 자원 매핑 | 커널의 장치 I/O 접근 함수에 전달하는 주소입니다. | CPU가 장치 레지스터 또는 장치 메모리에 접근하는 용도입니다. |
| 커널의 DMA 매핑 | 장치가 DMA 전송에 사용하는 주소입니다. | 데이터 버퍼를 장치가 볼 수 있게 하며 매핑 방식에 따라 전송 방향과 소유권을 관리합니다. |
| 사용자 공간의 `mmap()` | 응용 프로그램의 가상 주소입니다. | 드라이버가 공개한 범위와 권한으로만 접근합니다. 매핑 대상과 의미는 이용한 인터페이스가 정합니다. |

접근할 수 있는 범위와 주소는 매핑 종류별 문서에서 확인합니다. [Linux DMA 주소 모델](https://docs.kernel.org/core-api/dma-api-howto.html#cpu-and-dma-addresses), [Linux 장치 I/O 접근 문서](https://docs.kernel.org/driver-api/device-io.html), [Linux man-pages의 mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html)

드라이버가 메모리에 길이와 주소를 기록한 뒤 장치에 시작을 알리는 상황을 생각해 봅니다. 장치가 먼저 시작 알림을 받아 아직 완성되지 않은 디스크립터를 읽지 않게 하려면, 디스크립터의 소유권을 넘기는 순서와 MMIO 접근에 필요한 순서를 각각 보장해야 합니다. 메모리에 놓인 디스크립터는 DMA 메모리 순서 규칙을 따르고, PCIe 레지스터는 MMIO 접근 규칙을 따릅니다. PCIe의 posted write는 CPU의 쓰기 접근이 반환된 뒤에도 장치까지 전달되는 중일 수 있습니다. 해당 접근을 완료시키는 읽기가 필요한 경우에는 드라이버 지침과 장치 명세가 허용한 읽기 대상을 사용합니다. MMIO 쓰기의 도착과 DMA 전송 완료는 각각 확인합니다. [Linux 커널 메모리 배리어 문서](https://docs.kernel.org/core-api/wrappers/memory-barriers.html), [Linux 장치 I/O의 posted write 설명](https://docs.kernel.org/driver-api/device-io.html)

## 인터럽트와 폴링

| 방식 | 동작 | 검증할 항목 |
| --- | --- | --- |
| 인터럽트 | 장치가 이벤트를 알리면 커널이 등록한 처리기를 호출합니다. 드라이버는 완료 상태를 정리하고 필요한 곳에 결과를 전달합니다. | 장치의 완료 상태, 시스템의 IRQ 집계, 애플리케이션이 받은 완료 알림을 따로 봅니다. |
| 폴링 | CPU가 일정 간격을 두거나 정해진 횟수만큼 상태를 반복 확인합니다. | 조회 간격과 타임아웃, 반복 중 CPU 사용량을 함께 봅니다. |
| 인터럽트 후 여러 완료 처리 | 한 번의 알림으로 깨어난 드라이버가 완료 큐에 쌓인 여러 건을 처리할 수 있습니다. | 완료한 요청의 개수는 완료 큐에서 세고, IRQ 수는 알림 경로의 관찰값으로 사용합니다. |

Linux의 `poll(2)`는 파일 디스크립터가 준비될 때까지 기다릴 수 있는 시스템 호출입니다. 따라서 애플리케이션이 `poll()`로 대기하고 내부 장치는 인터럽트로 드라이버에 알리는 구성도 가능합니다. [Linux Generic IRQ 문서](https://docs.kernel.org/core-api/genericirq.html), [Linux man-pages의 poll(2)](https://man7.org/linux/man-pages/man2/poll.2.html)

## Ubuntu 호스트에서 읽기 전용으로 확인하기

아래 예시는 PCIe 장치가 연결된 Ubuntu 쪽에서 Bash로 실행합니다. `lspci`는 pciutils의 명령입니다. 장치 ID나 관련 로그의 상세 항목은 시스템 권한에 따라 일부 생략될 수 있습니다. 보드가 UART만 연결된 상태라면 PCIe 장치 목록 대신 해당 연결 경로를 먼저 확인합니다.

```bash
uname -m                              # -m은 명령을 실행한 시스템의 머신 아키텍처를 출력합니다.
uname -r                              # -r은 실행 중인 커널 릴리스 문자열을 출력합니다.
lspci -Dnnk                           # 전체 PCI 주소와 숫자 ID, 연결된 드라이버를 표시합니다.
read -r -p '목록의 전체 PCI 주소: ' bdf  # -p는 안내를 표시하고 -r은 입력의 역슬래시를 그대로 읽습니다.
if [[ $bdf =~ ^[0-9a-f]{4,8}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]$ ]]; then  # =~는 lspci의 숫자 주소 형식을 정규식으로 확인합니다.
    dev="/sys/bus/pci/devices/$bdf"    # $bdf를 sysfs 장치 경로에 붙입니다.
    if [ -d "$dev" ]; then            # -d는 해당 경로가 디렉터리인지 확인합니다.
        cat "$dev/vendor" "$dev/device" "$dev/resource"  # 식별자와 주소 자원 표를 읽습니다.
        lspci -s "$bdf" -vv           # -s로 대상을 지정하고 -vv로 상세 정보를 표시합니다.
        readlink "$dev/driver"        # 바인딩된 드라이버가 있으면 심볼릭 링크의 대상을 출력합니다.
    fi                                # 장치 경로 확인 분기를 닫습니다.
fi                                    # 주소 형식 확인 분기를 닫습니다.
head -n 12 /proc/interrupts           # CPU별 IRQ 집계의 헤더와 처음 몇 줄을 확인합니다.
journalctl -k -b -n 40 --no-pager     # 현재 부팅의 커널 로그 중 최근 40줄을 출력합니다.
```

`lspci -k`의 `Kernel driver in use`는 연결된 드라이버를 뜻합니다. `Kernel modules`는 해당 장치를 지원할 수 있는 모듈 목록입니다. sysfs의 `resource`는 호스트에 배정된 주소 자원을 텍스트로 보여줍니다. IRQ를 확인할 때는 해당 장치나 드라이버의 이름으로 `/proc/interrupts` 전체에서 줄을 찾고, 실험 전후의 같은 줄을 비교합니다. [pciutils의 lspci 매뉴얼](https://github.com/pciutils/pciutils/blob/master/lspci.man), [Linux PCI sysfs 문서](https://docs.kernel.org/PCI/sysfs-pci.html), [systemd의 journalctl 매뉴얼](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)

## 예제 · 장치는 보이는데 응용 프로그램은 타임아웃이 난 경우

아래는 진단 순서를 익히기 위한 가상 사례입니다. 같은 장치의 상태를 확인했다는 전제에서 관찰 결과를 나누어 판단합니다.

| 관찰 | 우선 판단할 수 있는 범위 | 다음 확인 |
| --- | --- | --- |
| `lspci`에 대상 장치가 보입니다. `Kernel driver in use` 항목은 비어 있습니다. | PCI 장치 식별까지 확인했습니다. | 예상 드라이버의 지원 ID를 확인하고, 관련 커널 로그에서 초기화 실패가 기록됐는지 확인합니다. |
| 드라이버는 연결됐습니다. 장치가 제공하는 완료 기록의 개수와 IRQ 집계가 함께 그대로입니다. | 요청 시점부터 장치 완료 알림까지의 경로에 확인할 단계가 남아 있습니다. | 드라이버 요청 기록, 커널 로그, 정상 동작 때의 완료 기록을 대조합니다. |
| 동일한 장치의 요청 8건이 완료됐고 관련 IRQ가 2회 증가했습니다. | 여러 완료가 한 인터럽트에 묶이는 구성이라면 두 수치는 양립할 수 있습니다. | 완료 큐에서 요청 ID와 결과를 세고 드라이버의 인터럽트 묶음 설정과 비교합니다. |
| 드라이버의 완료 기록은 늘었는데 프로그램은 타임아웃이 났습니다. | 다음으로 커널에서 해당 사용자 요청에 완료를 전달하는 경로를 봅니다. | 요청 ID, 대기 시작 시각, 완료 전달 시각, 타임아웃의 단위와 기준 시계를 확인합니다. |

동일한 테스트를 반복할 때는 커널 릴리스, 장치 ID와 드라이버, 테스트 입력, 요청 ID, 결과를 한곳에 기록합니다. 그러면 같은 부팅 안의 관찰인지, 장치가 다시 연결되거나 주소가 달라진 뒤의 관찰인지 구별할 수 있습니다.

## 설명 연습

1. `lspci`에 장치가 보이면 무엇을 확인한 것입니까? 커널이 PCI 구성 공간에서 장치를 식별했다는 사실입니다. 드라이버 바인딩, 사용자 공간 접근 권한, 데이터 전송은 각각 확인합니다.
2. 인터럽트가 늘었는데 프로그램이 타임아웃이 날 수 있습니까? 장치가 에러 이벤트를 알렸거나 여러 요청 중 다른 요청이 완료됐을 수 있습니다. 같은 요청의 ID와 결과가 커널에서 응용 프로그램까지 전달됐는지 추적합니다.
3. 프로그램이 관찰한 지연 시간은 왜 장치 전송 시간과 다를 수 있습니까? 시스템 호출, 작업 큐, 드라이버 처리, 완료 이벤트, 태스크가 CPU를 다시 배정받는 시간까지 관찰 범위에 포함될 수 있습니다.

## English summary

This chapter follows a PCIe request through Linux device enumeration, driver binding, MMIO, DMA, interrupts, and userspace completion. It includes read-only Ubuntu checks and a step-by-step exercise for interpreting timeouts.
