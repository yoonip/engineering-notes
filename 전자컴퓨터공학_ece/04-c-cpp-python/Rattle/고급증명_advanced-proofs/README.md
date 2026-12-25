# Rattle 복합 계약, 선형 타입, 직접 증명과 반복문 불변식

[전체 Rattle 학습](../README.md) · [초기 검증 기록](VALIDATION.md) · [추가 검증 기록](VALIDATION-20261225-2.md)

이 과정은 언어가 표현하는 논리적 계약을 더 구체적으로 구성합니다. 사전 조건과 사후 조건, 선형 자원의 소비, ghost 필드, 직접 작성한 AnTT 증명, 반복문 불변식과 종료 측도를 실행 소스와 함께 읽습니다. 각 주제에는 실제 검증된 두 가지 이상의 런타임 비교와 실무 적용 범위를 제공합니다.

| 과정 | 주제 |
|---|---|
| [복합 산술 명세](arithmetic/README.md) | 16–23: 다단계 합, 확장 변환, 곱셈, 정렬, 몫과 나머지, 범위 판정, 차이, clamp |
| [구조체와 선형 자원](ownership/README.md) | 24–29: Model, Drop, old/new, ghost 필드, 선형 enum, 제네릭 교환 |
| [명시적 명세와 직접 증명](manual/README.md) | 30–31: 분기별 증명, 등식의 반사성 |
| [반복문 불변식과 종료 측도](loops/README.md) | 32–34: 증가·감소 카운터, 남은 작업과 완료한 작업의 보존 |
| [Trait의 논리 모델과 조건부 종료](generic_async/README.md) | 35: Trait 사후 조건과 호출 대상의 종료/패닉 계약 전달 |
| [DMA 분할과 순환 큐](ring_contract/README.md) | 37–39: 연속 범위, 다음 인덱스, 점유 거리 |
| [DMA 선형 버퍼 수명 주기](dma_lifecycle/README.md) | 40: Free → InFlight → Complete → Free, ID와 완료 길이 보존 |

초기 실행에서는 ownership, manual, loops의 증명과 실행이 성공했습니다. 후속 실행에서 Bool import와 Trait 계약을 수정하여 arithmetic 및 generic_async를 검증했고, ring_contract와 dma_lifecycle도 추가로 성공했습니다. 기존 실패 결과는 [초기 검증 기록](VALIDATION.md)에 그대로 보존합니다. 주제 36의 async_value는 Future의 Drop 경로에 남은 증명 의무 때문에 후속 실행에서도 제외했습니다. [추가 검증 기록](VALIDATION-20261225-2.md)은 이 실패와 성공한 대상을 구분합니다. 이 자료는 실제 장치의 동작과 안전 인증을 주장하지 않습니다.

## 실행

공식 Rattle 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`의 도구와 Bazel 9.3.1을 준비하고, RATTLE_WORKSPACE에 해당 Rattle Bazel 작업 공간을 지정합니다. 검증된 대상의 코드는 외부 crate가 아닌 Core에 기반합니다.

```bash
for t in arithmetic ownership manual loops generic_async ring_contract dma_lifecycle; do
    bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
    bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
done
```

성공한 실행 대상의 main은 모두 종료 상태 0을 반환합니다. 증명의 범위는 함수의 명세 및 Rattle/AnTT가 사용하는 가정에 따릅니다.

## 참고 자료

- [Rattle Guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Rattle Reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
- [Threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
