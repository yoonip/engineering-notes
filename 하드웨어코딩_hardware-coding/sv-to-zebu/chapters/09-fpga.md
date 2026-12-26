# 09. Zynq 보드에서 C 코드와 AXI 파형 연결하기

CPU가 SCRATCH에 값을 썼다는 사실을 무엇으로 확인할까요? C가 읽은 값, AXI가 전달한 바이트, FPGA 내부 레지스터가 갱신된 시점을 한 번의 쓰기 동작으로 연결해 보겠습니다. [5장의 설계](05-axi.md)를 사용합니다. 9.1은 PC만 있으면 실행할 수 있습니다. 이후 절차는 본인 보드에 맞춘 설계 도구, 보드 자료와 장비가 필요합니다.

## 9.1 먼저 C에서 주소와 마스크를 검산하기

저장소 최상위에서 실행합니다. [regs.c](../labs/board/regs.c)는 PC 메모리의 두 원소로 상태를 모사합니다. 실제 장치에 접근하지 않습니다.

```bash
make board
```

성공 기준은 `PASS MMIO-MODEL checks=10 scratch=11BB33DD`입니다. 8~15행에서 CONTROL은 바이트 오프셋 0, SCRATCH는 4, ID는 8입니다. 배열 원소의 크기가 4바이트여서 `offset / 4`를 인덱스로 사용합니다. 16~23행은 다음 순서로 쓰기를 수행합니다.

```c
uint32_t mask = 0;
for (unsigned lane = 0; lane < 4; ++lane)
    if (strb & (1u << lane)) mask |= UINT32_C(255) << (8 * lane);
uint32_t *q = &b->rw[offset / 4];
*q = (*q & ~mask) | (value & mask);
```

`strb=5`는 2번과 0번 바이트를 바꾸라는 뜻입니다. `255`는 8비트가 모두 1이므로 16비트 왼쪽으로 옮긴 값과 원래 값을 OR하면 마스크가 `0x00FF00FF`입니다. 이전 값 `0x11223344`에서 유지할 부분은 `0x11003300`, 새 값 `0xAABBCCDD`에서 가져올 부분은 `0x00BB00DD`입니다. 둘을 합치면 `0x11BB33DD`가 됩니다.

30~39행의 검사는 비정렬 오프셋 5, ID 쓰기, 주소 12 읽기가 거절되는지도 봅니다. 오류를 검출하지 못하면 프로그램은 실패한 줄 번호를 표시합니다. 이 모델에는 클록과 VALID·READY가 없어 전송 지연이나 중복 쓰기는 [AXI 테스트벤치](../labs/axi/tb_axi.sv)에서 따로 확인합니다.

## 9.2 설계와 보드가 같은 가정을 쓰는지 확인하기

| 항목 | 설계에서 읽을 내용 | 구현 후 확인 |
|---|---|---|
| 장치 | 보드 리비전, 부품명, 패키지, 전압 | 보드 회로도와 핀 제약이 일치하는지 점검합니다. |
| 클록 | 입력 주기, PLL 설정과 생성 클록 | 클록 보고서의 실제 주기와 타이밍 여유를 봅니다. |
| 리셋 | 0일 때 리셋인지, 어느 에지에서 해제하는지 | AXI 주변장치와 인터커넥트가 같은 도메인에서 준비되는지 확인합니다. |
| 주소 | 오프셋이 바이트 단위인지 확인 | Address Editor와 BSP의 기준 주소, ILA의 하위 주소를 맞춥니다. |
| 프로브 | 비트 폭과 샘플링 클록 | 같은 구현에서 나온 비트스트림과 프로브 파일을 사용합니다. |

예를 들어 20ns 제약과 실제 입력 주파수가 일치한다면 50MHz입니다. 0부터 24,999,999까지 세면 2,500만 주기이므로 LED는 0.5초마다 반전하고 한 번의 완전한 주기는 1초입니다. XDC의 주기 선언만 바꿔도 물리 클록이 바뀌지는 않습니다. 보드 모델·리비전·회로도·핀 전압·실제 발진기·버튼의 극성을 기록하고, 외부 버튼을 연결한다면 동기화와 접점 잡음 제거도 검토합니다. 뒤의 AXI 실습은 외부 버튼이나 LED 없이도 가능합니다.

## 9.3 PS에서 PL까지 주소가 지나가는 길

Zynq-7000에서 PS는 Cortex-A9 등을 담은 처리 시스템이고 PL은 직접 설계한 회로를 올리는 프로그래머블 로직입니다. 여기서는 PS가 요청자입니다. PS의 `M_AXI_GP0`에서 나온 접근을 AXI 연결 회로가 목적지에 맞게 변환해 PL의 AXI4-Lite 주변장치로 보냅니다. [AMD UG940의 PS와 AXI 연결 예제](https://docs.amd.com/api/khub/documents/0WqfjDFdWuWUMzLbNFyKVg/content#page=14)

```text
C 코드의 기준 주소 B + 4
  → PS M_AXI_GP0
  → AXI Interconnect 또는 SmartConnect에서 주소 구간 선택
  → 주변장치가 받은 바이트 오프셋 4
  → SCRATCH 레지스터 갱신
  → B 채널의 쓰기 응답
```

[5장의 RTL](../labs/axi/axi_lite_regs.sv)은 주소 전체를 0·4·8과 비교합니다. CPU가 보는 높은 기준 주소가 그대로 들어오면 모두 오류가 납니다. 다음 래퍼는 주변장치에 정확히 4KiB, 즉 4096바이트를 할당하고 시작 주소를 4096의 배수로 정하는 조건에서 사용합니다. 연결 회로는 상위 주소로 이 장치를 선택하고, 래퍼는 하위 12비트로 장치 안의 오프셋을 식별합니다. 주소 구간을 더 크게 잡으면 4KiB 간격으로 중복 접근이 생길 수 있습니다.

## 9.4 패키징용 최상위 작성하기

Vivado IP Packager에 넣을 최상위는 Verilog 래퍼로 만듭니다. 하위 모듈은 SystemVerilog 파일로 그대로 둡니다. 아래 내용은 [연결용 래퍼](../labs/board/regs_wrap.v)로 제공됩니다. [AMD UG1118 최상위 HDL 요구 사항](https://docs.amd.com/r/2025.1-English/ug1118-vivado-creating-packaging-custom-ip/Top-Level-HDL-Requirements)

```verilog
module regs_wrap (
    input  wire        s_axi_aclk, s_axi_aresetn,
    input  wire [11:0] s_axi_awaddr, s_axi_araddr,
    input  wire [2:0]  s_axi_awprot, s_axi_arprot,
    input  wire        s_axi_awvalid, s_axi_wvalid, s_axi_arvalid,
    output wire        s_axi_awready, s_axi_wready, s_axi_arready,
    input  wire [31:0] s_axi_wdata,
    input  wire [3:0]  s_axi_wstrb,
    output wire [1:0]  s_axi_bresp, s_axi_rresp,
    output wire        s_axi_bvalid, s_axi_rvalid,
    input  wire        s_axi_bready, s_axi_rready,
    output wire [31:0] s_axi_rdata
);
    axi_lite_regs u_regs (
        .aclk(s_axi_aclk), .aresetn(s_axi_aresetn),
        .awaddr({20'd0, s_axi_awaddr}), .awprot(s_axi_awprot),
        .awvalid(s_axi_awvalid), .awready(s_axi_awready),
        .wdata(s_axi_wdata), .wstrb(s_axi_wstrb),
        .wvalid(s_axi_wvalid), .wready(s_axi_wready),
        .bresp(s_axi_bresp), .bvalid(s_axi_bvalid), .bready(s_axi_bready),
        .araddr({20'd0, s_axi_araddr}), .arprot(s_axi_arprot),
        .arvalid(s_axi_arvalid), .arready(s_axi_arready),
        .rdata(s_axi_rdata), .rresp(s_axi_rresp),
        .rvalid(s_axi_rvalid), .rready(s_axi_rready)
    );
endmodule
```

`-tnull`은 시뮬레이션 실행 파일을 만들지 않고 연결 오류를 찾습니다.

```bash
iverilog -g2012 -Wall -tnull -s regs_wrap \
  labs/board/regs_wrap.v labs/axi/axi_lite_regs.sv
```

1. Vivado에서 실제 보드와 일치하는 부품을 선택합니다. `regs_wrap.v`와 `axi_lite_regs.sv`만 설계 소스로 넣고 `regs_wrap`을 최상위로 지정합니다. `tb_axi.sv`는 합성 목록에서 제외합니다.
2. Tools → Create and Package New IP에서 현재 프로젝트를 패키징하고 별도 IP 저장 폴더를 지정합니다. Vendor·Library·Name·Version은 프로젝트에서 식별할 수 있게 기록합니다.
3. Ports and Interfaces에서 `S_AXI`가 AXI4-Lite Slave로 추론됐는지 확인합니다. 자동 인식되지 않으면 AXI Memory Mapped 버스 인터페이스를 추가합니다. AW·W·B·AR·R의 논리 신호를 각각 접두사 `s_axi_`가 붙은 실제 포트와 매핑합니다.
4. `s_axi_aclk`의 연관 버스를 `S_AXI`로, 연관 리셋을 `s_axi_aresetn`으로 설정합니다. 리셋은 Active Low입니다. 데이터 폭 32, 주소 폭 12로 확인합니다. Addressing and Memory에서 로컬 시작 0, 범위 4KiB인 레지스터 블록을 연결합니다.
5. Review and Package에서 누락 포트와 클록 연관 경고를 확인하고 패키징합니다. 보드 프로젝트의 IP Repository에 패키지 폴더를 추가한 뒤 검색되는 버전을 확인합니다.

[AMD IP 패키징 마법사](https://docs.amd.com/r/2025.1-English/ug1118-vivado-creating-packaging-custom-ip/Using-the-Create-and-Package-New-IP-Wizard) · [주소 블록 설정](https://docs.amd.com/r/en-US/ug1118-vivado-creating-packaging-custom-ip/Addressing-and-Memory)

## 9.5 블록 디자인과 주소표 확인하기

1. 새 Block Design에 ZYNQ7 Processing System을 추가합니다. 보드에 맞는 프리셋으로 DDR·FIXED_IO를 구성합니다. 프리셋이 없다면 보드 제공 설정을 먼저 확보합니다. 다른 보드의 DDR 설정을 그대로 쓰지 않습니다.
2. PS에서 `M_AXI_GP0`와 `FCLK_CLK0`를 활성화합니다. 만든 IP를 추가한 뒤 Connection Automation으로 `M_AXI_GP0`와 `S_AXI`를 연결합니다. AXI 프로토콜 변환이 가능한 연결 블록이 사이에 있는지 확인합니다.
3. 단일 클록 실습에서는 `FCLK_CLK0`를 GP0의 ACLK, 인터커넥트와 IP 클록, Processor System Reset의 동기화 클록에 연결합니다. PS 리셋 입력의 극성을 확인하고 주변장치의 active-low 리셋에 `peripheral_aresetn`을 연결합니다. 리셋이 풀릴 때 클록이 존재해야 합니다.
4. Address Editor에서 IP에 할당된 실제 시작 주소 B와 범위 4KiB를 확인합니다. B의 하위 12비트가 0인지, 다른 장치와 겹치지 않는지, 주소가 PS의 데이터 주소 공간에 배치됐는지 확인합니다. 로컬 주소 0·4·8에 대응하는 CPU 주소를 각각 B, B+4, B+8로 기록합니다.
5. Validate Design 후 블록 디자인용 HDL Wrapper를 만듭니다. 9.4의 IP 내부 래퍼와 달리 이 파일은 PS까지 포함한 시스템 전체의 최상위입니다. 합성·배치배선 후 타이밍 요약과 제약 누락, DRC를 검토합니다. 오류를 해결한 뒤 비트스트림을 생성합니다.
6. Export Hardware에서 비트스트림을 포함한 XSA를 내보냅니다. XSA는 소프트웨어 도구가 프로세서·장치·주소 구성을 읽는 하드웨어 인계 파일입니다. 주소표 변경 후에는 비트스트림, XSA, 아래 플랫폼을 같은 설계 버전으로 갱신합니다.

## 9.6 Vitis에서 실제 주변장치 읽기

Vitis Unified IDE에서 New Component → Platform으로 XSA를 선택하고 실제 Cortex-A9 코어와 standalone 도메인을 지정해 빌드합니다. 해당 플랫폼을 사용하는 애플리케이션을 만듭니다. BSP는 보드 지원 패키지이며 생성된 `xparameters.h`에서 해당 IP 인스턴스의 실제 기준 주소를 찾습니다. Address Editor와 같은 값인지 대조합니다. 도구 버전에 따라 메뉴와 매크로 이름이 달라질 수 있습니다. [AMD UG1400의 XSA 기반 플랫폼 생성](https://docs.amd.com/r/2024.1-English/ug1400-vitis-embedded/Creating-a-Platform-Component-from-XSA)

단독 제어가 허용된 실습 보드에서 BSP가 제공하는 Hello World를 먼저 실행하고 UART 연결을 확인합니다. 다음 코드는 그 앱의 플랫폼 초기화 다음에 호출할 함수입니다. `check_regs` 호출 인수로 확인한 기준 주소를 넘깁니다. Linux 사용자 공간에서 물리 주소를 그대로 사용하지 않습니다.

```c
#include "xil_io.h"
#include "xil_printf.h"
#include "xparameters.h"

static int check_regs(UINTPTR base) {
    u32 id = Xil_In32(base + 8U);
    if (id != 0x53495001U) return 1;
    u32 saved = Xil_In32(base + 4U);
    Xil_Out32(base + 4U, 0x11223344U);
    u32 got = Xil_In32(base + 4U);
    Xil_Out32(base + 4U, saved);
    u32 restored = Xil_In32(base + 4U);
    xil_printf("id=%x read=%x restored=%x\r\n", id, got, restored);
    return (got != 0x11223344U || restored != saved) ? 2 : 0;
}
```

실습 전용 SCRATCH에만 쓰고 기존 값을 복원합니다. 호출자는 반환값도 출력하세요. 1이면 ID가 맞지 않아 쓰기 전에 종료한 것이고 2이면 읽기 또는 복원이 일치하지 않은 것입니다. 0이면 이 함수의 비교가 통과한 것입니다. 실제로 연결이 빠진 주소에 접근하면 프로세서가 예외를 일으킬 수 있으므로 ID 읽기도 주소 확인 후에 합니다. [AMD standalone BSP의 I/O 함수](https://github.com/Xilinx/embeddedsw/blob/master/lib/bsp/standalone/src/common/xil_io.h)

빌드한 ELF를 JTAG 디버그 구성에서 선택합니다. 보드에 맞는 PS 초기화와 PL 프로그래밍을 적용한 뒤 지정한 코어에서 실행합니다. `Xil_Out32`를 한 번 호출한 결과로 임의의 `WSTRB=0101` 패턴까지 확인했다고 결론지을 수 없습니다. 9.1의 마스크 시험과 보드의 32비트 쓰기는 다른 항목으로 기록합니다.

### 주소 이전 시험

기준 주소를 변경한 새 하드웨어를 내보낸 경우 이전 BSP를 사용하는 프로그램이 어느 주소를 읽을지 먼저 계산합니다. 플랫폼을 갱신하고 다시 빌드한 다음 ID 읽기가 성공한 뒤에만 SCRATCH를 시험합니다. 새로운 주소가 배정되었더라도 0·4·8의 상대 오프셋은 유지되는지 확인합니다.

## 9.7 ILA와 XSDB를 함께 사용하기

ILA IP를 직접 추가하거나 합성 후 관심 넷을 고를 수 있습니다. 후자를 택하면 합성한 디자인에서 Set Up Debug를 열고 대상 넷을 지정합니다. 합성 중 없어지는 내부 신호는 설계 사본에서 MARK_DEBUG를 지정해 다시 합성할 수 있습니다. ILA의 샘플 클록은 관찰할 AXI 클록과 맞춥니다. [AMD UG908의 ILA 프로브 파일](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Reading-ILA-Probes-Information)

| 관찰 목적 | 후보 프로브 | 캡처에서 읽을 값 |
|---|---|---|
| 주소 수락 | AWADDR, AWVALID, AWREADY | IP 입력에서 4를 수락한 클록 |
| 데이터 수락 | WDATA, WSTRB, WVALID, WREADY | 쓴 값과 실제 바이트 마스크 |
| 응답 | BRESP, BVALID, BREADY | 응답을 받은 클록과 상태 |
| 재읽기 | ARADDR, ARVALID, ARREADY, RDATA, RVALID, RREADY, RRESP | 읽기 요청에 대응하는 값과 응답 |

깊이 1024에 샘플 클록이 50MHz이고 매 주기 저장한다면 관찰 창은 약 20.48µs입니다. ILA 추가 후 다시 구현하고 같은 빌드의 `.bit`와 `.ltx`를 Hardware Manager에 연결합니다. ID 읽기 직후, SCRATCH 쓰기 직전에 소프트웨어 중단점을 둡니다. ILA에서 AWVALID와 AWREADY가 함께 1이고 AWADDR가 4인 조건으로 트리거를 걸고 수집을 시작한 다음 앱을 재개합니다. 데이터가 먼저 들어올 가능성에 대비해 트리거 이전 샘플도 남깁니다. UART 출력까지 전부 담기 어렵다면 읽기와 쓰기를 별도로 캡처합니다.

UART 콘솔은 실행 중인 소프트웨어의 출력을 보여 줍니다. JTAG를 통한 XSDB는 선택한 코어의 상태를 확인합니다. 전용 실습 세션에서 XSDB의 `connect`와 `targets`로 장치를 보고, 표시된 코어 번호를 이용해 `targets 번호`로 선택합니다. 실행 중인 코어를 `stop`으로 멈춘 뒤 `rrd`로 레지스터를 확인하고 `con`으로 재개합니다. 멈춘 앱의 UART 출력이 끊기는 것은 자연스러운 현상입니다. 대상 목록을 새로 읽고 실제 코어와 메모리 주소를 확인합니다. [AMD 디버거 사용 예](https://docs.amd.com/r/2021.2-English/ug1400-vitis-embedded/Running-Tcl-Scripts)

## 9.8 실패를 좁히고 증거 정리하기

- ID 읽기 전에 멈추면 PS 초기화, PL 프로그램 여부, 주소 구간과 주변장치 리셋부터 확인합니다.
- ILA가 트리거되지 않으면 클록과 프로브 파일을 확인합니다. 쓰기에 앞서 ID 불일치로 함수가 종료됐는지도 봅니다.
- AW만 보이면 W가 더 먼저 수락되었는지, WREADY가 내려갔는지 확인합니다. RDATA는 RVALID와 RREADY가 함께 1인 에지에서 기록합니다.
- 실험 기록은 C 모델 로그, 보드·도구 버전, 주소표, 구현 타이밍 요약, 코어 실행 결과, 수락 에지를 표시한 ILA 캡처입니다. 실제 보드가 없다면 C 모델과 RTL 검증까지만 완료로 표시합니다.
