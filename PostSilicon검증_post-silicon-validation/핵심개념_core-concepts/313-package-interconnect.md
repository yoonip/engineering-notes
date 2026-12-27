# 313. Packaging & Interconnect — wire bond·flip-chip·BGA·interposer

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

반도체 package는 die를 보호하고 외부 전기·열·기계 연결을 제공한다. wire bond, flip-chip, BGA, interposer 및 advanced packaging은 die와 substrate/board 간 연결 방법과 구조를 설명하는 서로 다른 개념이다.

## 2. 내부 구조와 동작

```text
Die pads/bumps → Package interconnect/substrate → External balls/pins → PCB → System
```

- wire bond와 flip-chip은 die connection 구조, parasitic 및 assembly 조건이 다르다. BGA는 package 외부 ball 배열의 형태이며 내부 die 연결 방식과 동일 분류가 아니다.
- 2.5D/interposer 및 3D stacking은 여러 die의 높은 연결 밀도와 짧은 interconnect를 지원할 수 있지만 power delivery, thermal coupling, test access 및 assembly yield가 중요하다.
- package parasitic과 board routing은 high-speed SI/PI에 영향을 준다. mechanical stress 및 solder connection reliability도 시스템 failure에 관련될 수 있다.

## 3. 세 가지 이해 사례

1. 특정 ball의 접촉/연결 불량은 SoC 내부 IP 기능 자체가 정상이어도 외부 link 실패를 만들 수 있다.
2. HBM stack이 있는 package에서는 compute die와 memory stack 사이 thermal/power interaction을 별도로 분석해야 할 수 있다.
3. 온도 변화 후 간헐적인 connection 오류가 나타나면 package/board interface와 fixture를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

package type/revision, pin/ball map, substrate/interconnect, board/fixture, thermal/mechanical history, electrical failure signature 및 FA evidence를 기록한다.

## 5. 면접에서 설명하기

**질문:** BGA이면 반드시 flip-chip package인가?

**답:** 아니다. BGA는 외부 연결 형식이며 내부 die attachment/interconnect는 별도 구조다.

## 6. 관련 개념과 참고 자료

[69-soc-chiplet](69-soc-chiplet.md) · [117-lpddr-hbm](117-lpddr-hbm.md) · [157-thermal-characterization](157-thermal-characterization.md) · [231-ucie-die-to-die](231-ucie-die-to-die.md)

- <https://www.jedec.org/standards-documents>
- <https://www.semi.org/en/standards>

[전체 개념 목차](README.md)
