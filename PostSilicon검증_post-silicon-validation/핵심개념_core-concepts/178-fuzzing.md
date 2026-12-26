# 178. Fuzzing — 비정상·경계 입력 생성과 검증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

fuzzing은 다양한 입력과 상태 조합을 생성하여 parser, protocol handler, system call 등의 예상치 못한 오류를 찾는 방법이다. coverage-guided, mutation-based, generation-based 접근 등이 있다.

## 2. 내부 구조와 동작

```text
Seed corpus / input grammar → Generate or mutate → Run isolated target → Detect failure / coverage → Minimize repro
```

- 입력 형식과 validity constraint가 중요하다. 무작위 bytes만 사용하는 방식은 깊은 정상 상태에 도달하지 못할 수 있고 구조화 입력 생성이 도움이 된다.
- oracle은 crash, sanitizer report, hang/timeout, invariant violation 및 differential mismatch 등을 정의한다. 단순 비정상 입력 거부는 정상 동작일 수 있다.
- reproducible seed, minimized input, target version, timeout 및 환경 isolation을 보존한다. 실제 장치나 운영 시스템에 무제한 입력을 전송하지 않는다.

## 3. 세 가지 이해 사례

1. 길이 field가 buffer보다 큰 가상 protocol header에 대해 parser가 안전하게 오류를 반환해야 한다.
2. 0, maximum, maximum+1, wrap 가능한 값 등을 조합해 arithmetic 및 bounds 오류를 찾을 수 있다.
3. 동일 crash를 유발하는 큰 입력에서 일부 field를 제거해 최소 재현을 만들면 원인 분석이 쉬워진다.

## 4. 실무에서 보는 증거와 오류 판단

target boundary, input grammar/corpus, seed, coverage, sanitizer configuration, deduplication, minimized input 및 expected behavior를 기록한다.

## 5. 면접에서 설명하기

**질문:** fuzz test 중 프로그램이 비정상 입력을 거절하면 버그인가?

**답:** 아니다. 사양대로 거절하는 것은 정상일 수 있다. crash, unsafe side effect, hang 또는 잘못된 acceptance와 구분한다.

## 6. 관련 개념과 참고 자료

[103-ioctl-syscall-abi](103-ioctl-syscall-abi.md) · [106-kernel-sanitizers](106-kernel-sanitizers.md) · [171-test-oracle](171-test-oracle.md) · [175-fault-models](175-fault-models.md)

- <https://llvm.org/docs/LibFuzzer.html>
- <https://github.com/google/syzkaller>

[전체 개념 목차](README.md)
