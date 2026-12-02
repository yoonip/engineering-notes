# USB 열거와 Type-C 협상 | USB Enumeration and Type-C Negotiation

[Post-Silicon 검증 목차](../README.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [USB 부분 전송과 복구](../../설계와검증사례_engineering-cases/USB의부분전송과중복없는복구_usb-bulk-recovery.md)

USB-C 케이블을 연결했을 때 충전은 되는데 장치가 보이지 않을 수 있습니다. 장치가 보이면서 예상보다 낮은 속도로 연결되는 경우도 있습니다. 오류를 찾으려면 Type-C에서 전원과 역할이 정해진 지점, USB가 장치를 확인한 지점, 운영체제가 드라이버를 연결한 지점을 나눠 봅니다.

## 호스트가 USB 장치를 알아보는 과정

아래 흐름은 USB 2.0의 장치 프레임워크를 중심으로 설명합니다. USB 3.x에서도 장치를 주소화하고 기술 정보를 읽어 구성을 선택하지만, 물리 링크에서 사용하는 초기화 절차와 신호는 다릅니다.

```mermaid
flowchart LR
  A["포트가 USB 연결 감지"] --> R["USB 포트 리셋 또는 링크 초기화"]
  R --> E["기본 제어 경로 Endpoint 0"]
  E --> D["주소 지정과 디스크립터 조회"]
  D --> C["구성 선택"]
  C --> B["운영체제가 인터페이스에 드라이버 연결"]
  B --> U["응용 기능 검증"]
```

USB 2.0 장치는 버스 리셋 뒤 기본 상태에서 주소 0을 사용합니다. 호스트는 Endpoint 0의 제어 경로에서 주소를 지정하고 정보를 읽습니다. 일반적인 제어 전송은 요청을 지정하는 Setup 단계, 요청에 따라 필요한 Data 단계, 처리 상태를 확인하는 Status 단계로 나뉩니다. `SET_ADDRESS`로 전달한 새 주소는 제어 전송의 Status 단계가 성공적으로 끝난 뒤 적용됩니다. `GET_DESCRIPTOR`와 `SET_ADDRESS`가 로그에 나타나는 순서는 호스트가 초기 기술 정보를 얻는 방식에 따라 달라질 수 있습니다. Linux 6.18에도 초기 디스크립터 조회를 먼저 시도하는 경로와 주소 설정을 먼저 하는 경로가 있습니다. [USB-IF USB 2.0 사양, 9장 USB Device Framework](https://www.usb.org/document-library/usb-20-specification) · [Universal Serial Bus Specification 2.0 §9.4.6 원문 보존본](https://bitsavers.trailing-edge.com/components/usb/USB_2.0_2000.pdf#page=285) · [Linux 6.18 USB 허브 초기화 소스](https://raw.githubusercontent.com/torvalds/linux/v6.18/drivers/usb/core/hub.c)

| 호스트가 읽는 항목 | 담고 있는 정보 | 장애 시 대조할 관측 |
| --- | --- | --- |
| 장치 디스크립터 | VID·PID, USB 사양 버전, 기본 제어 경로의 최대 패킷 크기, 구성 개수 등입니다. | 응답 유무와 길이, 실제 VID·PID, 로그가 기본 주소와 새 주소 중 어디에서 멈췄는지 확인합니다. |
| 구성 디스크립터 | 함께 사용하는 인터페이스와 엔드포인트를 기술하는 정보입니다. 전원 관련 속성도 담길 수 있습니다. | 구성 번호와 계층·길이, 호스트가 선택한 활성 구성을 비교합니다. |
| 인터페이스·대체 설정 | 복합 장치 안에서 각각의 기능과 가능한 설정을 설명합니다. | 필요한 인터페이스의 번호와 현재 설정, 그 인터페이스에 바인딩된 드라이버를 봅니다. |
| 엔드포인트 디스크립터 | 인터페이스에 속한 전송 경로의 주소·방향·유형과 패킷 크기 등을 설명합니다. | 실제 기능이 사용하는 경로와 전송 결과를 확인합니다. |

호스트가 `SET_CONFIGURATION`으로 구성을 선택하는 단계와 운영체제가 각 인터페이스의 드라이버를 연결하는 단계는 따로 확인합니다. Linux에서 VID·PID가 보이더라도 필요한 인터페이스에 드라이버가 붙지 않을 수 있습니다. 반대로 인터페이스에 드라이버가 붙더라도 실제 데이터 이동과 기능은 별도 시험이 필요합니다. 여러 기능이 있는 장치라면 장치 하나의 주소와 인터페이스 여러 개의 바인딩 상태를 구분합니다. [Linux USB Host Side API, Configuration·Interface·Endpoint 구조](https://docs.kernel.org/driver-api/usb/usb.html) · [Linux USB sysfs ABI의 활성 구성과 장치 주소](https://www.kernel.org/doc/Documentation/ABI/stable/sysfs-bus-usb)

## USB-C 커넥터에서 먼저 정해지는 것

USB Type-C는 커넥터·케이블과 연결 관리를 정의합니다. CC(Configuration Channel) 핀 CC1·CC2의 상태에서 연결과 방향을 감지합니다. 일반적인 Source–Sink 연결에선 전원을 공급하는 Source 쪽이 `Rp`, 공급받는 Sink 쪽이 `Rd`의 종단 특성을 제공하고, 연결된 CC를 통해 방향도 판별합니다. 플러그 방향에 맞춰 고속 신호선을 연결하는 방식은 포트 설계에 따릅니다. [USB-IF Type-C 사양 Release 2.5 배포 페이지](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25) · [USB-IF Type-C 사양 Release 2.0 §4.5.1, CC 기능](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019_0.pdf#page=147) · [USB-IF Type-C 시스템 개요의 Rp·Rd 연결 그림](https://www.usb.org/sites/default/files/D1T1-2%20-%20USB%20Type-C%20System%20Overview.pdf#page=12)

| 구분 | 뜻 | 확인할 것 |
| --- | --- | --- |
| 전원 역할 | Source가 VBUS에 전원을 공급하고 Sink가 공급받습니다. | 연결 상태, 현재 전원 역할, 전원 동작 모드 |
| 데이터 역할 | USB 데이터에서 호스트 쪽(DFP)과 장치 쪽(UFP)을 뜻합니다. | 어느 쪽에서 USB 호스트 로그가 보이는지, 역할이 시험의 기대와 맞는지 |
| USB Power Delivery(PD) | 연결된 CC에서 메시지를 교환하여 지원하는 전원 조건을 협상할 수 있습니다. | 양쪽과 케이블의 지원 범위, 참여한 장치가 관측한 협상 결과 |
| USB 데이터 속도 | 호스트·장치·케이블·허브가 지원하는 경로에 따라 실제 링크가 사용하는 속도입니다. | 실제 연결 속도, 거쳐 간 허브 포트와 케이블의 데이터 사양 |

전원 역할과 데이터 역할은 각각 관측합니다. 지원되는 PD 구성에서는 전원 역할 변경과 데이터 역할 변경이 별도입니다. 예를 들어 호스트로 데이터를 제어하는 노트북이 도크로부터 전원을 공급받을 수 있습니다. 대표적인 고정 전원 협상은 Source가 능력(`Source_Capabilities`)을 알리고 Sink가 조건(`Request`)을 요청한 뒤 Source가 수락하고(`Accept`) 전원 준비를 알리는(`PS_RDY`) 흐름입니다. 충전 상태만으로 PD 메시지나 협상 전압을 확인할 수는 없습니다. Type-C 연결이 성립했거나 PD가 성공했더라도 데이터 역할, USB 열거, USB 링크 속도는 별도 증거로 확인합니다. Type-C 케이블에도 USB 2.0만 지원하는 데이터 구성이 있습니다. [USB-IF USB Power Delivery 강의, 전원 협상 흐름](https://www.usb.org/sites/default/files/D2T2-1%20-%20USB%20Power%20Delivery.pdf#page=9) · [USB-IF 케이블의 전력 및 데이터 표시 기준](https://www.usb.org/cable_connector) · [Linux 6.18 Type-C connector class의 전원·데이터 역할](https://docs.kernel.org/6.18/driver-api/usb/typec.html)

## Linux에서 재현 조건 기록하기

아래 명령은 권한이 있는 로컬 시험 장비의 상태를 조회합니다. 장치 경로와 Type-C 포트 이름은 예제입니다. 실제 포트와 대응하는 경로를 확인한 뒤 읽습니다. 플랫폼에서 Type-C 정보를 노출하지 않으면 해당 항목은 미확인으로 기록합니다.

```bash
lsusb                                     # 버스와 장치 주소, VID·PID를 확인합니다.
lsusb -t                                  # 허브 계층, 인터페이스별 드라이버와 연결 속도를 확인합니다.
usb='/sys/bus/usb/devices/1-2'             # 조사할 USB 장치의 토폴로지 경로를 지정합니다.
cat "$usb/speed" "$usb/bConfigurationValue" # 연결 속도와 활성 구성 번호를 읽습니다.
readlink "$usb:1.0/driver"                 # 구성 1의 인터페이스 0에 연결된 드라이버를 확인합니다.
port='/sys/class/typec/port0'              # 해당 장치가 연결된 Type-C 포트를 지정합니다.
cat "$port/orientation" "$port/data_role" "$port/power_role" "$port/power_operation_mode" # 노출된 방향과 역할을 조회합니다.
journalctl -k -b -n 80 --no-pager           # 현재 부팅의 최근 커널 메시지에서 열거와 드라이버 경계를 찾습니다.
```

`lsusb`의 버스·장치 번호와 sysfs 장치 경로는 표기 기준이 다릅니다. 장치 번호는 다시 연결하면 바뀔 수 있으므로 물리 포트와 허브 계층, 당시 장치 주소를 함께 남깁니다. Type-C ABI에서 역할 목록의 대괄호는 현재 상태를 나타냅니다. `power_operation_mode`가 `usb_power_delivery`여도 구체적인 전압·전류를 이 항목으로 알 수는 없습니다. [usbutils lsusb(8)](https://man7.org/linux/man-pages/man8/lsusb.8.html) · [Linux Type-C sysfs ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-class-typec) · [systemd journalctl 매뉴얼](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)

USB 프로토콜 분석기가 연결된 시험 환경에서는 포트 리셋, Setup 요청, 응답과 Status 단계가 실제 선로에서 어떻게 보였는지 확인할 수 있습니다. Linux의 `usbmon`은 주변 장치 드라이버가 호스트 컨트롤러 드라이버에 낸 요청과 완료를 관측합니다. 두 캡처의 계층이 다르므로 호스트 컨트롤러 자체의 문제를 조사할 때는 `usbmon` 기록만으로 선로에서 실제로 일어난 일을 확정하기 어렵습니다. Type-C의 CC/PD 메시지는 USB 데이터 캡처와 별도로 지원되는 관측 수단을 사용합니다. [Linux 6.18 usbmon, 관측 범위](https://docs.kernel.org/6.18/usb/usbmon.html)

## 가상 비교 시험 · 같은 장치가 5 Gbps와 480 Mbps로 연결되는 경우

교육용 예제입니다. 데이터 시험 장치 D가 USB 5 Gbps와 USB 2.0 High-Speed를 모두 지원한다고 가정합니다. 그 장치의 전원 입력과 데이터 역할은 비교하는 모든 조건에서 유효하며, H1과 H2는 같은 데이터 속도를 지원한다고 둡니다. 각 조건은 10회 연결을 반복했습니다.

| 바꾼 조건 | 구성 성공 | 관측한 USB 데이터 속도 | 판단에 필요한 다음 증거 |
| --- | --- | --- | --- |
| H1에 5 Gbps 지원 케이블 A로 직결 | 10/10 | 5000 Mbps | 같은 장치·경로의 정상 비교 기준으로 사용합니다. |
| H1 직결, USB 2.0용 케이블 B로 교체 | 10/10 | 480 Mbps | B의 데이터 사양과 맞습니다. 장치 인식은 정상입니다. |
| H1, USB 2.0 허브 경유, 허브–장치는 케이블 A | 10/10 | 480 Mbps | 허브 아래 분기의 속도를 트리에서 확인합니다. |
| H2 직결, 케이블 A의 호스트 쪽 플러그 방향 1 | 10/10 | 5000 Mbps | 케이블 방향 2와 비교할 기준입니다. |
| H2 직결, 나머지는 같고 플러그 방향 2 | 10/10 | 480 Mbps | CC 방향과 고속 경로의 변경이 재현되는지 확인합니다. |

마지막 조건에서는 모든 연결에서 구성에 성공했지만 목표 5 Gbps에는 한 번도 도달하지 못했습니다. 열거 통과율은 `10 ÷ 10 = 100%`이고 속도 목표 통과율은 `0 ÷ 10 = 0%`입니다. 5000과 480의 비율은 약 10.4이지만 두 값은 링크의 명목 속도여서 파일 처리량의 배율로 사용할 수는 없습니다. 케이블 A를 다른 정상 케이블로 바꿔 같은 쪽 방향에서 반복하고, H1의 양쪽 방향도 대조합니다. H2에서만 같은 방향의 속도 저하가 남으면 커넥터·고속 신호 전환 회로·PHY 초기화 기록을 우선 확인합니다. 한 비교만으로 전환 회로와 포트 접촉 가운데 어느 쪽이 원인인지 정하지 않습니다.

## 확인 문제

로그에는 VID·PID와 활성 구성 번호가 있지만 인터페이스 1의 드라이버 이름이 없고 인터페이스 0은 정상입니다. 먼저 인터페이스 1의 클래스·서브클래스·프로토콜과 드라이버가 지원하는 장치·인터페이스 표를 확인합니다. 커널의 probe 실패 기록도 대조합니다. Type-C 연결을 다시 시험하기 전에 이미 확인한 열거·구성 단계와 아직 확인하지 않은 바인딩·기능 단계를 분리하는 것이 좋습니다.

## English summary

This chapter separates Type-C attachment and USB Power Delivery from USB device enumeration and interface driver binding. It follows endpoint-zero control requests, reads Linux topology and role information, and uses a controlled cable, hub, and orientation comparison to isolate a speed downgrade.
