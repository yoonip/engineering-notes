# BER의 단측 신뢰상한: 통계 명세와 수치 안정성

[실행 코드](../src/ber.rs) · [테스트](../tests/ber.rs) · [독립 기준](../tools/reference.py)

## 1. 시험의 질문

BER의 관측 비율은 오류 비트 수 k를 관측 비트 수 n으로 나눈 값입니다. 실제 비트 오류 확률 p와 관측 비율 k/n을 구분합니다. 오류가 0개라는 관측은 실제 확률이 정확히 0이라는 증거가 아닙니다. 독립적인 Bernoulli trial과 일정한 p라는 가정 아래 k에 대한 이항분포의 누적확률로 신뢰상한을 구할 수 있습니다.

참고: [NIST EXACT BINOMIAL](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm), [Keysight BER 설명](https://www.keysight.com/blogs/en/tech/2019/03/10/ber-is-it-bit-error-rate-or-bit-error-ratio). 실제 측정의 bit count, pattern lock, FEC 전후 위치 및 카운터 신뢰성은 별도 검토가 필요합니다.

## 2. 오류가 0개인 경우

```text
P(X=0 | p,n) = (1-p)^n
(1-p_upper)^n = alpha
p_upper = 1 - alpha^(1/n)
```

95% 단측 신뢰상한에서 alpha=0.05입니다. n이 매우 크면 두 거의 같은 수를 빼는 직접 계산에서 정밀도를 잃을 수 있습니다. Rust 구현은 다음 식을 사용합니다.

```rust
return Ok(-(alpha.ln() / (n as f64)).exp_m1());
```

ln은 자연로그이고 exp_m1은 exp(x)-1을 작은 x에서도 정확하게 계산하도록 제공되는 API입니다. 수학적으로 같은 식을 수치적으로 안정하게 평가합니다. n이 3×10^12이고 오류가 없으면 상한은 약 9.98577425×10^-13입니다. 이항모형 하에서 단측 구간의 반복 표본 coverage에 관한 해석이지 실제 p가 구간 안에 있을 확률을 95%라고 단정하는 Bayesian posterior 해석이 아닙니다.

## 3. 오류가 1개 이상인 경우

```text
F(p) = P_p(X<=k)
     = sum(i=0..k) C(n,i) * p^i * (1-p)^(n-i)
Find p_upper satisfying F(p_upper) = alpha
```

이론상 exact-binomial (Clopper-Pearson) 단측 상한이며 k=n이면 상한은 1입니다. 구현의 f64 계산은 수치 근사입니다. factorial이나 큰 이항계수를 직접 f64로 만들지 않고 로그확률을 갱신합니다.

```text
log P(X=0) = n * log(1-p)
log P(X=i) = log P(X=i-1)
           + log(n-i+1) - log(i)
           + log(p) - log(1-p)
```

log_add는 두 확률의 합을 로그공간에서 계산하며 작은 항의 underflow와 cancellation을 완화합니다. p가 커지면 F(p)는 감소하므로 bisection으로 근을 찾습니다. 100회 또는 f64에서 중간값이 양 끝 중 하나와 같아질 때 종료합니다.

Python 독립 기준은 math.comb의 정수 조합과 65자리 Decimal context의 확률항을 직접 합산하며 Rust의 로그 점화식을 복제하지 않습니다. 수학적 exact 방식과 부동소수점 구현의 근사 결과를 구분합니다. 11개 입력에서 상대 오차 3e-12 이하를 확인했지만 전체 입력 공간의 수치 오차를 엄밀히 증명하지는 않았습니다.

## 4. 실제 실행 예시

target=1e-12, alpha=0.05일 때:

| bits | errors | 상한 (관측 출력 반올림) | 판정 |
|---:|---:|---:|---|
| 10^12 | 0 | 2.99573227e-12 | INSUFFICIENT |
| 3×10^12 | 0 | 9.98577425e-13 | PASS |
| 10^13 | 1 | 4.74386452e-13 | PASS |
| 10^13 | 5 | 1.05130349e-12 | INSUFFICIENT |

판정 정책은 관측 비율이 target보다 크면 FAIL, 그렇지 않고 수치 신뢰상한이 target보다 충분히 작으면 PASS, 나머지는 INSUFFICIENT입니다. FAIL은 이 실습의 acceptance policy이며 실제 확률이 target 이상이라는 통계적 기각 검정을 수행한 뜻이 아닙니다. 유한 정밀도 경계의 우연한 PASS를 줄이기 위해 상한 비교에 1e-10 상대 여유를 둡니다. 이것은 interval arithmetic이나 엄밀한 수치오차 경계가 아닙니다.

lock이 유지되지 않은 측정은 UNLOCK으로 분리하며 비율과 상한을 보고하지 않습니다. n=0이면 노출 불충분입니다. 허용 범위는 n≤2^53-1, 1e-9≤alpha≤0.5, 0<target<1입니다. k>256이고 k<n이면 상한 계산을 생략합니다. 이 경우 관측 비율이 target 이하여도 상한 없이 PASS하지 않습니다.

## 5. 실제 SerDes 업무 적용

측정된 비트 수를 실제 오류 카운터와 같은 구간에서 수집하고 lock 유지, counter wrap/saturation, FEC 전후, lane 및 pattern, CDR/EQ 설정, 온도, 전압 및 시간 조건을 기록해야 합니다. Burst error, correlated error, 시간에 따라 변하는 BER이면 독립 이항모형의 coverage가 보장되지 않습니다. 합성 입력이나 파일 비교의 bit mismatch는 실물 링크의 측정값이 아닙니다.
