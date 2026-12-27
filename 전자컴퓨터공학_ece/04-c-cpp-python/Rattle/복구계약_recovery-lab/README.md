# Rattle 복합 시스템 복구 계약 | 크레딧, 세대 번호, 버퍼 범위

[전체 Rattle 학습](../README.md) · [최초 검증 기록](VALIDATION.md) · [추가 검증 기록](VALIDATION-guarded.md)

이번 과정은 단일 덧셈이나 함수 반환값의 증명을 넘어 여러 상태 전이가 결합되어도 자원 보존 및 버퍼 범위 계약이 유지되는지 검증합니다. 각각 독립적인 Rattle/AnTT의 증명 활성 빌드와 Linux 호스트 실행을 수행했습니다.

| 학습 프로젝트 | 핵심 계약 | 정상 증명 및 실행 | 결함 제어 |
|---|---|---|---|
| [41. 제한된 디스크립터 크레딧](credits/README.md) | used ≤ capacity, 반환량 및 reset의 보존 관계 | PASS | 증명 거절 확인 |
| [42. 세대 번호와 reset 복구](epoch/README.md) | linear ownership, 취소 후 generation 증가, 완료 길이·epoch 계약 | PASS | 증명 거절 확인 |
| [43. 복합 버퍼 분할과 소비](ranges/README.md) | 세 영역의 끝 주소, 연속 소비 시 최종 끝 보존 | PASS | 재검증에서 증명 거절 확인 |
| [44. 임의 완료 보고의 방어적 판정](guarded/README.md) | 세대 번호·길이 확인, 거절 시 상태 보존 | PASS | 증명 거절 확인 |

최초 실행의 세 정상 대상은 18개 비교식을 검사했으며 credits와 epoch 변이를 증명 단계에서 거절했습니다. 범위 변이는 생성 스크립트에서 중단됐으나 후속 실행에서 selector를 수정해 정상 증명·실행과 변이 거절까지 확인했습니다. guarded도 정상 증명·실행과 변이 거절을 확인했습니다. 초기 실패 및 후속 성공은 각각의 검증 기록으로 보존합니다.

## 실무 연결

```mermaid
flowchart LR
    A[Descriptor submission] --> B[Bounded credit accounting]
    B --> C[Pending generation and length]
    C --> D[Completion or cancellation]
    D --> E[New session generation]
    A --> F[Buffer range partition]
    F --> G[Composed range consumption]
```

이 프로젝트들은 장치 동작의 수학적 참조 모델입니다. 실제 descriptor ring, interrupt, DMA map/unmap, memory ordering, cache maintenance, physical reset 또는 quiesce는 수행하지 않습니다. 이전 epoch의 완료를 사전 조건으로 배제하는 것과 비검증된 장치 입력을 런타임에서 검증하는 것은 별개입니다.

## 재현

Rattle 공식 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`에 해당하는 도구와 Bazel 9.3.1을 준비합니다. RATTLE_WORKSPACE에는 해당 Rattle Bazel workspace를 지정합니다.

```bash
for t in credits epoch ranges guarded; do
    bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
    bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
done
```

위 명령은 정상 코드의 증명 및 실행을 재현합니다. 부정 검사 결과는 VALIDATION.md에서 따로 확인할 수 있습니다. 컴파일러는 해시가 확인된 커뮤니티 사전 빌드이며 독립 소스 재빌드는 하지 않았습니다.

## English

These models verify bounded descriptor credits, linear generation-based recovery, and composed buffer-range arithmetic. All three normal proof-enabled builds and executions succeeded. Two mutants were rejected in the initial run. A subsequent successful run fixed the range mutation selector, confirmed its rejection, and also verified a new guarded completion model and its mutant. This is a software reference model, not physical device qualification.

## 참고

- [Rattle Guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Rattle Reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
