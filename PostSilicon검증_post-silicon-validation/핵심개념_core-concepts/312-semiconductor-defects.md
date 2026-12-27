# 312. Fabrication Defect & Process Variation — 제조 결함과 설계 문제 구분

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

반도체 제조 과정은 wafer 위에 transistor 및 interconnect 구조를 형성한다. random defect, systematic defect, process variation 및 design bug는 서로 다른 원인 범주이며 기능 시험에서 비슷한 failure로 나타날 수 있다.

## 2. 내부 구조와 동작

```text
Wafer processing → Device/interconnect formation → Wafer test/binning → Package/system test → Failure correlation
```

- particle/contamination, open/short, lithography/process deviations 등의 제조 관련 문제가 기능·parametric failure에 기여할 수 있다. 실제 mechanism은 physical evidence로 확인한다.
- process variation은 동일 설계의 transistor 및 interconnect parameter가 달라지는 현상이다. specification을 충족하는 정상 분포와 결함을 구분한다.
- systematic design defect는 제조상 정상인 많은 die에서도 동일 조건의 기능 오류로 나타날 수 있다. test station/fixture systematic error도 별도 가능성이다.

## 3. 세 가지 이해 사례

1. 여러 lot의 같은 revision에서 동일 transaction sequence 실패가 나타나면 design/software 가설을 검토한다. 제조 결함이 아님을 자동 확정하지 않는다.
2. 특정 wafer 영역에서 parametric fail이 몰리면 wafer map과 process/measurement correlation이 원인 분석의 단서가 된다.
3. 한 DUT의 single-bit error만으로 particle 위치나 제조 단계의 원인을 특정할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

lot/wafer/die/revision, test conditions/bin, spatial pattern, process monitors, known-good comparisons 및 physical analysis 근거를 구분한다.

## 5. 면접에서 설명하기

**질문:** 모든 silicon failure는 wafer 제조 결함 때문인가?

**답:** 아니다. design, firmware, packaging, board, measurement 및 workload와 같은 다양한 계층의 원인이 가능하다.

## 6. 관련 개념과 참고 자료

[41-pvt](41-pvt.md) · [49-dft](49-dft.md) · [66-osat-yield](66-osat-yield.md) · [301-asic-lifecycle](301-asic-lifecycle.md)

- <https://www.semi.org/en/standards>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
