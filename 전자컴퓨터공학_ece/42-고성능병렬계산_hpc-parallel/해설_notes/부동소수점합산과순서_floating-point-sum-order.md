# 부동소수점 합산의 순서와 오차 | Floating-Point Summation Order and Error

[고성능 병렬 계산](../README.md) · [English](#english)

센서의 보정 전·후 차이를 서버 여러 대에서 합산한다고 가정합니다. 같은 데이터라도 작업자 수를 바꾸면 결과가 달라질 수 있습니다. 우선 누락되거나 중복으로 들어온 샘플이 있는지 확인하고, 입력이 같다면 어디서 부분합을 만들고 어떤 순서로 결합했는지 봅니다. 이 글에서는 같은 값으로 순서만 바꿨을 때, 부분합 하나로 축약해 전달했을 때, 컴파일러가 덧셈과 뺄셈의 묶음을 바꿨을 때를 각각 살펴봅니다. [병렬 계산의 분할과 reduction](병렬계산의분할reduction통신비용_partition-reduction-and-communication.md)

## 큰 값에 1을 더했는데 값이 바뀌지 않는 이유

binary64는 유효 숫자를 53비트로 담습니다. 수가 커지고 지수부가 바뀌면 표현할 수 있는 수 사이 간격도 커집니다. `B = 2⁵⁴` 바로 위에 저장 가능한 수는 `B + 4`입니다. 따라서 가장 가까운 값으로 반올림하면 `B + 1`은 `B`가 됩니다. `−B`에서 0 쪽으로 한 칸 떨어진 수는 `−B + 2`입니다. `−B + 1`은 그 중간에 있으며, 가장 가까운 값이 둘일 때 마지막 유효 비트가 짝수가 되도록 고르는 방식에서는 `−B`가 선택됩니다. 실습에서 쓰는 반올림 방식입니다. [비트에서 수까지](../../04-c-cpp-python/해설_notes/비트에서수까지_numbers-and-quantization.md) · [Goldberg, ACM Computing Surveys 1991, Rounding Error와 Exactly Rounded Operations](https://docs.oracle.com/cd/E19422-01/819-3693/ncg_goldberg.html)

| 더하는 순서 | 중간값과 마지막 값 |
| --- | --- |
| `(B + 1) + (−B)` | 첫 덧셈이 `B`로 반올림되어 마지막에 0을 얻습니다. |
| `(B + (−B)) + 1` | 큰 두 값이 먼저 서로 지워져 0이 되고 마지막에 1을 얻습니다. |

실수로 계산한 합은 두 경우 모두 1입니다. 첫 번째의 오차는 마지막에 큰 수끼리 뺀 순간 새로 생긴 것이 아닙니다. 먼저 잃어버린 1이 큰 항의 상쇄(cancellation)로 드러났습니다. 입력의 크기 합 `Σ|x|`에 비해 `|Σx|`가 매우 작으면, 작은 절대 오차도 합에 비해 큰 비율을 차지할 수 있습니다. 합이 0일 때는 상대 오차의 분모가 0이므로 계측 단위의 절대 오차로 판단합니다. [Higham, The Accuracy of Floating Point Summation, 1993, §2의 상쇄 예와 §7](https://nhigham.com/wp-content/uploads/2023/10/high93s.pdf#page=5)

## 순차 합산, 트리 합산, 보상 합산

| 방법 | 값이 합쳐지는 방식 | 결과를 해석할 때 볼 점 |
| --- | --- | --- |
| 순차 합산 | 누적값에 다음 값을 더합니다. | 이미 큰 누적값에 작은 값이 잇따라 들어오면 반올림으로 사라질 수 있습니다. |
| 트리 합산(pairwise) | 이웃 항끼리 더한 뒤 같은 일을 반복합니다. 홀수이면 마지막 항은 다음 단계로 넘깁니다. | 두 항을 한 번에 처리하는 단계가 여러 곳에 생깁니다. 같은 큰 항과 작은 항이 먼저 짝지어지면 이 단계에서 값이 사라질 수 있습니다. |
| Kahan 합산 | 직전 덧셈에서 사라진 양을 다음 입력에 반영합니다. | 다음 입력이 너무 크면 보상값을 반영하는 과정에서도 반올림이 생길 수 있습니다. |
| Neumaier 합산 | 절댓값이 큰 항을 기준으로 직전 반올림의 잔차를 계산한 뒤 따로 모읍니다. | 계산 마지막에 보상값을 더합니다. 보상값을 모으는 과정과 마지막 덧셈도 부동소수점 연산입니다. |
| `math.fsum` | 중간 부분합 여러 개를 추적합니다. | 정확도를 높이는 표준 라이브러리 함수입니다. 플랫폼의 중간 정밀도와 반올림 방식에 따라 마지막 비트가 달라질 수 있습니다. |

항이 `N = 2ᵏ`개이면 트리 합산은 각 값이 `k`번의 덧셈을 거쳐 최종값에 반영됩니다. 순차 합산에서는 앞에서 계산한 값이 최대 `N − 1`번의 덧셈에 영향을 받습니다. Higham의 반올림 오차 분석에서는 트리 합산의 상계가 더 작아질 수 있지만, 개별 데이터에 항상 더 정확하다는 보장은 나오지 않습니다. 예를 들어 `[B, 1, −B, 1]`은 정확한 합이 2입니다. 순차 방식은 1을 내고, 이웃끼리 먼저 더하는 트리는 양쪽의 1을 모두 잃어 0을 냅니다. [Higham 1993, §3 식 (3.6), §7](https://nhigham.com/wp-content/uploads/2023/10/high93s.pdf#page=6) · [Goldberg, Theorem 8의 Kahan 합산](https://docs.oracle.com/cd/E19422-01/819-3693/ncg_goldberg.html) · [Python 3.13 `math.fsum`](https://docs.python.org/3.13/library/math.html#math.fsum)

아래는 [실습 코드](../../../예제_examples/공학기초_foundations/floating-sum-order/sum_order.py)의 Neumaier 합산 중 핵심입니다. `total = B`, 새 입력이 1이라면 `updated = B`이고, `(B − B) + 1`에서 덧셈 결과에 들어가지 못한 1을 되찾습니다. `−B`까지 더하고 나면 누적값은 0이고 보상값 1이 남습니다. CPython 3.13.14의 내장 `sum`에서 실수에 쓰는 구현에도 Neumaier 방식이 나옵니다. Python 문서에는 실수를 합산하는 구현이 3.12에서 바뀌었다고 적혀 있으므로 내장 `sum`을 단순 순차 반복의 대조군으로 쓰지 않습니다. [Neumaier 1974, 저자 공개본](https://arnold-neumaier.at/scan/01.pdf) · [CPython v3.13.14 `builtin_sum_impl`](https://github.com/python/cpython/blob/v3.13.14/Python/bltinmodule.c#L2684-L2726) · [Python 3.13 `sum` 변경 이력](https://docs.python.org/3.13/library/functions.html#sum)

```python
updated = total + value                        # 현재 누적값에 새 값을 더해 반올림된 결과를 얻습니다.
if abs(total) >= abs(value):                    # abs로 두 값의 절댓값을 비교합니다.
    correction += (total - updated) + value    # 누적값 쪽이 더 클 때의 잔차를 보상값에 모읍니다.
else:                                          # 새 입력 쪽이 더 큰 경우입니다.
    correction += (value - updated) + total    # 새 입력을 기준으로 구한 잔차를 보상값에 모읍니다.
total = updated                                # 다음 반복에 사용할 누적값을 저장합니다.
```

## 부분합을 한 숫자로 전달할 때

같은 입력 `[B, 1, −B, 1, 3, 0.125, −0.125, 2]`을 작업자별로 나눕니다. 각 묶음은 순차 합산하고, 부분합도 입력 순서대로 순차 합산합니다. 정확한 입력 합은 7입니다.

| 묶음당 항 수 | 남겨진 부분합 | 최종값 |
| ---: | --- | ---: |
| 1 | 각 원래 입력 | 6 |
| 2 | `[B, −B, 3.125, 1.875]` | 5 |
| 4 | `[1, 5]` | 6 |
| 8 | `[6]` | 6 |

항을 두 개씩 나눠 각 묶음에 `math.fsum`을 써도 `B + 1`은 결과 하나의 binary64에 담기지 않습니다. 결합하는 쪽도 `math.fsum`을 쓰면 이미 반올림한 부분합의 정확한 합인 5를 얻습니다. 처음부터 원래 입력 전체에 `math.fsum`을 적용하면 7입니다. 작업자에서 정확한 중간값을 유지해야 한다면 단일 실수 대신 보상 정보나 정확한 누산 상태를 함께 유지하는 결합 방식을 검증해야 합니다. [Python 3.13 `math.fsum`](https://docs.python.org/3.13/library/math.html#math.fsum) · [MPI 4.1 §6.9.1 Reduce의 평가 순서](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node130.htm)

## 검증 기준이 무엇을 합산하는지 구분합니다

`Fraction.from_float`를 쓰면 이미 메모리에 저장된 실수의 값을 정수의 비로 정확하게 읽습니다. `0.1`의 실수값은 `3602879701896397 / 36028797018963968`입니다. 이 값을 10,000번 더한 정확한 유리수합은 문자열 `"0.1"`을 정확히 `1/10`으로 해석한 합 1,000보다 약 `5.55×10⁻¹⁴`만큼 큽니다. 실습은 유리수 기준으로 알고리즘 자체의 오차를 계산하고, 소수 자료 입력에서 이미 생긴 차이는 별도로 표시합니다. 유리수합을 한 번 binary64로 변환한 표시값은 두 경우 모두 1,000이 될 수 있습니다. [Python 3.13 `Fraction.from_float`](https://docs.python.org/3.13/library/fractions.html#fractions.Fraction.from_float) · [Python 3.13 부동소수점 튜토리얼](https://docs.python.org/3.13/tutorial/floatingpoint.html)

| 입력 | 정확한 입력 합의 표시값 | 순차 | 이웃 트리 | Kahan | Neumaier | `math.fsum` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `B, 1, −B` | 1 | 0 | 0 | 0 | 1 | 1 |
| `B, −B, 1` | 1 | 1 | 1 | 1 | 1 | 1 |
| `0.25, 1.5, −2, 0.125`를 1,024번 반복 | −128 | −128 | −128 | −128 | −128 | −128 |
| `0.1`을 10,000번 반복 | 1,000 | 1,000.0000000001588 | 1,000 | 1,000 | 1,000 | 1,000 |

마지막 행에서 정확한 유리수합과의 절대 차이는 순차 방식이 약 `1.59×10⁻¹⁰`, 나머지 표시값 1,000이 약 `5.55×10⁻¹⁴`입니다. CPython 3.13.14에서 실행했습니다. 테스트는 모든 순열 6개, 짝수·홀수와 빈 입력, 부분합 결합, 이진수로 정확한 정상 입력과 십진수 입력을 포함합니다. [검사 코드](../../../예제_examples/공학기초_foundations/floating-sum-order/test_sum_order.py)

```bash
python -B sum_order.py  # 합산 순서와 묶음별 계산 결과를 출력합니다.
python -B -m unittest -v  # -m으로 검사 모듈을 실행하고 사례별 결과를 표시합니다.
```

## 컴파일 옵션에 따라 보상값이 바뀌는 경우

`(total - updated) + value`에서 `updated`를 수학적 실수의 `total + value`로 대체하면 식이 0으로 정리됩니다. 실제로는 첫 덧셈에 반올림이 있으므로 남은 값이 보상에 쓰입니다. GCC의 `-ffast-math`는 이 계산에 영향을 줄 수 있는 재결합 허용을 포함합니다. [GCC 16.2.0 Optimize Options의 `-ffast-math`와 `-fassociative-math`](https://gcc.gnu.org/onlinedocs/gcc-16.2.0/gcc/Optimize-Options.html#Optimization-Options)

같은 [C 코드](../../../예제_examples/공학기초_foundations/floating-sum-order/compensated_sum.c)로 `B, 1, −B`를 실행했습니다. Windows MSYS2 UCRT64의 GCC 16.2.0, `x86_64-w64-mingw32`에서 확인한 값입니다.

| 컴파일 옵션 | 일반 누적값 | 모아 둔 보상값 | 최종 합 |
| --- | ---: | ---: | ---: |
| `-O3 -fno-fast-math` | 0 | 1 | 1 |
| `-O3 -ffast-math` | 0 | 0 | 0 |
| `-O3 -ffast-math -fno-associative-math` | 0 | 1 | 1 |

실습 폴더에서 다음 PowerShell 명령으로 비교합니다. 출력 형식 `%a`는 값을 16진 유효 숫자와 2의 지수로 표시합니다.

```powershell
$build = Join-Path ([IO.Path]::GetTempPath()) ('floating-sum-' + [guid]::NewGuid())  # 임시 빌드 경로를 정합니다.
New-Item -ItemType Directory -Path $build | Out-Null  # 새 폴더를 만들고 객체 출력은 숨깁니다.
gcc -std=c17 -O3 -fno-fast-math compensated_sum.c -o "$build/strict.exe"  # 보상 계산의 괄호를 유지하는 비교 빌드입니다.
gcc -std=c17 -O3 -ffast-math compensated_sum.c -o "$build/reassoc.exe"  # 부동소수점 재결합을 허용하는 비교 빌드입니다.
gcc -std=c17 -O3 -ffast-math -fno-associative-math compensated_sum.c -o "$build/keep-order.exe"  # 재결합만 다시 막아 비교합니다.
$terms = @('18014398509481984', '1', '-18014398509481984')  # B, 1, −B를 문자열 인자로 준비합니다.
& "$build/strict.exe" @terms  # &로 실행 파일을 호출하고, @terms로 세 인자를 펼칩니다.
& "$build/reassoc.exe" @terms  # 같은 입력을 빠른 수학 설정의 빌드에 넘깁니다.
& "$build/keep-order.exe" @terms  # 재결합을 막았을 때의 보상값과 합을 봅니다.
```

세 번째 결과는 해당 빌드와 입력에서의 관측입니다. `-ffast-math`는 재결합 외에 유한값 가정 등 여러 설정을 바꾸므로, 옵션 하나를 끄는 것만으로 모든 연산의 반올림이나 예외 동작이 같아진다고 볼 수 없습니다. 실습은 유한한 입력과 오버플로가 없는 계산을 다룹니다.

## 실제 집계의 차이를 확인하는 순서

1. 입력 구간과 샘플 ID를 고정합니다. 행 수, 누락과 중복을 먼저 확인합니다. 그래야 계산 순서 차이와 입력 차이를 가를 수 있습니다.
2. 같은 입력에서 작업자 수나 배치 크기를 하나만 바꿉니다. 작업자별 시작·끝 인덱스, 부분합의 16진 표기, merge 순서, 자료형과 컴파일 옵션을 남깁니다.
3. 작은 표본에서는 저장된 입력의 정확한 유리수합을 구합니다. 입력이 정해진 소수 자료라면 원문 문자열이나 정해진 정수 단위의 합도 따로 구해 어느 단계의 오차인지 봅니다.
4. 판정 기준이 임계값에 가깝다거나 순합이 0에 가까우면 공학 단위의 절대 오차를 정합니다. 비트 단위 재현성이 요구되면 입력·결합 순서와 자료형, 부동소수점 모드를 고정하고 별도로 비교합니다. [MPI 4.1 §6.9.1의 명시적 평가 순서](https://www.mpi-forum.org/docs/mpi-4.1/mpi41-report/node130.htm)

실습은 집계 순서를 순차 코드로 따라가 정확도만 비교합니다. 처리량이나 실제 센서 데이터의 오차는 같은 입력과 설정을 고정해 별도로 측정할 항목입니다.

## English

Binary64 addition rounds intermediate results, so different reduction orders can expose different errors after cancellation. For `B = 2⁵⁴`, adding `B, 1, -B` in that order gives 0 in an explicit left fold, while adding the two large terms first gives 1. In the eight-value example, `fsum` returns 7 on the original inputs and 5 when it receives only the rounded sums of two-entry chunks.

The Python lab compares the methods with an exact rational sum of the already stored floats. That reference is separate from the sum of the original decimal strings. Six test cases passed in CPython 3.13.14. The C experiment on Windows GCC 16.2.0 returned 1 with ordinary floating-point optimization, 0 with `-ffast-math`, and 1 when reassociation alone was disabled again. Record the input range, data type, reduction order, and compiler options when diagnosing a numerical difference.
