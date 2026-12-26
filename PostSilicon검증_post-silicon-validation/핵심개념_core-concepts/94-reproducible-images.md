# 94. Reproducible Build & Artifact Provenance — 빌드 재현성과 출처

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

재현 가능한 빌드는 동일 source와 명시된 build 환경에서 동일한 산출물을 다시 생성할 수 있게 하는 접근이다. provenance는 어떤 입력·도구·절차로 artifact가 만들어졌는지 추적하는 기록이다.

## 2. 내부 구조와 동작

```text
Commit + locked inputs + toolchain/config → Deterministic build → Artifact hashes + manifest → Verify
```

- timestamp, locale, absolute path, archive ordering, generated IDs 및 dependency version은 binary 차이를 만들 수 있다. SOURCE_DATE_EPOCH 등 지원 기능을 사용할 수 있다.
- bit-for-bit 재현성과 기능적으로 동등한 build는 다른 수준의 보장이다. hash 일치는 동일 byte열 확인에 유용하지만 source 신뢰성과 기능 정확성을 자동 증명하지 않는다.
- SBOM은 component inventory, build provenance는 생성 과정, signature는 서명자와 artifact의 관계를 다룬다. 세 가지는 서로 보완적이다.

## 3. 세 가지 이해 사례

1. 같은 git commit의 두 firmware hash가 다르면 linker build ID, timestamp, toolchain 및 input file을 비교한다.
2. 의존 package가 floating version이면 같은 source에서 다른 binary가 만들어질 수 있다.
3. 실행 log에 image hash가 없으면 어떤 검토본을 실제로 실행했는지 추적하기 어려워진다.

## 4. 실무에서 보는 증거와 오류 판단

source revision, compiler/version, config hash, input/output manifest, build command, environment 및 artifact identity를 고정한다.

## 5. 면접에서 설명하기

**질문:** SHA-256이 같으면 해당 firmware가 반드시 안전한가?

**답:** 아니다. 동일 bytes를 확인할 수 있지만 기준 artifact의 신뢰성과 기능·보안 검증은 별도다.

## 6. 관련 개념과 참고 자료

[23-build-system](23-build-system.md) · [25-yocto-buildroot](25-yocto-buildroot.md) · [93-firmware-update](93-firmware-update.md) · [176-evidence-logging](176-evidence-logging.md)

- <https://reproducible-builds.org/docs/>
- <https://slsa.dev/>

[전체 개념 목차](README.md)
