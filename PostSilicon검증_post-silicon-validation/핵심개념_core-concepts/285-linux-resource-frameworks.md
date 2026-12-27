# 285. Linux Clock·Reset·Regulator·GenPD — SoC 자원 의존성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux의 clock, reset, regulator 및 generic power domain framework는 SoC 장치의 자원 제어와 dependency를 표현하고 관리하는 데 사용된다. 장치의 register를 접근할 수 있으려면 관련 clock/reset/power 조건이 충족되어야 한다.

## 2. 내부 구조와 동작

```text
Firmware/DT/ACPI resources → Provider drivers → Consumer requests → Enable domain/rail/clock/reset → Device I/O
```

- clock framework는 clock tree와 enable/rate 등을 관리하고 regulator framework는 지원 supply의 voltage/enable 조건 등을 관리한다. reset controller는 reset line 제어를 표현한다.
- generic power domain(genpd)과 runtime PM은 device dependency와 domain state 전환에 관련될 수 있다. callback 순서 및 provider readiness가 중요하다.
- resource의 공유 사용, reference/enable counting, parent dependency 및 failure unwind를 고려한다. 한 driver의 disable이 다른 consumer에 영향을 줄 수 있다.

## 3. 세 가지 이해 사례

1. peripheral driver의 probe가 defer되는 경우 clock/regulator provider가 아직 등록되지 않았을 수 있다.
2. runtime suspend 뒤 clock을 enable하지 않고 MMIO를 접근하면 이전과 같은 address라도 정상 응답하지 않을 수 있다.
3. 공유 regulator가 다른 device에 필요하면 한 device가 idle이라는 사실만으로 rail을 꺼서는 안 될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

DT binding/provider handle, clock rates/enables, reset state, supply/domain, runtime PM reference, probe/teardown order 및 first MMIO를 연결한다.

## 5. 면접에서 설명하기

**질문:** Clock gate를 켜면 해당 device가 바로 완전히 초기화되는가?

**답:** 아니다. power domain, reset release, register configuration 및 hardware readiness를 별도로 만족해야 한다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [96-driver-probe-defer](96-driver-probe-defer.md) · [107-runtime-pm](107-runtime-pm.md) · [108-dt-bindings-overlays](108-dt-bindings-overlays.md)

- <https://docs.kernel.org/driver-api/clk.html>
- <https://docs.kernel.org/driver-api/regulator.html>
- <https://docs.kernel.org/driver-api/reset.html>

[전체 개념 목차](README.md)
