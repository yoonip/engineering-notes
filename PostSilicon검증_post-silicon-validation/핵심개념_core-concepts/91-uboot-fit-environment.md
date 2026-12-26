# 91. U-Boot Environment & FIT — 부트 설정과 이미지 컨테이너

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

U-Boot environment는 boot command와 경로 등을 담는 설정이다. FIT(Flattened Image Tree)는 kernel·FDT·ramdisk 등 image와 configuration을 구조화하여 로딩 및 지원되는 검증을 수행할 수 있도록 하는 형식이다.

## 2. 내부 구조와 동작

```text
Boot command/env → Select FIT configuration → Check image/hash/signature → Load → Boot
```

- bootcmd, bootargs 및 load address는 서로 다른 의미를 가진다. environment 저장 위치, 기본값, redundancy 및 persistence는 platform configuration에 따른다.
- FIT는 여러 image와 configuration을 담을 수 있다. image hash와 signature 검증은 제공 기능과 신뢰 설정이 적절히 구성돼야 한다.
- kernel·FDT·ramdisk의 load range가 겹치거나 reserved area를 침범하면 개별 파일이 정상이어도 부팅에 실패할 수 있다.

## 3. 세 가지 이해 사례

1. bootargs의 root=만 틀리면 kernel은 시작하지만 root mount에서 실패할 수 있다.
2. 다른 board용 FDT를 선택하면 driver probe 또는 IRQ/clock 설정이 달라질 수 있다.
3. 검증되지 않은 environment 변경으로 image 선택 정책이 우회될 수 있어 secure boot 구성에서 환경의 신뢰성도 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

environment default/persistent 값, 선택 config, image revision/hash, memory layout, FDT 및 handoff log를 연결한다. 실제 flash env 변경은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** FIT에 hash가 들어 있으면 Secure Boot가 자동으로 완성되는가?

**답:** 아니다. 신뢰된 key와 검증 policy, 서명 확인 및 부팅 경로 전체가 필요하다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [29-secure-boot](29-secure-boot.md) · [90-uefi-acpi](90-uefi-acpi.md) · [93-firmware-update](93-firmware-update.md)

- <https://docs.u-boot.org/en/latest/usage/environment.html>
- <https://docs.u-boot.org/en/latest/usage/fit/index.html>

[전체 개념 목차](README.md)
