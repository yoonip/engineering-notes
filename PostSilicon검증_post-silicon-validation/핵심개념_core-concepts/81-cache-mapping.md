# 81. Cache Mapping — line·set·way·replacement

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CPU cache는 메모리 block을 line 단위로 보관한다. address를 tag, set index, line offset 등으로 해석하며 associativity와 replacement policy가 miss 패턴에 영향을 준다.

## 2. 내부 구조와 동작

```text
Address → Set index + tag + line offset → Way/tag match → Hit or refill
```

- direct-mapped cache는 set당 1 way, set-associative cache는 여러 way를 갖는다. fully associative 구조에서는 주소가 특정 한 set으로 제한되지 않는 모델로 이해할 수 있다.
- capacity miss, compulsory miss, conflict miss를 구분한다. replacement 및 write-back policy는 실제 implementation에 따라 달라진다.
- cache line은 coherence와 데이터 이동의 중요한 단위다. 실제 cache geometry, VIPT/PIPT 및 alias 조건을 target에서 확인해야 한다.

## 3. 세 가지 이해 사례

1. 32 KiB, 64-byte line, 4-way cache라면 단순 set 수는 32768/(64×4)=128이다. offset 6 bit와 index 7 bit로 설명 가능하다(단순 power-of-two mapping).
2. 여러 배열이 같은 set에 집중되면 전체 working set이 cache 크기보다 작아도 conflict miss가 늘 수 있다.
3. line 경계에 걸친 buffer는 두 line에 걸친 cache maintenance 및 전송 영향을 고려해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

cache size, line size, associativity, working set, access stride, alignment와 PMU miss 지표를 연결한다.

## 5. 면접에서 설명하기

**질문:** L1 cache가 32 KiB면 32 KiB 데이터는 언제나 모두 hit하는가?

**답:** 아니다. instruction/data 구분, replacement, set conflict, 다른 실행 및 mapping 조건이 영향을 준다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [82-coherence-protocols](82-coherence-protocols.md) · [84-cache-maintenance](84-cache-maintenance.md) · [87-pmu](87-pmu.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/core-api/cachetlb.html>

[전체 개념 목차](README.md)
