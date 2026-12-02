# 가속기 양자화와 수치 검증 | Accelerator Quantization and Numerical Validation

[학습 목차](../README.md) · [병렬 컴퓨팅과 가속기](../기초와실무_core/10-병렬컴퓨팅과가속기_parallel-and-accelerators.md) · [성능과 AI 결과 검증](../07-성능과AI결과검증_performance-and-model-validation.md)

모델을 INT8로 실행하면 메모리에 저장하는 수와 연산기에 전달하는 수의 표현이 바뀝니다. 입력과 출력의 자료형이 같아도 스케일, 0을 나타내는 코드, 반올림 규칙이 다르면 정수 결과가 달라집니다. 검증할 때는 모델 파일부터 출력 버퍼까지 한 단계씩 읽으며 어느 지점에서 처음 어긋났는지 찾습니다.

## 정수 코드와 실숫값의 관계

선형 양자화에서 정수 코드 `q`가 나타내는 값은 `x ≈ s × (q − z)`입니다. `s`는 양의 스케일입니다. `z`(zero point)는 실수 0에 대응하는 정수 코드입니다. 예를 들어 `s=1/4`, `z=−3`이면 코드 −3은 실수 0이고 코드 1은 실수 1입니다. 코드의 차이가 1이면 복원한 값의 차이는 이 예에서 0.25입니다. 이 과정에서 원래의 실숫값 여러 개가 같은 정수에 대응할 수 있습니다. [ONNX DequantizeLinear](https://onnx.ai/onnx/operators/onnx__DequantizeLinear.html)

텐서 전체에 스케일 하나를 사용하는 방식과, 정한 축의 각 위치에 서로 다른 값을 두는 방식을 구분합니다. 예를 들어 LiteRT INT8 합성곱의 가중치는 출력 채널별 스케일을 두고 0 코드가 0이며, 부호 있는 가중치에 −127~127을 사용합니다. 이 규격의 활성값은 −128~127을 사용하고 0 코드가 0이 아닐 수 있습니다. 연산자마다 스케일 축의 번호와 바이어스 규칙을 확인합니다. [LiteRT INT8 양자화 규격, CONV_2D](https://developers.google.com/edge/litert/conversion/tensorflow/quantization/quantization_spec)

```mermaid
flowchart LR
  X["입력·가중치와 양자화 매개변수"] --> U["정수 코드 읽기와 zero point 빼기"]
  U --> A["곱·누산과 바이어스"]
  A --> Q["출력 스케일 적용"]
  Q --> R["반올림·zero point 더하기·포화"]
  R --> O["출력 코드와 바이너리 배치"]
  G["독립 기준 모델·작은 손계산 벡터"] -.-> U
  G -.-> A
  G -.-> O
```

## 곱과 누산을 어느 폭으로 계산하는가

입력 코드의 0 코드가 `z_x`, 가중치 코드의 0 코드가 `z_w`라면 한 출력 요소의 정수 누산은 `Σ(q_x − z_x) × (q_w − z_w) + b`입니다. 바이어스 `b`를 이 누산에 넣으려면 같은 스케일을 사용해야 합니다. 예를 들어 LiteRT INT8 합성곱의 정수 바이어스는 0 코드가 0이고 스케일은 입력 스케일과 해당 채널의 가중치 스케일을 곱한 값입니다. [LiteRT INT8 양자화 규격, Bias 제약](https://developers.google.com/edge/litert/conversion/tensorflow/quantization/quantization_spec)

곱하는 항이 `K`개이고 보정한 입력과 가중치의 최대 절댓값이 `A`, `W`라면 누산의 절댓값 보수적 상한은 `K × A × W + |b|`입니다. 부호가 다른 항이 우연히 상쇄되는 경우를 기대하지 않고 경계를 확인합니다. 다음 수치는 활성값이 비대칭 INT8, 가중치가 앞의 LiteRT 대칭 범위라는 가정입니다.

| 항목 | 계산 | 결과 |
| --- | --- | ---: |
| 가장 큰 보정 활성값 절댓값 | `127 − (−128)` | 255 |
| 가장 큰 곱의 절댓값 | `255 × 127` | 32,385 |
| 항 4,096개의 합 | `4,096 × 32,385` | 132,648,960 |
| 바이어스 절댓값이 백만 이하인 경우 | `132,648,960 + 1,000,000` | 133,648,960 |

이 가정의 값은 INT32의 양의 최대치(2,147,483,647) 안에 들어갑니다. 입력과 가중치 양쪽의 0 코드가 비대칭이라면 보정 후 곱이 최대 65,025까지 갈 수 있어 INT16에 맞지 않습니다. 타일별 부분합이나 제로포인트 보정합을 먼저 계산하는 경우에는 중간 상태의 범위도 따로 확인합니다. 출력 형이 INT32여도 내부의 좁은 누산기에서 먼저 범위를 넘을 수 있습니다. 예를 들어 ONNX의 MatMulInteger는 곱의 오버플로를 허용하지 않고 누산의 오버플로는 32비트에서만 허용한다고 명시합니다. 다른 연산에는 그 연산의 규칙을 적용합니다. [ONNX MatMulInteger](https://onnx.ai/onnx/operators/onnx__MatMulInteger.html)

## 반올림, 포화, 랩어라운드

이 글의 계산에서는 ONNX QuantizeLinear의 INT8 예처럼 `x / s`를 가장 가까운 정수로 반올림하고, 정확히 두 정수의 중간이면 짝수를 고릅니다. 그다음 `z`를 더하고 −128~127에 맞춰 포화시킵니다. 따라서 `s=1`, `z=1`에서 실수 0.5는 먼저 0으로 반올림되어 코드 1이 됩니다. `x / s + z`를 통째로 반올림하면 1.5가 2가 되어 결과가 달라집니다. 프레임워크 연산자 판본과 실제 컴파일러·가속기에서 쓰는 재양자화 규칙을 대조합니다. [ONNX QuantizeLinear 13](https://onnx.ai/onnx/operators/onnx__QuantizeLinear.html#quantizelinear-13) · [ONNX IR의 opset_import 설명](https://onnx.ai/onnx/repo-docs/IR.html#models)

| 범위를 벗어나는 정수 | INT8 포화 | 하위 8비트를 부호 있는 값으로 읽는 랩어라운드 |
| --- | ---: | ---: |
| 136 | 127 | −120 |
| −130 | −128 | 126 |

포화는 경계값에 붙입니다. 랩어라운드는 이 표에서 원래 정수의 하위 8비트를 읽으므로 부호가 바뀔 수 있습니다. 정수 폭을 줄이기 전의 값과 최종 8비트 값을 모두 남겨두면 어느 연산에서 정책이 달라졌는지 확인할 수 있습니다.

### 연습 · 작은 내적에서 INT8 출력까지

이 예제는 외부 가속기를 쓰지 않고 스케일을 유리수로 계산합니다. 따라서 반올림 경계가 부동소수점 근사로 조금 움직이는 상황을 피합니다. 특정 칩의 고정소수점 재양자화 명령을 그대로 모사하지는 않습니다. 제품에서 중간 곱셈·시프트·반올림을 별도로 정의한다면 그 절차의 기준 모델도 준비합니다. [Python Fraction의 짝수 반올림](https://docs.python.org/3/library/fractions.html#fractions.Fraction.__round__)

```python
from fractions import Fraction  # 스케일과 반올림 경계를 정확한 분수로 표현합니다.

def quantize_i8(real, scale, zero):  # 이 예제에서 정한 반올림·포화 규칙을 적용합니다.
    rounded = round(Fraction(real) / scale) + zero  # 분수로 나눈 결과를 반올림한 뒤 0 코드를 더합니다.
    return max(-128, min(127, rounded))  # 결과를 INT8 범위의 경계에 맞춥니다.

x = [-5, 3, 7]  # 활성값의 정수 코드입니다.
w = [4, -2, 1]  # 가중치의 정수 코드이며 0 코드는 0입니다.
x_zero = -3  # 활성값에서 실제 0에 해당하는 코드입니다.
dot = sum((a - x_zero) * b for a, b in zip(x, w, strict=True))  # 활성값 0 코드를 빼고 같은 위치끼리 곱합니다.
acc = dot + 3  # 정수 누산 단위로 표현한 바이어스 3을 더합니다.
value = acc * Fraction(1, 4) * Fraction(1, 2)  # 활성값과 가중치 스케일을 곱해 실제 단위로 바꿉니다.
out = quantize_i8(value, Fraction(1, 4), 1)  # 출력의 스케일은 1/4, 0 코드는 1입니다.

assert (dot, acc, value, out) == (-10, -7, Fraction(-7, 8), -3)  # 내적과 출력의 손계산을 대조합니다.
assert quantize_i8(Fraction(1, 2), 1, 1) == 1  # +0.5는 짝수 0으로 반올림한 뒤 1을 더합니다.
assert quantize_i8(Fraction(-1, 2), 1, 1) == 1  # -0.5도 짝수 0으로 반올림합니다.
assert quantize_i8(Fraction(3, 2), 1, 1) == 3  # +1.5는 짝수 2로 반올림한 뒤 1을 더합니다.
assert quantize_i8(Fraction(-3, 2), 1, 1) == -1  # -1.5는 짝수 -2로 반올림한 뒤 1을 더합니다.
assert quantize_i8(136, 1, 0) == 127  # 위쪽 포화 경계입니다.
assert quantize_i8(-130, 1, 0) == -128  # 아래쪽 포화 경계입니다.
print(dot, acc, value, out)  # 각 관측점의 값을 순서대로 출력합니다.
```

Python 3.10 이상에서 기대 출력은 `-10 -7 -7/8 -3`입니다. 손으로 풀면 보정 입력은 `[−2, 6, 10]`이고 곱은 −8, −12, 10입니다. 누산에 바이어스를 더하면 −7입니다. 실수 단위에서 −7/8에 해당하고, 출력 스케일로 나누면 −3.5입니다. −4가 짝수이므로 반올림한 뒤 출력의 0 코드 1을 더해 −3을 얻습니다.

## 어떤 층에서 처음 어긋났는지 기록하기

| 비교 지점 | 기대값을 독립적으로 만드는 방법 | 결과가 달라졌을 때 볼 것 |
| --- | --- | --- |
| 직렬화된 입력·가중치 | 모델 파일의 자료형·shape·양자화 축을 따로 읽고 작은 벡터를 손으로 디코딩합니다. | 부호 있는 바이트 해석, 다중 바이트의 엔디언, 채널 순서, 패딩과 묶음 배치 |
| 곱과 누산 | 넓은 정수 또는 Python 정수로 항별 곱과 순서에 맞는 합을 계산합니다. | 0 코드 보정, 바이어스의 단위, 부분합과 축의 폭 |
| 재양자화 | 0점·양끝·정확한 절반·경계를 넘긴 값을 연산 규약에 맞춰 계산합니다. | 곱·시프트의 순서, 반올림 시점, 포화와 랩어라운드 |
| 최종 층과 모델 출력 | 중간 층과 같은 입력으로 최종 출력도 저장하고 모델에서 허용한 기준을 적용합니다. | 층 병합, 비교 허용 오차, 성능 시험 중 실행 경로의 변경 |

예를 들어 이 예제의 출력 −3은 8비트 2의 보수 바이트로 `0xfd`입니다. INT8로는 −3이지만 UINT8처럼 읽으면 253입니다. 바이트가 같은데 숫자가 다른 경우에는 계산기보다 먼저 판독 코드의 자료형을 확인합니다. 장치의 내부 배치가 ONNX 직렬화와 같다고 가정하지 않고, 양쪽 자료형·shape·stride·byte order를 각각 기록합니다. 디버그 빌드가 층 병합을 해제했다면 실제 제품 빌드와 같은 계산 순서인지도 확인합니다. [ONNX 모델과 TensorProto 형식](https://onnx.ai/onnx/repo-docs/IR.html)

수치 일치는 동일 입력과 산술 규칙에 대한 판정입니다. 분류나 검출 성능은 정답 라벨이 있는 데이터셋에서 평가합니다. 처리량은 준비 시간, 배치 크기, 요청 수, 장치 연산과 호스트 왕복 시각을 정해 반복 측정합니다. 산술이 맞더라도 데이터 복사와 대기 때문에 처리량이 낮을 수 있습니다. 수치 점검용 덤프를 켠 상태라면 그 사실을 기록하고 성능용 설정과 구분합니다. [성능과 AI 결과 검증](../07-성능과AI결과검증_performance-and-model-validation.md)

## English summary

Quantization maps values to integer codes with a scale and zero point. A fixed rational-arithmetic example checks accumulator width, ties-to-even rounding, and saturation. Compare tensor metadata, decoded bytes, partial sums, and outputs before drawing conclusions about model quality or throughput.
