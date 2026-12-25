# Rattle 선형 타입, 직접 증명, 반복문 불변식

[전체 Rattle 학습](../README.md) · [실제 검증 기록](VALIDATION.md)

이 과정은 언어가 표현하는 논리적 계약을 더 구체적으로 구성합니다. 사전 조건과 사후 조건, 선형 자원의 소비, ghost 필드, 직접 작성한 AnTT 증명, 반복문 불변식과 종료 측도를 실행 소스와 함께 읽습니다. 각 주제에는 실제 검증된 두 가지 이상의 런타임 비교와 실무 적용 범위를 제공합니다.

| 과정 | 주제 |
|---|---|
| [구조체와 선형 자원](ownership/README.md) | 24–29: Model, Drop, old/new, ghost 필드, 선형 enum, 제네릭 교환 |
| [명시적 명세와 직접 증명](manual/README.md) | 30–31: 분기별 증명, 등식의 반사성 |
| [반복문 불변식과 종료 측도](loops/README.md) | 32–34: 증가·감소 카운터, 남은 작업과 완료한 작업의 보존 |

2026-12-25 기준 세 실행 대상의 증명 활성 빌드와 정상 실행을 확인했습니다. 같은 검증 실행에서 산술 명세 및 Trait·async 두 대상은 실패했기 때문에 이 페이지에 성공 사례로 포함하지 않았습니다. 주제 번호의 빈 부분은 그 대상을 위한 번호입니다. 이 자료는 실제 장치의 동작과 안전 인증을 주장하지 않습니다.

## 실행

공식 Rattle 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`의 도구와 Bazel 9.3.1을 준비하고, RATTLE_WORKSPACE에 해당 Rattle Bazel 작업 공간을 지정합니다. 검증된 세 대상의 코드는 외부 crate가 아닌 Core에 기반합니다.

```bash
for t in ownership manual loops; do
    bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
    bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
done
```

성공한 실행 대상의 main은 모두 종료 상태 0을 반환합니다. 증명의 범위는 함수의 명세 및 Rattle/AnTT가 사용하는 가정에 따릅니다.

## 참고 자료

- [Rattle Guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Rattle Reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
- [Threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
