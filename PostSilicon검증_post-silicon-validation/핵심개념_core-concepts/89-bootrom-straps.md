# 89. BootROM & Boot Straps — 최초 부팅 소스 선택

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

BootROM은 reset 이후 처음 실행되는 고정 또는 보호된 firmware 단계로, SoC별 boot source 선택과 초기 image 탐색·검증·loading 등을 수행할 수 있다. boot strap은 reset 시 샘플링되는 pin 또는 설정을 통해 boot mode를 결정하는 방식이다.

## 2. 내부 구조와 동작

```text
Reset → Sample straps/config → Select medium → Read image header → Verify/load next stage
```

- strap sampling 시점과 latched 값, pin pull-up/down, eFuse/OTP override 정책은 칩마다 다르다. 부팅 도중 pin을 바꾼다고 이미 latched mode가 바뀌지 않을 수 있다.
- BootROM은 제한된 SRAM과 초기 clock 환경에서 동작할 수 있다. 저장장치 접근, image header, load address, entry address 및 인증 정책을 구분한다.
- fallback boot와 recovery mode는 지원되는 source 순서 및 오류 조건에 따라 달라진다. 모든 실패에서 UART 출력이 제공되는 것은 아니다.

## 3. 세 가지 이해 사례

1. 부트 모드가 잘못 선택되면 유효한 SD 이미지가 있어도 QSPI만 탐색할 수 있다.
2. image magic 또는 checksum/signature가 일치하지 않으면 후속 stage에 제어를 넘기지 않을 수 있다.
3. cold reset과 warm reset에서 strap 재샘플링 정책이 다르면 동일 pin 설정에서도 부팅 결과가 달라질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

TRM의 boot mode table, reset 종류, image format, 최초 PC와 status register, 저장장치 응답으로 가설을 분리한다. 실제 OTP 변경을 예시로 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** BootROM을 수정하면 부팅 문제가 해결되는가?

**답:** 보통 BootROM은 칩에 내장된 고정 코드이며 일반적인 소프트웨어 업데이트 대상이 아니다. 후속 firmware, 설정, 지원 errata workaround를 구분한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [17-clock-reset](17-clock-reset.md) · [29-secure-boot](29-secure-boot.md) · [93-firmware-update](93-firmware-update.md)

- <https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM>
- <https://docs.u-boot.org/>

[전체 개념 목차](README.md)
