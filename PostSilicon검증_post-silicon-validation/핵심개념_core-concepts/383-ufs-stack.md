# 383. UFS Architecture — UTP·UniPro·M-PHY·Host Controller

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Universal Flash Storage(UFS)는 embedded storage의 command 처리와 data transport를 제공하는 표준 계열이다. storage command/UPIU, UTP, UniPro link 및 M-PHY physical layer, UFS host controller interface의 역할을 구분한다.

## 2. 내부 구조와 동작

```text
Host storage driver/controller → UTP/UPIU → UniPro link → M-PHY lanes → UFS device
```

- UFS는 SCSI 계열 command model 및 UPIU transport 표현 등을 활용한다. command response와 physical/link 상태는 별도 evidence다.
- UniPro는 link/protocol transport 기능, M-PHY는 electrical signaling 및 지원 speed/power mode 관련 기능을 담당한다. generation별 기능을 확인한다.
- host controller의 descriptor/queue, link startup, power mode negotiation 및 device initialization은 각각 구분되는 상태 전이다.

## 3. 세 가지 이해 사례

1. link startup 성공 후 storage identify나 command 처리에서 실패할 수 있다.
2. high-speed mode에서만 오류가 늘면 M-PHY/UniPro 조건 및 host descriptor 처리의 가설을 분리한다.
3. hibernation과 같은 low-power 전환 이후 첫 command 지연은 link exit와 software scheduling을 함께 분석한다.

## 4. 실무에서 보는 증거와 오류 판단

UFS/controller revision, link mode/gear/lanes, startup and power state, UPIU/command identity, host queue, completion status 및 actual data를 확인한다.

## 5. 면접에서 설명하기

**질문:** UFS의 M-PHY와 PCIe PHY를 같은 protocol로 볼 수 있는가?

**답:** 아니다. 둘 다 고속 serial 기술이지만 규격, link state 및 상위 transport가 다르다.

## 6. 관련 개념과 참고 자료

[56-sd-emmc-ufs](56-sd-emmc-ufs.md) · [107-runtime-pm](107-runtime-pm.md) · [256-pcs-pma-phy](256-pcs-pma-phy.md) · [357-sata-ahci](357-sata-ahci.md)

- <https://docs.kernel.org/scsi/ufs.html>
- <https://www.mipi.org/specifications/unipro>
- <https://www.mipi.org/specifications/m-phy>

[전체 개념 목차](README.md)
