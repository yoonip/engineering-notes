# 28nm Artix-7(XC7A100T) 서브사이클 물리 실리콘 특성 평가·DDR2-400 78ps Data-Eye·커스텀 JTAG(BSCANE2)·ISO-26262 SEU 및 Linux 6.x 검증 플랫폼 | 28nm Artix-7 (XC7A100T) sub-cycle physical silicon characterization, zero-MIG DDR2-400 78ps Data-Eye, custom JTAG (BSCANE2), ISO-26262 SEU and Linux 6.x validation stack

Digilent Nexys 4 DDR(`Xilinx Artix-7 XC7A100T-1CSG324C`, JTAG `IDCODE = 0x13631093`, 웨이퍼 eFUSE DNA `0x3A0D8750718A181F`, `FT2232HQ` 직렬 `210292646115`)에서 기성 MIG·ILA IP 없이 7시리즈 물리 실리콘 프리미티브 12종(`MMCME2_ADV`, `CARRY4`, `XADC`, `DNA_PORT`, `IDELAYCTRL`, `IDELAYE2`, `ODDR`, `IDDR`, `BSCANE2`, `ICAPE2`, `FRAME_ECCE2`, `STARTUPE2`)과 기판 실장 주변 칩 6종(`MT47H64M16HR DDR2`, `LAN8720A 100M PHY`, `ADT7420`, `ADXL362`, `ADMP421`, `S25FL128S`)을 단일 32비트 듀얼 마스터(`JTAG` + `921,600 bps UART`) MMIO 계측 SoC로 통합하고, Linux 6.x `serdev` 커널 드라이버, C++17 고속 SLT 엔진, 28nm CMOS 디지털 트윈 상관성 모델까지 검증한 물리 실리콘 검증 벤치입니다.

[Post-Silicon 검증 목차](../../PostSilicon검증_post-silicon-validation/README.md) · [기술 백서 PDF](docs/XC7A100T_28nm_Post_Silicon_Validation_Report.pdf) · [원본 저장소](https://github.com/yoonip/nexys4ddr-28nm-silicon-validation) · [검산 코드](verify.py) · [프로젝트 목록](../README.md)

## 1. 문제 정의와 3트랙 통합 서브사이클 물리 검증 구조

정적 타이밍 분석(STA)이 통과된 클록 주기 위에서 버스 트랜잭션이나 패킷 순서만 확인하는 프로토콜 수준 시험으로는 클록 사이클 내부 피코초(`ps`) 영역에서 발생하는 동적 전원전압 강하(`di/dt` `VCCINT` 드룹), 다이 공간 공정 산포, 플립플롭 메타스태빌리티 개구부, 외부 DRAM 핀별 데이터 아이(Data-Eye) 마진, 방사선 단일 비트 반전(SEU) 복구 특성을 관측할 수 없습니다. 본 구현은 외부 오실로스코프 없이 칩 내부의 동적 미세 위상 시프터(`14.881 ps/step`)와 고속 캐리 지연선(`1.509 ps/tap`), 핀별 프로그래머블 I/O 지연 탭(`78.125 ps/tap`), 내부 구성 프레임 ECC 포트를 조합하여 28nm 실리콘의 물리 한계와 보드 수준 신뢰성을 정량 계측하도록 여섯 계층으로 설계했습니다.

| 계층 | 대상 하드웨어 및 프리미티브 | 주요 소스 경로 |
| --- | --- | --- |
| L1. 듀얼 마스터 MMIO 코어 | `921,600 bps` `CRC-16-CCITT` 패킷 브리지 및 IEEE 1149.1 `BSCANE2(USER1/USER2)` 32비트 버스 아비터 | [uart_crc16_mmio_bridge.sv](rtl/core/uart_crc16_mmio_bridge.sv), [nexys4ddr_psv_top.sv](rtl/top/nexys4ddr_psv_top.sv), [nexys4ddr_silicon_val.xdc](rtl/constraints/nexys4ddr_silicon_val.xdc) |
| L2. Track 1 28nm 코어 물리 | `DNA_PORT`, `XADC` DRP, `MMCME2_ADV`(`VCO=1.2 GHz`, `14.881 ps`), 8,192노드 Power-Virus, 128탭 `CARRY4` TDC, 5영역 공간 RO, `FDRE` 개구부 | [die_dna_and_xadc_mon.sv](rtl/track1_physics/die_dna_and_xadc_mon.sv), [mmcm_ps_shmoo_and_power_virus.sv](rtl/track1_physics/mmcm_ps_shmoo_and_power_virus.sv), [carry4_tdc_ro_metastability.sv](rtl/track1_physics/carry4_tdc_ro_metastability.sv) |
| L3. Track 2 직결 DDR2-400 PHY | 무-MIG 순수 RTL `DDR2-400(200 MHz, 1 UI = 2,500 ps)` 컨트롤러, 16×`IDELAYE2(78.125 ps)` Read Eye, 리프레시 차단 Retention, Raw `ACT-PRE` Rowhammer | [ddr2_direct_phy_characterizer.sv](rtl/track2_ddr2/ddr2_direct_phy_characterizer.sv) |
| L4. Track 3A DFT·기능안전 | `BSCANE2` 64비트 JTAG DTM + `256×64b` 트레이스 LA, `ICAPE2(X32)` + `FRAME_ECCE2` 프레임 신드롬 감사, 1사이클(`10.0 ns`) 자동 스크러빙 TMR SEU/MBU 주입기 | [bscan_jtag_dtm_and_trace.sv](rtl/track3_safety_dft/bscan_jtag_dtm_and_trace.sv), [icap_seu_ecc_and_tmr.sv](rtl/track3_safety_dft/icap_seu_ecc_and_tmr.sv), [openocd_xc7a100t_tap_audit.tcl](scripts/openocd_xc7a100t_tap_audit.tcl) |
| L5. Track 3B 무배선 5칩 SLT | `LAN8720A` `50 MHz RMII` 100M 루프백 + FCS 오류 주입, `ADT7420` I2C, `ADXL362` 정전기 Self-Test, `ADMP421` `2.5 MHz` PDM `CIC3`, `STARTUPE2` `S25FL128S` QSPI | [onboard_multichip_slt.sv](rtl/track3_peripherals/onboard_multichip_slt.sv), [nexys_slt_engine.cpp](host_cpp_slt/nexys_slt_engine.cpp) |
| L6. Linux 6.x 드라이버·Twin | `nexys_psv_kmod.c`(10개 UAPI `ioctl`·`sysfs`), 호스트 `kshim` 8종 퍼징·실물 연동, Sakurai 알파-파워 28nm 디지털 트윈 및 오프라인 검산 | [nexys_psv_kmod.c](linux_kernel/drivers/misc/nexys_psv_kmod.c), [nexys_psv.h](linux_kernel/include/uapi/linux/nexys_psv.h), [silicon_28nm_digital_twin.py](validation/silicon_28nm_digital_twin.py), [verify.py](verify.py) |

~~~mermaid
flowchart LR
    Host["Host C++17 SLT / Python Twin / Linux 6.x serdev"] -->|921.6 kbps CRC16| Arb["32-bit Dual-Master MMIO Bus"]
    JTAG["IEEE 1149.1 JTAG TAP + OpenOCD / Vivado"] -->|BSCANE2 USER1/USER2| Arb
    Arb --> T1["Track 1: 14.88ps MMCM Shmoo, 128-Tap CARRY4 TDC, 5-Region RO, XADC"]
    Arb --> T2["Track 2: Zero-MIG DDR2-400 PHY, 16x IDELAYE2 78.125ps Eye & Rowhammer"]
    Arb --> T3A["Track 3A: ICAPE2 + FRAME_ECCE2 Readback & 10ns Auto-Scrub TMR SEU"]
    Arb --> T3B["Track 3B: LAN8720A 100M RMII, ADXL362 ST, ADT7420, ADMP421, S25FL128S"]
~~~

## 2. 브링업과 실물 구현에서 규명한 다섯 가지 하드웨어·타이밍 메커니즘

Vivado 2024.1 배치 합성·배치배선(`19,747` LUT, `32,873` FF, `484` `CARRY4`, 전 클록 도메인 홀드 여유 `WHS = +0.010 ns`, 홀드 위반 0건)과 실물 브링업 과정에서 확인하고 해결한 다섯 가지 물리·설계 조건입니다.

1. JTAG `FUSE_DNA` 레지스터와 패브릭 내부 `DNA_PORT`의 비트 시프트 역순 관계 규명: 외부 JTAG TAP에서 읽은 64비트 `REGISTER.EFUSE.FUSE_DNA`(`0x3A0D8750718A181F`)는 LSB 우선 시프트 순서를 따르는 반면, 패브릭 내부 `DNA_PORT` 프리미티브(`1.5625 MHz` 시프트 클록)는 57비트 식별자를 MSB(비트 56)부터 출력합니다. `bitrev64(0x3A0D8750718A181F) & ((1 << 57) - 1)` 연산값이 패브릭 실측 판독값 `0x018518E0AE1B05C`와 57비트 전 구간 일치함을 확인했습니다.
2. 이종 클록 도메인(`100 MHz` MMIO ↔ `200 MHz` DDR2 PHY 및 `50 MHz` RMII/ICAP) 간 1사이클 펄스 소실 차단: 초기 브링업에서 `100 MHz` 레지스터 쓰기로 생성한 1사이클(`10 ns`) 시작 펄스를 `50 MHz`(`20 ns`) 도메인에서 2단 플립플롭으로만 샘플링할 때 위상 정렬에 따라 요청이 누락되거나 `DDR2 AUTO REFRESH` 카운터와 충돌하는 현상을 확인했습니다. [ddr2_direct_phy_characterizer.sv](rtl/track2_ddr2/ddr2_direct_phy_characterizer.sv)와 [onboard_multichip_slt.sv](rtl/track3_peripherals/onboard_multichip_slt.sv)의 도메인 경계를 모두 에지 검출형 토글(Toggle) 핸드셰이크로 교체하고, DDR2 `BL=4` 버스트 판독 파이프라인의 4번째 워드(`0x9A9A`) 포착 대기 시간을 `IDELAYE2`+`IDDR`+2단 동기화 지연 합계인 10사이클로 정렬하여 16개 전 레인 무오류 아이 개방을 달성했습니다.
3. 8,192비트 Power-Virus 전역 배선 혼잡 억제와 전 클록 홀드 타이밍 종료: 8,192개 200 MHz 토글 플립플롭을 단일 전역 환형 시프트 체인으로 연결하면 배선 혼잡이 `IDELAYE2` 데이터 캡처 경로까지 침범해 홀드 슬랙을 악화시킵니다. [mmcm_ps_shmoo_and_power_virus.sv](rtl/track1_physics/mmcm_ps_shmoo_and_power_virus.sv)에서 Power-Virus를 32비트 국부 클러스터(256개 클러스터 × 32 FF)로 분할하고 128비트 버스트 비교기를 3단 파이프라인 팝카운트로 분리하여 `67,000`개 이상의 전체 타이밍 종단점에서 홀드 위반 0건(`WHS = +0.010 ns`)을 확보했습니다.
4. `STARTUPE2` 구성 후 전용 `CCLK` 핀 구동과 `S25FL128S` CFI 헤더 판독: 7시리즈 FPGA에서 구성 완료 후 온보드 QSPI 플래시(`S25FL128S`) 클록 핀은 일반 I/O로 접근할 수 없고 `STARTUPE2.USRCCLKO` 프리미티브를 통해서만 구동되며, `UG470` 규격상 구성 직후 첫 3개의 클록 펄스가 내부에서 마스킹됩니다. 초기화 더미 클록 인가 후 `0x9F`(`RDID`) 명령으로 제조사·용량 식별자 `0x4D182001`과 바이트 `16..19`의 JEDEC CFI 문자열 `"QRY\x02"`(`0x02595251`)를 정확히 회수했습니다.
5. 호스트 64비트 LLP64 환경의 `unsigned long` `ioctl` 포인터 절단 방지: Linux 커널 네이티브 LP64 ABI에서는 `ioctl` 인자 `unsigned long arg`가 64비트이지만 Windows MinGW-w64 LLP64 호스트 하네스에서는 `unsigned long`이 32비트로 컴파일되어 사용자 구조체 포인터 상위 비트가 절단됩니다. [nexys_psv_kmod.c](linux_kernel/drivers/misc/nexys_psv_kmod.c)와 [linux_kshim.h](linux_kernel/kshim/linux_kshim.h)에서 커널 빌드 시 `unsigned long`, 호스트 `kshim` 빌드 시 `uintptr_t`로 매핑하는 `k_ulong_arg_t` 추상화를 도입해 8종 경계·오류 주입 퍼징과 실물 `COM5` 연동을 동일 소스에서 검증했습니다.

## 3. 3트랙 10단계 실물 실리콘 계측 구현

- Track 1 코어 다이 서브사이클 타이밍·TDC·공간 산포·메타스태빌리티(Stage 01–05): `MMCME2_ADV` VCO를 `-1` 스피드 그레이드 상한인 `1,200.0 MHz`로 구동해 `1 / (56 × 1.2 GHz) = 14.88095 ps` 단위로 캡처 클록 위상을 스윕하면서 0~8뱅크(최대 8,192개 200 MHz 토글 콘) Power-Virus 부하에 따른 252격자(`16,515,072` 사이클) 크리티컬 패스 Shmoo와 온다이 `XADC VCCINT` 드룹(`1,001.5 → 992.7 mV`, 최소 주기 이동 `+476.19 ps`)을 동시 측정합니다. 동일 `14.881 ps` 위상 스텝을 기준 자로 삼아 수직 배치된 32개 연속 `CARRY4` 체인(`SLICE_X52Y89..SLICE_X52Y120`, 128탭)을 인시츄 선형 교정(`1.509 ps/tap`, `CARRY4` 1타일당 `6.038 ps`, `R² = 0.9286`)하고, 5개 물리 슬라이스 영역에 고정 배치한 15단 `LUT1` 링 오실레이터(`86.68 ~ 149.01 MHz`)와 `28nm FDRE` 플립플롭의 10%~90% 천이 개구부(`119.05 ps`, 등가 지터 `σ = 46.45 ps`, 에지 충돌 불일치 `250,000`건)를 추출합니다.
- Track 2 무-MIG 직결 `DDR2-400` 16레인 피코초 Read Eye 및 셀 보유·Rowhammer(Stage 06–07): `200.000 MHz` `IDELAYCTRL`로 교정된 16개 개별 `IDELAYE2`(`78.125 ps/tap`, 32탭 = `2,500 ps` = `1.0 UI`)와 `IDDR`/`ODDR`로 외부 Micron `MT47H64M16HR-25E` DRAM을 직접 구동합니다. 연속 3 UI(`7,500 ps`, 96개 지연 점 × 점당 8,192비트)에 걸쳐 16개 전 핀(`DQ[0..15]`)의 비트 오류율을 동시 스캔하고, 최적 샘플링 중심(`ui_sel=3, tap=31`)에서 하드웨어 `7.8 µs AUTO REFRESH`를 `10 ~ 5,000 ms` 동안 강제 중단해 `131,072`비트 어레이의 실온 전하 보유 특성을 감사하며, 피해 행(`Row 512`) 양옆 인접 공격 행(`Row 511, 513`)에 최대 `2,000,000`회의 캐시 우회 Raw `ACT-PRE` Rowhammer 타격을 인가합니다.
- Track 3 커스텀 JTAG(`BSCANE2`), ISO-26262 `ICAPE2`/TMR SEU 및 무배선 5칩 SLT(Stage 08–10): 기성 ILA 없이 `BSCANE2(USER1 IR=0x02, USER2 IR=0x03)` 위에 자체 64비트 JTAG DTM과 `256×64b` 온칩 트레이스 로직 애널라이저를 구현해 Raw JTAG으로 기록한 `0x55AA7100`을 `COM5` UART에서 일관되게 회수합니다. 패브릭 내부 `ICAPE2(X32)`로 `IDCODE`(`0x13631093`)·`WBSTAR` 왕복 쓰기 및 `FDRO` 구성 프레임 판독을 구동해 `FRAME_ECCE2` 신드롬 20회 무오류 검증을 수행하고, 2-of-3 보터 재주입 구조의 자동 스크러빙 TMR 파이프라인에 단일 레인 SEU 90건(`10.0 ns` 1사이클 치유 `90/90`, 출력 오염 `0건`)과 이중 레인 MBU 15건(안전 알람 `15/15` 검출)을 주입합니다. 동시에 외부 배선 없이 `LAN8720A` `50 MHz RMII` 100 Mbps 내부 루프백 `1,000`프레임(`CRC-32` 매직 잔여값 `0xDEBB20E3`) 및 FCS 오류 주입 `100/100` 검출, `ADXL362` 정전기 액추에이터 물리 변위, `ADT7420` 온도, `ADMP421` `2.5 MHz` PDM `CIC3` 필터, `S25FL128S` QSPI와 네이티브 C++17 `2,000`회 연속 SLT를 실행합니다.

![14.88 ps 클록 위상 스윕과 8뱅크 Power-Virus 부하에 따른 2차원 타이밍 Shmoo](images/fig01_phase_droop_2d_shmoo.png)

![MMCM 미세 위상 기준을 이용한 128탭 CARRY4 TDC 인시츄 자체 교정](images/fig02_carry4_tdc_calibration.png)

![5영역 공간 링 오실레이터 분포와 온다이 XADC 대비 기판 ADT7420 열 과도 응답](images/fig03_spatial_ro_and_thermal.png)

![외부 Micron DDR2-400 DRAM 16개 전 데이터 핀의 78.125 ps 물리 Read Data-Eye](images/fig05_ddr2_16lane_read_eye.png)

![ISO-26262 TMR 10 ns 자동 치유 및 패브릭 내부 ICAPE2·FRAME_ECCE2 감사](images/fig07_icap_ecc_and_tmr_seu.png)

![LAN8720A 100 Mbps RMII 물리 루프백과 ADXL362 MEMS 정전기 Self-Test 응답](images/fig08_eth_100m_rmii_and_mems.png)

## 4. 실물 보드(`COM5` + `JTAG`) 계측 결과와 로컬 오프라인 검산

실물 `Nexys 4 DDR`(`XC7A100T-1CSG324C`, `COM5 @ 921,600 bps`, JTAG `210292646115A`)에서 수집한 10단계 측정 기록([evidence/](evidence/))과 Vivado 구현 지표, 하드웨어 없이 재실행할 수 있는 오프라인 회귀 검산 결과는 다음과 같습니다.

| 구분 | 검증 항목 | 확인된 수치 및 판정 |
| --- | --- | --- |
| Vivado 2024.1 물리 구현 | 합성·배치배선 자원 및 타이밍, OpenOCD TAP 감사 | `19,747` LUT, `32,873` FF, `484` `CARRY4`, `WHS = +0.010 ns`(홀드 위반 0건), DRC 오류 0건, OpenOCD 7시리즈 TAP FSM 통과 |
| 실물 보드 계측 (`JTAG`+`COM5`) | 웨이퍼 DNA 역순 일치 및 `BSCANE2` ↔ UART 버스 일관성 | JTAG `0x3A0D8750718A181F` ↔ `DNA_PORT` `0x018518E0AE1B05C` 57비트 일치, JTAG 기록 `0x55AA7100` UART 회수 일치 |
| 실물 보드 계측 (`COM5`) | `14.881 ps` 2D 위상×Power-Virus Shmoo 및 128탭 `CARRY4` TDC | 252격자(`16.5M` 사이클), `VCCINT` `1,001.5 → 992.7 mV`, 최소 주기 `+476.19 ps` 이동, TDC `1.509 ps/tap`(`R² = 0.9286`) |
| 실물 보드 계측 (`COM5`) | 5영역 공간 RO 산포·열 구배 및 `28nm FDRE` 메타스태빌리티 | RO `86.68 ~ 149.01 MHz`, `T_J - T_A = 23.67 → 25.03 °C`, `FDRE` 10–90% 개구부 `119.05 ps`(`σ = 46.45 ps`) |
| 실물 보드 계측 (`COM5`) | 무-MIG `DDR2-400` 16레인 Read Eye·Retention·Rowhammer | 16레인 전 핀 개방 `2,265.6 ~ 2,343.8 ps`(평균 `2,280.3 ps`, `91.21%` UI, 바이트 스큐 `-4.9 ps`), `5,000 ms` 무리프레시·200만 `ACT` 반전 `0건` |
| 실물 보드 계측 (`COM5`) | `ICAPE2`·`FRAME_ECCE2` 감사 및 ISO-26262 TMR SEU/MBU | `ICAPE2 IDCODE = 0x13631093`, `WBSTAR` 2회 일치, `FRAME_ECCE2` 20프레임 오류 `0건`, 1레인 SEU `90/90` `10 ns` 치유, 2레인 MBU `15/15` 검출 |
| 실물 보드 계측 (`COM5`) | 무배선 5칩 물리 SLT, Linux 6.x 커널 드라이버, C++17 2,000-Tx | `LAN8720A` 100M `1,000/1,000`·FCS 오류 `100/100`, `ADXL362` `Δ(+1595,-1546,+979) LSB`, `ADT7420` `0xCB`, `S25FL128S` `0x4D182001`, SLT `2,000/2,000`(`100.00%`, P50 `30.42 ms`) |
| 로컬 오프라인 검산 (`verify.py`) | 12종 프리미티브, 공장 XDC 핀, 피코초 양자, CRC16/CRC32, 10종 UAPI | 외부 보드 없이 RTL·커널 `kshim` 퍼징 8종·C++ 셀프테스트·실측 증거 정합성 통과 (`pytest` 7개 항목 전부 통과) |

이 폴더에서 Python 3.10 이상(호스트 C/C++ 셀프테스트 재컴파일 시 `gcc`/`g++` 포함)으로 아래 명령을 실행하면 외부 하드웨어 없이 12종 7시리즈 실리콘 프리미티브 인스턴스화, 공장 핀 제약, `14.88095 ps`·`78.125 ps` 시간 양자, 56건 단일 비트 `CRC-16` 반례 및 IEEE 802.3 `0xDEBB20E3` 잔여값, Linux 커널 10종 `ioctl` 퍼징, 10단계 실측 증거의 물리 불변식을 검산합니다.

~~~sh
python -B verify.py
python -m pytest -v
~~~

## English

This project implements a three-track physical silicon characterization, automotive functional-safety (ISO-26262), board-level multi-chip SLT, Linux 6.x kernel driver, and 28nm Digital Twin stack on a Digilent Nexys 4 DDR (`Xilinx Artix-7 XC7A100T-1CSG324C`, JTAG `IDCODE = 0x13631093`, eFUSE wafer DNA `0x3A0D8750718A181F`, FT2232HQ `210292646115`) without black-box MIG or ILA IP cores. Nine SystemVerilog RTL modules instantiate twelve native 7-Series silicon primitives (`MMCME2_ADV`, `CARRY4`, `XADC`, `DNA_PORT`, `IDELAYCTRL`, `IDELAYE2`, `ODDR`, `IDDR`, `BSCANE2`, `ICAPE2`, `FRAME_ECCE2`, and `STARTUPE2`) behind a dual-master 32-bit internal MMIO bus shared between a `921,600 bps` `CRC-16-CCITT` UART bridge and a custom IEEE 1149.1 JTAG Debug Transport Module (`BSCANE2` `USER1`/`USER2`).

Live measurements across ten automated stages on `COM5` and JTAG verified exact 57-bit bit-reversal equivalence between external JTAG `FUSE_DNA` (`0x3A0D8750718A181F`) and in-fabric `DNA_PORT` (`0x018518E0AE1B05C`) plus JTAG-to-UART MMIO coherence (`0x55AA7100`); swept capture clock phase in `14.88095 ps` steps (`VCO = 1,200 MHz`) across `252` Phase × 8-Bank (`8,192`-node) Power-Virus Shmoo points (`16.5M` 200-MHz cycles, `VCCINT` droop `1,001.5 -> 992.7 mV`, `+476.19 ps` setup cliff shift); calibrated a 128-tap (`32 x CARRY4`) picosecond delay line in situ to `1.509 ps/tap` (`R^2 = 0.9286`); mapped intra-die frequency variation across five floorplanned 15-stage ring oscillators (`86.68..149.01 MHz`), dual-sensor thermal transient response (`XADC` `T_J` vs I2C `ADT7420` `T_A`), and `28nm FDRE` setup/hold aperture (`119.05 ps` 10–90% width, `sigma = 46.45 ps`); characterized all 16 external Micron `MT47H64M16HR-25E` `DDR2-400` data pins at `78.125 ps` `IDELAYE2` resolution (`2,280.3 ps` mean open eye = `91.21%` of `2,500 ps` UI, `-4.9 ps` byte-lane skew) alongside `5,000 ms` unrefreshed charge-retention and `2,000,000` raw double-sided `ACT-PRE` Rowhammer activations; audited internal `ICAPE2` (`IDCODE`, `WBSTAR`, `FDRO`) and `20` error-free `FRAME_ECCE2` Hamming syndromes while proving `90/90` single-cycle (`10.0 ns`) auto-scrubbing TMR SEU heals and `15/15` double-lane MBU alarms; validated all five on-board mixed-signal/communication chips zero-wire (`LAN8720A` `1,000/1,000` 100M RMII loopback frames + `100/100` injected FCS faults, `ADXL362` electrostatic proof-mass deflection, `ADT7420` `0xCB`, `ADMP421` `2.5 MHz` PDM `CIC3`, and `S25FL128S` QSPI JEDEC/CFI via `STARTUPE2`); and achieved `100.00%` yield across `2,000` native C++17 SLT transactions alongside Linux 6.x `nexys_psv_kmod.c` (`10` `ioctl`s) live and fuzz verification. Running `python -B verify.py` and `python -m pytest -v` reproduces all seven regression suites offline without hardware.
