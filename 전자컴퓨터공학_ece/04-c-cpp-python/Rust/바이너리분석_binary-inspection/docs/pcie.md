# PCIe Configuration Space와 링크 회귀 판정

[소스](../src/pcie.rs) · [테스트](../tests/pcie.rs) · [Python 덤프 생성기](../tools/generate_fixtures.py)

## 1. 덤프와 실제 장치의 구분

이 프로젝트는 이미 저장된 64바이트, 256바이트 또는 4096바이트의 Type-0 endpoint configuration snapshot을 읽습니다. 64바이트만 있으면 capability list는 미관측으로 남고, 256바이트만 있으면 extended capability와 AER를 알 수 없습니다. 접근 제한이나 dump 오류는 정상 상태와 구분합니다. BAR sizing을 위한 all-ones 쓰기, config write, retraining, reset 및 sysfs 접근은 수행하지 않습니다.

## 2. 헤더 및 BAR의 비트 해석

| 위치 | 의미 |
|---|---|
| 0x00/0x02 | Vendor ID / Device ID |
| 0x04/0x06 | Command / Status |
| 0x08 | Revision 및 Class Code |
| 0x0e | Header Type |
| 0x10..0x27 | BAR 0..5 |
| 0x34 | Type-0 conventional capability pointer |

메모리 BAR의 하위 4비트는 속성이고 I/O BAR의 하위 2비트는 주소가 아닙니다. 64비트 메모리 BAR는 두 슬롯을 결합합니다. 예제에서는 BAR0 low=0x8000000c, BAR1 high=1이므로 address=0x180000000, prefetch=true입니다. low가 0이면 구현되지 않았거나 할당되지 않은 상태를 구분할 수 없어 목록에서 제외합니다. BAR 주소만으로 aperture size를 알 수 없습니다. 레거시 below-1MiB 메모리 BAR는 이 축소 도구에서 지원하지 않습니다.

## 3. Capability chain과 방어적 파싱

Status bit 4를 보고 conventional capability list가 표시되어 있는지 확인합니다. pointer는 0x40..0xfc이며 4바이트 정렬을 요구하고 visited table로 순환을 검출합니다. PCI Express capability ID 0x10의 endpoint/legacy endpoint에 한해 Link Capability(+0x0c)와 Link Status(+0x12)를 읽습니다. Link Status의 속도 코드와 width를 별도 추출합니다.

Extended capability는 전체 4KiB snapshot에서 0x100부터 읽습니다. 각 헤더의 ID bits[15:0], version[19:16], next[31:20]을 해석하고 포인터의 정렬 및 반복을 검사합니다. AER ID 1에서 uncorrectable status, mask, severity, correctable status, mask를 읽습니다. unknown capability의 모든 내용과 사양별 payload 길이·중첩은 검증하지 않습니다. 전체 configuration validator가 아니라 필요한 필드를 읽는 도구입니다.

## 4. 전후 비교 정책

```text
new_uncorrectable = after.uncorrectable & !before.uncorrectable
new_correctable   = after.correctable   & !before.correctable
```

이는 새로 관측된 상태 비트이며 사건 수가 아닙니다. 이미 1인 비트에서 새로운 오류가 발생했거나 중간에 set/clear된 것은 두 덤프로 알 수 없습니다. AER mask가 바뀌면 보고 조건의 차이를 별도 표시합니다. 이 정책은 보수적으로 masked status도 새로 설정되면 FAIL입니다.

| 결과 | 정책 |
|---|---|
| PASS / 0 | identity 일치, 유효한 링크 및 AER 자료, 검사된 회귀 없음 |
| FAIL / 1 | identity 변경, 속도/폭 하락, 새 AER status 비트 |
| INCOMPLETE / 2 | 링크 또는 AER 증거 부족, 보고 정책 변경(별도 FAIL이 없는 경우) |
| ERROR / 3 | 입력/파싱 실패 |

비교는 BAR 변경과 command register 변경을 판정 기준에 포함하지 않습니다. 이는 특정 검증 계획에 따라 추가해야 합니다. 두 endpoint가 동일한 ID를 가졌다고 반드시 동일 물리 장치라는 의미도 아닙니다. 실제 실험에서 BDF, 토폴로지, 수집 시점, 장치 serial 또는 다른 식별 자료를 따로 기록해야 합니다.

## 5. 실행된 합성 사례

| 이전 | 이후 | 판정 |
|---|---|---|
| speed code 3, width x4, AER 0 | 동일 | PASS |
| speed code 3, x4 | code 2, x2, correctable status 0x40 | FAIL |
| 4096바이트 전체 덤프 | 256바이트만 제공 | INCOMPLETE |

속도 코드 3과 2는 각각 8.0 및 5.0 GT/s의 신호 전송률을 나타냅니다. payload throughput과 동일하지 않습니다. correctable AER 0x40은 Bad TLP 상태 비트에 해당합니다. 위 숫자는 실제 보드의 오류 사례가 아니라 Python으로 생성한 검증 fixture입니다.

근거: [Linux pci_regs.h](https://github.com/torvalds/linux/blob/master/include/uapi/linux/pci_regs.h)의 PCI_BASE_ADDRESS, PCI_EXP_LNKCAP/LNKSTA, PCI_EXT_CAP 및 PCI_ERR_* 정의. 실제 시스템의 장치 접근과 오류 보고는 플랫폼 및 PCIe 사양을 추가 확인해야 합니다.
