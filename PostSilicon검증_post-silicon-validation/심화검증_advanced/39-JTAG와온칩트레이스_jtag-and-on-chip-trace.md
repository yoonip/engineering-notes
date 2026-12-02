# JTAG와 온칩 트레이스 | JTAG and On-Chip Trace

[심화 검증 목차](README.md) · [첫 실리콘과 계측](../기초와실무_core/07-첫실리콘과계측_first-silicon-and-instrumentation.md) · [Linux 추적과 시간축 대조](22-리눅스추적과시간축대조_linux-tracing-and-timelines.md) · [스캔·MBIST와 수율 진단](26-스캔과MBIST및수율진단_scan-mbist-and-yield.md)

로그가 나오기 전에 칩이 멈추면 CPU가 어디에서 실행을 멈췄는지부터 보고 싶습니다. 반대로 여러 코어와 장치가 동시에 일할 때만 실패한다면 실행을 멈추는 순간 재현 조건이 바뀔 수 있습니다. JTAG로 확인한 연결 상태, 정지한 코어에서 읽은 상태, 실행 중 남긴 트레이스는 서로 다른 질문에 답합니다.

## TAP에서 확인하는 것과 프로세서 디버그에서 확인하는 것

IEEE 1149.1의 TAP(Test Access Port)은 칩의 시험 로직에 접근하는 표준 인터페이스입니다. TCK는 시험 클록, TMS는 TAP 상태를 선택하는 입력입니다. TDI와 TDO로 비트를 넣고 읽습니다. TAP의 명령 레지스터는 어떤 시험 기능과 데이터 레지스터를 사용할지 선택합니다. 이 명령은 CPU가 실행하는 프로그램 명령과 쓰임새가 다릅니다. 제작사가 제공하는 BSDL에는 부품의 경계 스캔 핀, 레지스터 길이와 지원 명령 등의 정보가 있습니다. [IEEE 1149.1 작업 그룹, TAP·경계 스캔 범위](https://grouper.ieee.org/groups/1149/1/) · [TI, JTAG/IEEE 1149.1 설계 자료](https://www.ti.com/lit/an/scta029/scta029.pdf)

| 관측 수단 | 보는 대상 | 결과를 해석할 때 확인할 것 |
| --- | --- | --- |
| TAP·스캔 체인 | JTAG 신호가 도달하는 장치와 선택된 시험 레지스터입니다. 체인에서는 한 장치의 TDO가 다음 장치의 TDI로 이어질 수 있습니다. | 장치 식별 값을 읽을 수 있어도 코어 클록, 외부 메모리 초기화, 부팅 성공이 입증되지는 않습니다. 식별 레지스터의 지원 여부를 부품 자료에서 확인합니다. |
| 경계 스캔 | 칩 핀 근처에 놓인 시험 셀로 보드 연결을 관찰하거나, 시험 모드에서 제어할 수 있습니다. | 구동 시험은 핀 상태를 바꿀 수 있습니다. 다른 부품이 같은 선을 구동하는 경우를 포함해 기판용 승인 절차를 따릅니다. |
| 프로세서 디버그 | 지원되는 구현에서 실행 정지·재개, 브레이크포인트, 정지 시점의 레지스터 상태를 확인합니다. | 정지에 포함되는 코어와 주변 장치, 각 기능의 전원·리셋 조건이 제품마다 다릅니다. |
| Arm SWD | 지원되는 Arm 디버그 연결에서 클록 SWCLK와 양방향 데이터 SWDIO를 사용합니다. | JTAG 체인 또는 경계 스캔과 별도의 디버그 연결 방식입니다. SWO나 다른 트레이스 출력의 지원 여부는 따로 확인합니다. |

Arm CoreSight를 쓰는 장치에는 JTAG나 SWD를 통해 디버그 포트에 접근하는 구성이 있습니다. 그 포트에서 연결된 코어를 열거할 수 있는지는 SoC가 어떤 회로를 구현했고 어느 전원 도메인이 동작하는지에 따릅니다. 현장에서 처음 연결할 때는 개발용으로 승인된 보드의 커넥터, 기준 전압, 접지와 장비 설정을 공식 자료에서 확인합니다. 디버그가 허용된 장비와 범위에서 관측값을 수집합니다. [Arm Cortex-M3 데이터시트, 디버그 인터페이스](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Processor%20Datasheets/Arm%20Cortex-M3%20Processor%20Datasheet.pdf) · [Arm, CoreSight 디버그 포트와 구성 요소](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/how-to-debug-coresight-basics-part-2)

## 실행을 멈출 때와 그대로 둘 때

부트 코드가 예외 처리기에 들어가고 그 상태가 유지된다면 코어를 정지해 PC(Program Counter), 예외 종류, 스택과 해당 빌드의 명령을 비교할 수 있습니다. 부팅 중에는 CPU 클록이나 전원 도메인이 아직 준비되지 않았을 수 있으므로 연결 실패가 곧 칩 전체 무응답이라는 뜻은 아닙니다. 전원·리셋·참조 클록을 먼저 확인하고, TAP의 응답과 CPU의 실행 가능 여부를 별도로 기록합니다.

정지 디버그를 사용할 때는 다른 코어, DMA, 타이머, 외부 장치가 함께 멈추는지 확인합니다. 코어만 멈추면 그 사이에 외부 장치의 데이터가 쌓이거나 워치독이 만료될 수 있습니다. 반대로 디버거 연결 때 특정 타이머가 함께 정지되는 구성에서는 원래 실패가 가려질 수 있습니다. 요청 간격이나 IRQ 마감이 쟁점이면 정지 전 관측값과 실행 중 수집한 트레이스를 우선 비교합니다. 디버그 도구를 붙인 뒤의 결과에는 관측 조건을 명시합니다. [Arm, CoreSight의 실행 제어와 교차 트리거](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/how-to-debug-coresight-basics-part-1)

## 트레이스가 만들어지고 저장되는 경로

온칩 트레이스는 실행 상태를 패킷으로 기록합니다. 예를 들어 Arm CoreSight의 ETM은 CPU의 명령 흐름을 되짚는 데 쓸 수 있습니다. 시스템 트레이스 매크로셀(STM)은 소프트웨어 표식이나 시스템의 계측 사건을 기록하는 데 사용됩니다. AXI 같은 버스의 관측은 지원되는 버스 모니터에서 채널·주소·응답 등 해당 측정점의 정보를 확인합니다. 명령 트레이스에서 특정 함수가 실행됐다는 기록과 버스에서 실제 거래가 수락됐다는 기록은 각각 남깁니다. 일부 ETM 구현의 데이터 트레이스 기능도 제품 문서가 정한 주소·데이터 관측 범위를 따릅니다. [Arm, Understanding Trace v2.0 §2·5](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Learn%20the%20Architecture/Understanding%20Trace.pdf) · [AMD PG037, AXI Performance Monitor](https://docs.amd.com/v/u/en-US/pg037_axi_perf_mon)

```mermaid
flowchart LR
    E["CPU 명령 흐름 · ETM"] --> F["Trace funnel · 여러 소스를 합침"]
    S["소프트웨어 표식 · STM"] --> F
    F --> R["캡처 경로 선택 또는 복제"]
    R --> B["온칩 순환 버퍼 또는 시스템 메모리"]
    R --> P["지원 장비의 외부 트레이스 포트"]
    T["오류나 외부 사건 · 트리거"] -.-> B
    B --> D["패킷 디코딩과 빌드 정보 대조"]
    P --> D
```

트레이스 소스는 기록을 만들고, 퍼널(funnel)은 여러 소스의 패킷을 모아 보냅니다. 싱크(sink)는 이 패킷을 온칩 버퍼나 시스템 메모리에 저장하거나 외부 포트로 내보내는 경로의 끝입니다. 트리거를 소스나 싱크에 전달하는 CoreSight 구성에서는 교차 트리거 인터페이스(CTI)가 쓰일 수 있습니다. 그림은 설명용 구성이며 경로 선택, 트리거 연결, 저장 크기는 SoC에 따라 다릅니다. Linux의 CoreSight 지원에서는 장치·커널 구성이 허용하면 `perf`가 명령 트레이스를 AUX 버퍼로 받아 저장할 수 있습니다. [Arm, CoreSight 퍼널과 캡처 장치](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/how-to-debug-coresight-basics-part-3) · [Linux CoreSight 장치 구조](https://docs.kernel.org/trace/coresight/coresight.html) · [Linux CoreSight와 perf](https://docs.kernel.org/trace/coresight/coresight-perf.html)

명령 트레이스는 실행 파일의 명령과 함께 해석합니다. 동일한 펌웨어 또는 커널의 빌드 식별자, 코어와 실행 문맥, 실행 파일이 적재된 주소를 보존합니다. UART·커널 로그와 비교할 때는 타임스탬프가 같은 시계인지 확인하고, 시계가 다르다면 두 기록에서 동일 사건을 나타내는 표식을 찾습니다. 이러한 대응이 없다면 시각 차이를 그대로 뺄 수 없습니다. 트레이스를 시스템 메모리에 쓰는 구성에서는 그 쓰기도 메모리 트래픽입니다. 성능이 쟁점이라면 같은 부하를 기록 기능을 켠 조건과 끈 조건에서 비교합니다.

## 트리거 앞뒤에 얼마나 남나요

순환 버퍼는 가득 차면 오래된 데이터를 덮어쓰면서 최근 기록을 보존합니다. 트리거 전 사건을 보고 싶다면 먼저 버퍼에 기록을 시작합니다. 트리거 뒤에도 정해진 양을 더 기록할 수 있는 구성이라면, 오류 직전의 경로와 오류 처리 과정에 각각 예산을 나눕니다. 예를 들어 특정 이벤트가 발생했을 때 바로 정지하면 그 뒤의 복구 코드를 볼 수 없습니다. 반대로 종료가 너무 늦으면 트리거 직전 자료가 덮어쓰일 수 있습니다. 소스 선택과 주소 범위 필터는 보려는 경로의 기록 비중을 높이는 데 활용합니다. [Arm, 순환 버퍼와 트리거](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/how-to-debug-coresight-basics-part-3)

| 예시 설정 | 계산 | 해석 |
| --- | --- | --- |
| 유효 버퍼 128 KiB, 저장되는 총 스트림 32 MiB/s | `128 KiB ÷ 32 MiB/s ≈ 3.91 ms` | 기록량만으로 구한 전체 시간입니다. |
| 트리거 뒤 32 KiB를 채우고 정지 | `32 KiB ÷ 32 MiB/s ≈ 0.98 ms` | 일정한 기록률에서 확보할 수 있는 후반 구간입니다. |
| 트리거 시점에 버퍼가 차 있었고 이후 32 KiB를 덮어씀 | `96 KiB ÷ 32 MiB/s ≈ 2.93 ms` | 남을 수 있는 트리거 전 구간입니다. 버퍼가 덜 차 있었다면 실제 기록은 더 짧을 수 있습니다. |
| 트리거 이후 기록률이 64 MiB/s로 증가 | `32 KiB ÷ 64 MiB/s ≈ 0.49 ms` | 같은 바이트 예산이더라도 일이 몰리면 시간 구간이 짧아집니다. |

이 계산은 합쳐진 스트림의 기록률이 일정하고 캡처에서 데이터가 빠지지 않았다는 가정입니다. 실제 명령 경로에 따라 압축된 패킷의 양이 바뀌고, 둘 이상의 트레이스 소스를 켜면 기록률도 바뀝니다. 기록에는 다음 경계를 표시합니다.

- 순환 덮어쓰기로 없어진 구간과 소스·전송·도구에서 넘쳐 유실된 구간을 구분합니다. 도구가 보고한 손실·절단 표시, 처음과 끝의 유효한 시간, 트리거 위치를 저장합니다.
- 원시 바이트가 남아 있어도 디코더가 동기 패킷을 찾기 전에는 명령을 해석하지 못할 수 있습니다. 보고에는 처음 해석 가능한 지점과 해석이 끊긴 구간을 같이 남깁니다.
- 특정 함수가 보이지 않았을 때는 필터 범위, 실제 캡처 구간, 디코딩 상태를 확인합니다. 전 구간의 기록이 있는지 확인하기 전에는 함수가 실행되지 않았다고 판단할 수 없습니다. [Arm, 트레이스 오버플로와 복구](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/how-to-debug-coresight-basics-part-3) · [Linux perf의 AUX 링 버퍼](https://docs.kernel.org/userspace-api/perf_ring_buffer.html)

## 연습 | 드라이버가 인터럽트를 놓쳤다고 보이는 경우

가상의 측정에서 장치는 오류 표식을 냈는데 커널 로그에는 인터럽트 처리기가 나타나지 않았습니다. 트레이스에 처리기 주소가 보이지 않는 것만으로는 실제 누락을 판단하기 어렵습니다.

1. 트리거가 어느 하드웨어 사건에서 왔는지, 어떤 코어와 시간대를 기록했는지, 트리거 앞뒤가 실제로 디코딩됐는지 확인합니다.
2. 장치가 IRQ를 요청했는지 보여 주는 관측과 코어가 예외 처리기로 들어갔는지 보여 주는 관측을 나눕니다. 버스 트레이스나 장치 상태는 요청 경로를, 명령 트레이스는 코어 실행을 확인하는 데 씁니다.
3. 실행 중 기록에서 필요한 구간만 빠졌다면 기록 소스와 주소 필터를 좁혀 다시 수집합니다. 코어를 멈춘 시험을 병행했다면 그 시험은 정지 시점의 상태 기록으로 남깁니다.

## English summary

A JTAG TAP, boundary scan, processor run control, and on-chip trace expose different parts of a system. Use authorized targets and correlate instruction flow, bus observations, and event markers. The worked capture budget distinguishes retained bytes, valid decoded time, and missing evidence.
