# 195. AI Accelerator Validation — 수치 reference·operator·end-to-end

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

가속기 검증은 operator 단위 기능, data movement, scheduling, numerical precision, performance 및 power를 요구사항에 맞춰 확인하는 활동이다. 모델의 최종 정확도와 개별 hardware operator의 정확성을 구분한다.

## 2. 내부 구조와 동작

```text
Input tensors + operator spec → Independent reference → DUT pipeline → Compare values/status → Profile and isolate
```

- operator-level test는 shape/dtype/layout, boundary, rounding, saturation, NaN 등의 구체적 조건을 검증한다. end-to-end inference는 여러 operator와 runtime의 상호작용을 본다.
- reference는 동일 input과 명시된 arithmetic policy로 expected 결과를 만든다. bit-exact 요구와 tolerance 기반 요구를 구분한다. nondeterministic reduction은 허용 범위를 정의한다.
- data path test는 address, length, descriptor, cache/ordering 및 output layout을 확인한다. compute mismatch가 실제 MAC 오류인지 잘못된 input 또는 memory transport인지 분리한다.

## 3. 세 가지 이해 사례

1. 2×2 integer matrix 연산처럼 손으로 계산 가능한 작은 input은 golden reference를 검토하기 쉽다.
2. 특정 channel의 출력만 틀리면 per-channel quantization scale, tensor stride 및 해당 compute lane을 각각 가설로 둔다.
3. end-to-end accuracy가 비슷해도 드문 input에서 operator mismatch가 발생할 수 있어 operator coverage를 별도로 관리한다.

## 4. 실무에서 보는 증거와 오류 판단

model/operator version, input hashes, precision/rounding, reference implementation, exact/tolerance criteria, first bad coordinate, workload and performance metrics를 연결한다.

## 5. 면접에서 설명하기

**질문:** 모델 inference 결과의 top-1 label이 맞으면 가속기 기능 검증이 끝나는가?

**답:** 아니다. intermediate tensor, 다양한 입력·shape·precision, data integrity 및 성능·전력 요구가 별도로 존재한다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [171-test-oracle](171-test-oracle.md) · [179-differential-metamorphic](179-differential-metamorphic.md) · [191-quantization](191-quantization.md) · [193-tensor-layout](193-tensor-layout.md)

- <https://onnx.ai/onnx/operators/>
- <https://mlcommons.org/benchmarks/>

[전체 개념 목차](README.md)
