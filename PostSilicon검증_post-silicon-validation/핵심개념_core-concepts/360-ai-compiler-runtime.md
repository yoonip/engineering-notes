# 360. AI Compiler & Runtime — graph lowering·operator fusion·dispatch

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AI compiler는 model graph를 target accelerator가 실행할 수 있는 연산, tensor layout 및 instruction/command sequence로 변환하는 software 계층이다. runtime은 input/output allocation, dispatch, synchronization 및 execution lifecycle을 관리할 수 있다.

## 2. 내부 구조와 동작

```text
Model graph/operator IR → Graph optimization/fusion → Target lowering/codegen → Runtime allocates/submits → Accelerator executes → Compare output
```

- operator fusion, constant folding, layout transformation, quantization 및 tiling 등의 optimization은 성능과 memory traffic을 개선할 수 있지만 numerical semantics와 supported operator/shape를 유지해야 한다.
- fallback CPU execution은 target에서 지원하지 않는 operator 등을 처리할 수 있다. end-to-end 성능을 비교할 때 실제 execution placement를 기록한다.
- compiler-generated command/kernel, runtime API, driver/firmware ABI 및 device capability를 연결한다. intermediate tensor 비교는 compile/runtime 오류와 hardware compute 오류를 분리하는 데 도움을 준다.

## 3. 세 가지 이해 사례

1. convolution과 activation을 fusion하면 intermediate tensor write/read를 줄일 수 있다. rounding 또는 saturation의 순서가 reference와 일치하는지 확인한다.
2. 일부 operator가 CPU fallback으로 실행되면 inference가 정상이라도 target NPU utilization과 performance 요구를 충족하지 않을 수 있다.
3. 새 compiler version에서만 특정 shape mismatch가 발생하면 graph transform, layout, generated command 및 hardware reference를 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

model/operator revision, IR/lowering passes, precision/layout, target capability, generated binary/command, actual placement, intermediate/final reference, latency/power evidence를 기록한다.

## 5. 면접에서 설명하기

**질문:** AI compiler의 model 변환이 성공하면 silicon의 모든 연산이 정확한가?

**답:** 아니다. generated execution, runtime/device contract 및 독립 수치 비교를 통해 별도 검증해야 한다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [191-quantization](191-quantization.md) · [195-accelerator-reference](195-accelerator-reference.md) · [240-accelerator-runtime-queues](240-accelerator-runtime-queues.md)

- <https://mlir.llvm.org/>
- <https://onnx.ai/onnx/operators/>
- <https://tvm.apache.org/>

[전체 개념 목차](README.md)
