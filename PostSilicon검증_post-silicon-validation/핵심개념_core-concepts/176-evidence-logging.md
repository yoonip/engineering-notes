# 176. Evidence Logging — 로그·해시·타임스탬프·재현성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

evidence는 어떤 조건에서 어떤 시험이 실행되었고 어떤 결과가 관측되었는지 독립적으로 검토하게 하는 기록이다. 보기 좋은 요약과 원본 raw data의 연결 및 provenance가 중요하다.

## 2. 내부 구조와 동작

```text
Execution manifest → Timestamped raw stdout/stderr/trace → Structured results → Artifact hashes → Report / review
```

- metadata에는 source/artifact revision, tool version, test ID, configuration, seed, DUT identity 및 environment가 포함될 수 있다. 필요 없는 개인정보·비밀은 제외한다.
- monotonic timestamp는 시간 간격 분석에, wall-clock timestamp는 실행 시점 식별에 활용한다. 여러 장비의 clock offset과 drift를 고려한다.
- raw log를 변경하지 않고 derived CSV/JSON/report의 parser version과 source reference를 기록한다. hash는 byte 동일성 확인에 유용하나 결과의 진실성 자체를 보장하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 result.json에 PASS만 있고 expected/actual, artifact hash가 없으면 독립 재현이 어렵다.
2. capture buffer의 일부가 누락됐다면 dropped record count와 capture scope를 남긴다.
3. 다른 시간 기준의 UART log와 host trace는 공통 marker를 이용해 가능한 범위에서 정렬하고 uncertainty를 표시한다.

## 4. 실무에서 보는 증거와 오류 판단

manifest, original log, parser revision, result schema, timestamps/units, checksum 및 missing records를 확인한다.

## 5. 면접에서 설명하기

**질문:** SHA-256으로 log를 저장하면 시험 결과가 자동으로 입증되는가?

**답:** 아니다. 파일 변경 여부 확인에 도움이 될 뿐 시험 조건·oracle·수집 과정의 적절성은 별도 확인해야 한다.

## 6. 관련 개념과 참고 자료

[64-validation-automation](64-validation-automation.md) · [94-reproducible-images](94-reproducible-images.md) · [105-kernel-tracing](105-kernel-tracing.md) · [174-first-failure](174-first-failure.md)

- <https://reproducible-builds.org/docs/>
- <https://docs.kernel.org/trace/ftrace.html>

[전체 개념 목차](README.md)
