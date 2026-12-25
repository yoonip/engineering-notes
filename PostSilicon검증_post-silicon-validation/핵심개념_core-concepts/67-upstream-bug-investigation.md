# 67. Upstream Bug Investigation — 공식 소스 결함 분석과 보고

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

upstream은 downstream 제품이 의존하는 원본 프로젝트 또는 유지보수 흐름을 뜻한다. 결함 분석은 사양과 실제 동작의 차이를 최소 재현으로 입증하고 maintainer가 독립적으로 검토할 수 있는 자료를 만드는 과정이다.

## 2. 구조와 흐름

```text
Observed mismatch → Minimize reproducer → Compare spec/version → Form hypotheses → Isolate cause → Report/patch → Regression
```

- 버그 보고에는 영향받는 정확한 version/commit, 환경, expected/actual behavior, 재현 조건 및 관련 log가 필요하다. 문제의 존재, 원인 가설, 확정된 원인과 수정 여부를 별개로 표시한다.
- minimal reproducible example은 불필요한 의존성과 상태를 제거하면서 failure를 유지한다. boundary condition, protocol contract 및 정상 reference와 비교한다.
- patch는 원인에 직접 대응하는 최소 변경과 regression test를 포함하도록 검토한다. maintainer의 회신이나 기존 문서 부재가 곧 공식 bug 인정·최초 발견·merge 완료를 의미하지는 않는다.

## 3. 이해를 돕는 사례

1. AXI handshake에서 가상 source가 stall 상태의 payload를 변경한다면 규격 조건, 해당 waveform 및 재현 code를 제시하고 단순 증상과 원인을 구분한다.
2. 특정 compiler version에서만 잘못된 동작이 발생할 때 먼저 source의 undefined behavior와 target 설정을 제거하거나 확인한다.
3. 같은 issue가 최신 revision에서 재현되지 않는다면 fix 여부를 commit 또는 변경 이력으로 확인하고, 단순 비재현만으로 특정 patch를 원인이라고 단정하지 않는다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- reference specification, version, minimal input, observed/expected trace, failure scope, regression, 개인정보·비밀 제거 및 프로젝트 reporting policy를 확인한다.
- 공식 project에 전송·issue 등록·patch 제출·회신 수신은 실제로 수행된 경우에만 기록한다. 이 문서는 신규 제보를 전송하지 않는다.

## 5. 스스로 설명하기

**질문:** 공식 파일에서 이상 동작을 발견하면 즉시 upstream 버그로 결론 내릴 수 있는가?

**답:** 아니다. 사양 해석, 사용 조건, 도구·환경·test oracle을 검토하고 독립적으로 재현 가능한 증거를 마련한 뒤 원인을 분리해야 한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [43-debug-jtag](43-debug-jtag.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [61-validation-framework](61-validation-framework.md)

- [Linux kernel reporting issues](https://docs.kernel.org/admin-guide/reporting-issues.html)
- [Linux submitting patches](https://docs.kernel.org/process/submitting-patches.html)
- [GCC bug reporting](https://gcc.gnu.org/bugs/)

[전체 개념 목차](README.md)
