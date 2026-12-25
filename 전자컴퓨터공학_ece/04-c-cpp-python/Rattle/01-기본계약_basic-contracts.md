# 01–05. 정수 연산과 사전·사후 조건

[전체 목차](README.md) · [실행 소스](src/main.rt) · [검증 기록](VALIDATION.md)

## 01. 정수의 안전한 확장 변환

u8은 0~255를 나타내고 u16은 0~65535를 나타냅니다. as 변환 결과가 원래 자연수와 같다는 ensures 계약을 적습니다. 좁은 레지스터 필드를 넓은 분석용 정수에 담을 때 값이 유지되어야 합니다.

```rust
#[total]
pub fn widen(x: u8) -> u16
    ensures { result ≡ x }
{
    x as u16
}
```

예제 입력과 기대값:

- widen(255) == 255 (실행 확인)
- widen(0) == 0 (계약에서 도출되는 추가 연습값; 이 값의 별도 실행 기록 없음)

## 02. 증가 연산과 오버플로 사전 조건

u8의 최댓값은 255입니다. requires는 호출자가 x가 255보다 작음을 증명해야 한다는 뜻이고, ensures는 반환값이 수학적 x+1과 같다는 뜻입니다. 255를 전달하는 것은 이 계약의 적용 대상이 아닙니다. 고정폭 카운터의 포화·순환 정책을 별도로 설계할 필요가 있습니다.

```rust
#[total]
pub fn increment(x: u8) -> u8
    requires { x < 255 }
    ensures { result ≡ x + 1 }
{
    x + 1
}
```

예제 입력과 기대값:

- increment(0) == 1
- increment(254) == 255

## 03. 버퍼 범위와 끝 주소 증명

offset과 size는 바이트 단위 시작 위치와 길이, capacity는 허용 용량입니다. 계약에서 사용하는 +는 수학적 자연수의 합입니다. offset+size가 capacity+1 미만이면 u32에 표현할 수 있고 결과도 용량 이하입니다. DMA 또는 바이너리 파서의 범위 조건을 모델링할 수 있지만 실제 주소 매핑·정렬·캐시 일관성은 별도입니다.

```rust
#[total]
pub fn bounded_end(offset: u32, size: u32, capacity: u32) -> u32
    requires { offset + size < capacity + 1 }
    ensures { result ≡ offset + size }
    ensures { result < capacity + 1 }
{
    offset + size
}
```

예제 입력과 기대값:

- bounded_end(4, 12, 16) == 16
- bounded_end(0, 0, 0) == 0
- bounded_end(4294967294, 1, 4294967295) == 4294967295

## 04. 언더플로 없는 뺄셈

b가 a보다 크지 않을 때만 뺄셈을 허용합니다. result+b≡a는 잔여량의 의미를 표현합니다. 남은 버퍼 크기나 전송 크기의 감소를 계산할 때 유용합니다.

```rust
#[total]
pub fn subtract(a: u32, b: u32) -> u32
    requires { b < a + 1 }
    ensures { result + b ≡ a }
{
    a - b
}
```

예제 입력과 기대값:

- subtract(5, 5) == 0
- subtract(4294967295, 1) == 4294967294

## 05. 두 배 연산의 입력 제한

u8에서 x+x는 x가 128 미만일 때만 항상 표현 가능합니다. 고정 폭의 데이터 크기를 두 배로 늘리는 연산에서 범위를 먼저 설계하는 방법입니다.

```rust
#[total]
pub fn double_small(x: u8) -> u8
    requires { x < 128 }
    ensures { result ≡ x + x }
{
    x + x
}
```

예제 입력과 기대값:

- double_small(127) == 254 (실행 확인)
- double_small(0) == 0 (계약에서 도출되는 추가 연습값; 이 값의 별도 실행 기록 없음)
