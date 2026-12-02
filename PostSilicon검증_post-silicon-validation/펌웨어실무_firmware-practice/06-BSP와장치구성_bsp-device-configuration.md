# BSP와 장치 구성 검증 | BSP and Device Configuration Validation

같은 SoC를 쓰는 보드라도 UART가 연결된 핀, 센서의 전원, 인터럽트의 극성이 다를 수 있습니다. BSP(Board Support Package)는 그런 보드 차이를 펌웨어가 사용할 수 있도록 묶은 지원 코드와 설정입니다. 검증에서는 회로도의 연결, 빌드가 선택한 장치 설정, 실제 보드에서 실행한 이미지 세 가지를 대조합니다. 이 글의 빌드 흐름은 Zephyr를 예로 듭니다. [Zephyr Board Porting Guide](https://docs.zephyrproject.org/latest/hardware/porting/board_porting.html)

## 어느 파일에 어떤 정보를 넣나요?

| 입력 또는 속성 | 담당하는 내용 | 확인할 산출물 |
| --- | --- | --- |
| SoC 공통 `.dtsi` | 여러 보드에 공통인 컨트롤러와 레지스터 주소, 인터럽트 연결을 기술합니다. | 최종 `zephyr.dts`의 컨트롤러 노드 |
| 보드 `.dts` 및 `.overlay` | 보드의 전원, 버스에 연결한 부품, 실제 핀 연결을 기술합니다. 오버레이는 기존 노드 속성을 추가하거나 덮어쓸 수 있습니다. | CMake가 출력한 오버레이 목록, 최종 `zephyr.dts` |
| `status` | Zephyr에서 `"okay"`이면 활성 노드이며 생략해도 같은 의미입니다. `"disabled"`이면 비활성입니다. | 노드의 최종 `status` |
| `compatible` | 하드웨어 종류를 식별합니다. 바인딩의 선택과 해당 장치 인스턴스를 만드는 드라이버를 추적하는 데 사용합니다. | 최종 `compatible`, 적용된 바인딩 경로, 드라이버 소스 |
| `reg` | 부모 버스가 정한 주소와 길이 형식을 따릅니다. SoC 안 UART에서는 MMIO 주소와 길이를, I²C 센서에서는 보통 장치 주소를 나타냅니다. | 부모의 `#address-cells`·`#size-cells`, 필요 시 `ranges`, 부품 사양 |
| `interrupts` | 인터럽트 번호와 부가 정보의 묶음입니다. 셀마다 무엇을 뜻하는지는 연결된 인터럽트 컨트롤러의 바인딩에서 확인합니다. | `interrupt-parent` 또는 상속된 인터럽트 부모, 컨트롤러 바인딩 |
| `pinctrl` | 하나의 물리 핀에 여러 주변장치 기능이 연결될 수 있을 때 어느 기능을 내보낼지 정합니다. 전기 설정의 항목과 표기는 SoC에 따라 달라집니다. | `pinctrl-0` 등이 가리키는 핀 상태와 회로도의 신호 경로 |
| Kconfig | 어떤 드라이버와 기능을 펌웨어 이미지에 넣을지 정합니다. 보드 기본값과 `prj.conf`에 쓴 요청은 의존 조건을 거쳐 최종값이 됩니다. | `zephyr/.config`, CMake 구성 로그 |

바인딩(binding)은 노드에 허용되는 속성의 형식과 의미를 설명합니다. 예를 들어 `reg`의 값이 주소라는 사실을 알아도 그 수가 SoC 레지스터 주소인지, I²C 버스 내 주소인지는 부모와 바인딩을 읽어야 구분됩니다. `pinctrl`에서 `default`는 정상 동작, `sleep`은 저전력 상태의 핀 설정을 뜻합니다. 검사할 때는 드라이버가 어떤 상태를 언제 적용하는지도 함께 봅니다. [Zephyr Devicetree 문법](https://docs.zephyrproject.org/latest/build/dts/intro-syntax-structure.html), [Zephyr 바인딩](https://docs.zephyrproject.org/latest/build/dts/bindings.html), [Zephyr Pin Control](https://docs.zephyrproject.org/latest/hardware/pinctrl/index.html), [Zephyr Kconfig](https://docs.zephyrproject.org/latest/build/kconfig/setting.html)

```mermaid
flowchart LR
  SoC["SoC 공통 DTSI"] --> Tree["최종 zephyr.dts와 생성 헤더"]
  Board["보드 DTS 및 리비전 오버레이"] --> Tree
  Conf["보드 기본값과 프로젝트 Kconfig"] --> Config["최종 .config"]
  Tree --> Driver["드라이버 인스턴스와 초기화"]
  Config --> Driver
  Driver --> Check["송수신 로그와 보드 측정"]
  Schematic["대상 리비전의 회로도"] --> Check
```

## 리비전이 바뀌면 무엇을 비교하나요?

가상 보드 A의 센서 UART TX는 `TX_A` 패드로 연결됩니다. 보드 B에서는 동일한 UART 컨트롤러를 쓰면서 물리 배선만 `TX_B`로 옮겼다고 가정합니다. 변경 범위는 해당 UART의 핀 상태입니다. 컨트롤러의 `reg`와 `interrupts`는 SoC 정의에 남습니다. 다음은 올바른 핀 상태를 참조하는 가상 오버레이입니다. 두 노드 라벨과 핀 상태는 대상 BSP에 정의되어 있어야 합니다.

```dts
&sensor_uart {                            // &라벨로 기존 UART 노드를 엽니다.
    status = "okay";                     // 문자열로 이 장치를 활성화합니다.
    pinctrl-0 = <&sensor_uart_rev_b_pins>; // <> 안의 참조로 첫 번째 핀 상태를 지정합니다.
    pinctrl-names = "default";             // 첫 번째 상태에 기본 동작 이름을 붙입니다.
};                                        // 중괄호와 세미콜론으로 노드를 닫습니다.
```

빌드 로그에서 요청한 보드 리비전과 실제 적용한 리비전을 함께 확인합니다. Zephyr는 기본 설정에서 요청 리비전 이하의 가까운 정의를 선택할 수 있습니다. 핀 연결이 바뀐 리비전을 반드시 구별해야 하는 제품이라면 `board.yml`에서 정확히 일치하는 리비전만 허용할 수 있습니다. 여러 오버레이가 같은 속성을 쓰면 뒤에서 읽은 값으로 덮일 수 있고, 이전 빌드의 CMake 캐시에도 오버레이 경로가 남습니다. 리비전별로 별도 빌드 디렉터리를 쓰고 최종 DTS의 핀 상태를 회로도와 대조하면 두 문제를 구별하기 쉽습니다. [Zephyr 보드 리비전](https://docs.zephyrproject.org/latest/hardware/porting/board_porting.html#multiple-board-revisions), [Zephyr 오버레이 적용 순서](https://docs.zephyrproject.org/latest/build/dts/howtos.html#set-devicetree-overlays)

## Zephyr 산출물 확인

Zephyr 개발 환경이 준비된 Linux 셸에서 공식 Hello World 예제로 구성 파일을 확인할 수 있습니다. 아래 첫 줄은 Zephyr 체크아웃 루트에서 CMake 구성만 실행합니다. 나머지 줄은 생성된 텍스트 파일을 읽습니다. `grep`에서 일치하는 줄이 없으면 종료 코드가 1이므로, 그 경우에는 해당 빌드의 실제 노드 경로와 설정 이름으로 다시 찾습니다. 이 명령은 Zephyr 공식 문서의 구성 예시를 바탕으로 작성했으며, 이 글을 준비하는 과정에서 `west` 실행이나 보드 측정은 수행하지 않았습니다. [Zephyr Devicetree HOWTO](https://docs.zephyrproject.org/latest/build/dts/howtos.html#get-your-devicetree-and-generated-header)

```bash
west build -b qemu_cortex_m3 -d build/bsp-inspect --cmake-only samples/hello_world  # -b는 대상, -d는 결과 폴더를 지정합니다.
grep -nE 'serial@|zephyr,console' build/bsp-inspect/zephyr/zephyr.dts                # -n은 행 번호, -E는 확장 정규식을 사용합니다.
grep -nE '^CONFIG_SERIAL=|^# CONFIG_SERIAL is not set' build/bsp-inspect/zephyr/.config  # ^로 행의 시작을 고정해 직렬 드라이버 계층 값을 출력합니다.
sed -n '1,60p' build/bsp-inspect/zephyr/include/generated/zephyr/devicetree_generated.h  # 처음 60줄에서 노드 번호와 경로 표를 찾습니다.
```

`CONFIG_SERIAL`은 이 예에서 직렬 드라이버 계층을 확인하는 출발점입니다. 제품의 UART 한 인스턴스까지 찾아가려면 최종 DTS의 `compatible`로 실제 드라이버를 찾고, 그 드라이버가 참조하는 Kconfig 심볼과 의존 조건을 `.config`에서 확인합니다. `--cmake-only` 단계에서는 최종 이미지를 링크하지 않으므로 아래 링크 오류는 정식 빌드의 증상으로 분리해 기록합니다. [Zephyr Devicetree 문제 해결](https://docs.zephyrproject.org/latest/build/dts/troubleshooting.html)

## 초기화 실패와 핀 연결 오류 구분하기

| 검사 단계 | 가상 사례에서 나타난 증상 | 다음에 확인할 증거 |
| --- | --- | --- |
| 빌드와 링크 | 노드는 보이지만 `__device_dts_ord_27`을 찾지 못합니다. | 생성 헤더의 27번 경로를 찾고 최종 DTS의 `status`와 실제 드라이버용 Kconfig 값을 확인합니다. 27은 예시이며 빌드마다 바뀔 수 있습니다. |
| 드라이버 초기화 | 이미지가 실행되지만 `device_is_ready()`가 거짓입니다. | 드라이버 초기화 반환값과 시점을 확보합니다. 초기화 전에 필요한 클록, 핀 제어, 상위 버스가 준비됐는지 먼저 확인합니다. |
| 실제 송신 | `device_is_ready()`는 참입니다. 송신을 요청하자 `TX_A`에 파형이 보이는데 보드 B의 `TX_B`에는 보이지 않습니다. | 실행 이미지의 빌드 ID, 적용 리비전, 최종 핀 상태를 확인합니다. 보드 B 회로도에 맞는 오버레이로 바꾼 다음 같은 조건에서 두 지점을 비교합니다. |
| 상대 장치 응답 | 보드 B의 `TX_B`에서 파형을 볼 수 있지만 센서 응답이 없습니다. | 파형의 비트 주기와 프레임 구성, 양쪽 신호 레벨, 상대 장치의 전원과 RX 경로를 확인합니다. 송신 파형만으로 센서 명령의 정상 처리를 판정할 수 없습니다. |

이 가상 사례의 독립 기대값은 보드 B 회로도에서 가져옵니다. 정해진 검증 프레임을 보냈을 때 `TX_B`에서 프레임을 관측하고 센서의 응답까지 받는 것이 통과 기준입니다. 판정 기록에는 실물 보드 리비전, 실행 이미지의 빌드 ID, 최종 노드 경로 및 핀 이름, 측정 지점과 원시 파형 파일을 함께 남깁니다. 위 표는 검사 설계 예시입니다. [Zephyr 장치 모델 API](https://docs.zephyrproject.org/latest/doxygen/html/group__device__model.html), [Zephyr Devicetree 문제 해결](https://docs.zephyrproject.org/latest/build/dts/troubleshooting.html)

## Linux에서 같은 문제를 볼 때

Devicetree를 사용하는 Linux 장비에서는 커널이 부팅 시 전달받은 DTB(Device Tree Blob)를 읽고 장치를 구성합니다. 장치가 등록되면 버스가 호환 드라이버를 찾고, 해당 드라이버의 `probe()`에서 초기화를 시도합니다. 따라서 소스의 DTS와 함께 부팅에 실제 사용한 DTB, 커널 설정 또는 모듈, 드라이버 연결 상태, `probe()` 로그를 확인합니다. Zephyr에서는 Devicetree와 Kconfig로 같은 종류의 구성 문제를 확인하되, 최종 DTS와 생성 헤더가 빌드 시점의 근거입니다. [Linux와 Devicetree](https://docs.kernel.org/devicetree/usage-model.html), [Linux Driver Binding](https://docs.kernel.org/driver-api/driver-model/binding.html)

Linux는 Devicetree 바인딩을 JSON Schema 형식의 YAML로 정의하며 `dt_binding_check`와 `dtbs_check`로 각각 스키마와 DT 소스를 검사할 수 있습니다. Zephyr의 바인딩도 YAML을 쓰며 속성의 타입과 요구사항을 기술합니다. 각 프로젝트의 스키마 형식과 검증 도구가 다르므로, 규칙을 확인할 때는 대상 OS의 문서를 사용합니다. [Linux 바인딩 스키마 작성 가이드](https://docs.kernel.org/devicetree/bindings/writing-schema.html), [Zephyr Devicetree 바인딩](https://docs.zephyrproject.org/latest/build/dts/bindings.html)

## 함께 읽기

- [레지스터와 인터럽트 드라이버](02-레지스터와인터럽트드라이버_register-and-interrupt-drivers.md)에서 MMIO와 인터럽트 처리 경계를 이어서 볼 수 있습니다.
- [펌웨어 판본과 업데이트 검증](04-펌웨어판본과업데이트검증_firmware-build-and-update-validation.md)에서 빌드 ID와 설치 대상의 추적 방법을 다룹니다.
- [새 보드 첫 전원과 고장 분리](../하드웨어실무_hardware-practice/02-새보드첫전원과고장분리_board-first-power-and-debug.md)에서 회로도와 보드 측정으로 돌아갑니다.
- [리눅스 커널과 드라이버](../02-리눅스커널과드라이버_linux-kernel-drivers.md)에서 Linux 드라이버의 실행 맥락을 다룹니다.

## English summary

Trace a board revision from the schematic and Devicetree overlay to the generated Zephyr configuration and the image actually running on the board. A UART example separates link-time errors, driver initialization failures, incorrect pin routing, and missing responses from the device. The Linux comparison covers the booted DTB and driver binding.
