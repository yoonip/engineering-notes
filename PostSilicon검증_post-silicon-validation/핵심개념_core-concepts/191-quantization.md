# 191. Quantization — INT8·scale·zero point·정확도

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

quantization은 높은 precision의 값 또는 분포를 더 낮은 precision의 representation으로 변환하는 방법이다. AI accelerator에서는 memory traffic과 연산 비용을 줄이는 대신 표현 범위와 rounding error의 영향을 관리한다.

## 2. 내부 구조와 동작

```text
Real value x → Scale / zero-point / round / clamp → Quantized q → Integer MAC → Dequantize/rescale
```

- 대표적인 affine quantization은 q=clamp(round(x/s)+z), x≈s(q−z)로 설명할 수 있다. scale s>0, zero point z, integer range 및 rounding mode를 명시한다.
- symmetric/asymmetric, per-tensor/per-channel quantization은 scale/zero point의 적용 범위와 representation이 다르다. weight와 activation의 정책도 다를 수 있다.
- INT8 multiplication 뒤 넓은 accumulator를 사용하고 output quantization 시 scale 변환 및 saturation을 적용할 수 있다. overflow와 wrap을 방지하는 계약을 확인한다.

## 3. 세 가지 이해 사례

1. s=0.1, z=0, signed INT8이고 x=0.34라면 nearest rounding 가정에서 q=3, 복원값 0.3이다.
2. s=0.1, z=0에서 x=20은 q=200을 필요로 하지만 signed INT8 range를 넘으므로 saturation을 사용하는 정책에서는 127로 제한된다.
3. per-channel scale을 잘못된 channel index에 적용하면 data 전송이 정확해도 inference 결과가 틀릴 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

quantization scheme, scale/zero point, rounding/saturation, accumulator width, tensor axis, calibration data 및 operator-level reference를 비교한다.

## 5. 면접에서 설명하기

**질문:** INT8 결과가 FP32와 다르면 무조건 hardware bug인가?

**답:** 아니다. 허용된 quantization 및 rounding 차이와 규격상 기대 결과를 벗어난 오류를 분리해야 한다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [190-npu-systolic](190-npu-systolic.md) · [192-floating-point](192-floating-point.md) · [195-accelerator-reference](195-accelerator-reference.md)

- <https://onnx.ai/onnx/operators/onnx__QuantizeLinear.html>
- <https://onnx.ai/onnx/operators/>

[전체 개념 목차](README.md)
