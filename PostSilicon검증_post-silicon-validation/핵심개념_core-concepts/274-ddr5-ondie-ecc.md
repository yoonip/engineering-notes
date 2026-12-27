# 274. On-Die ECC vs System ECC — 보호 경계의 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

일부 DRAM generation은 die 내부 memory array의 오류를 처리하는 on-die ECC를 제공한다. memory controller 및 system-level ECC는 host에서 관측되는 data path의 오류를 검출·정정하는 별도 protection mechanism이다.

## 2. 내부 구조와 동작

```text
DRAM internal array + on-die protection → DRAM I/O channel → Memory controller/system ECC → CPU data
```

- on-die ECC는 내부 array의 codeword와 decoder를 대상으로 할 수 있고 external data bus, controller 및 host cache까지 자동 보호하는 기능은 아니다.
- system ECC의 codeword 구성, data/check bit placement 및 device-level failure 대응 범위는 DIMM/controller architecture에 따른다. ECC DIMM 여부와 memory generation을 구분한다.
- 내부 correction이 외부에서 모두 관측되지는 않을 수 있다. DDR5 ECS 등 지원 기능과 platform reporting을 별도 확인한다.

## 3. 세 가지 이해 사례

1. DRAM 내부 single-bit correction이 성공해도 channel의 전송 오류를 system이 검출할 별도 mechanism이 필요할 수 있다.
2. on-die ECC가 존재한다는 이유만으로 non-ECC host memory configuration을 system ECC memory라고 표시하면 안 된다.
3. host CE count가 0인 상태에서도 die 내부 correction이나 외부로 보고되지 않는 failure 가능성이 남을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

memory generation, on-die ECC support, host/controller ECC mode, codeword/protection boundary, internal/external counters 및 reporting support를 명시한다.

## 5. 면접에서 설명하기

**질문:** DDR5의 on-die ECC가 일반적인 ECC DIMM을 완전히 대체하는가?

**답:** 아니다. 보호 대상과 오류 보고 및 system data-path coverage가 다르다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [119-secded](119-secded.md) · [238-ecc-scrubbing](238-ecc-scrubbing.md) · [272-dram-address-mapping](272-dram-address-mapping.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.kernel.org/edac/scrub.html>

[전체 개념 목차](README.md)
