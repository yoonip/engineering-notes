# Rattle 복합 시스템 복구 계약 | 크레딧, 세대 번호, 버퍼 범위

[전체 Rattle 학습](../README.md) · [실제 검증 기록](VALIDATION.md)

이번 과정은 단일 덧셈이나 함수 반환값의 증명을 넘어 여러 상태 전이가 결합되어도 자원 보존 및 버퍼 범위 계약이 유지되는지 검증합니다. 각각 독립적인 Rattle/AnTT의 증명 활성 빌드와 Linux 호스트 실행을 수행했습니다.

| 학습 프로젝트 | 핵심 계약 | 정상 증명 및 실행 | 결함 제어 |
|---|---|---|---|
| [41. 제한된 디스크립터 크레딧](credits/README.md) | used ≤ capacity, 반환량 및 reset의 보존 관계 | PASS | 증명 거절 확인 |
| [42. 세대 번호와 reset 복구](epoch/README.md) | linear ownership, 취소 후 generation 증가, 완료 길이·epoch 계약 | PASS | 증명 거절 확인 |
| [43. 복합 버퍼 분할과 소비](ranges/README.md) | 세 영역의 끝 주소, 연속 소비 시 최종 끝 보존 | PASS | 부정 검사 스크립트 오류, 증명 거절 미확인 |

세 정상 실행 대상에서 18개 구체적 비교식을 검사했습니다. 크레딧과 세대 번호의 잘못된 구현은 정적 증명 단계에서 실제로 거절됐습니다. 범위 모형의 고의 오류 검사는 mutation selector가 계약과 구현에서 같은 문구를 찾으면서 변경 전 중단됐습니다. 따라서 전체 CI 결론은 실패이며 이 모형은 정상 증명/실행 성공과 부정 검사 미완료를 구분하여 게시합니다.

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

이 세 프로젝트는 장치 동작의 수학적 참조 모델입니다. 실제 descriptor ring, interrupt, DMA map/unmap, memory ordering, cache maintenance, physical reset 또는 quiesce는 수행하지 않습니다. 이전 epoch의 완료를 사전 조건으로 배제하는 것과 비검증된 장치 입력을 런타임에서 검증하는 것은 별개입니다.

## 재현

Rattle 공식 소스 커밋 `3237c1496bb7566637d2bacf51c67d8c984d4e56`에 해당하는 도구와 Bazel 9.3.1을 준비합니다. RATTLE_WORKSPACE에는 해당 Rattle Bazel workspace를 지정합니다.

```bash
for t in credits epoch ranges; do
    bazel build --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
    bazel run --jobs=2 --override_module=rattle="$RATTLE_WORKSPACE" "//$t:$t"
done
```

위 명령은 정상 코드의 증명 및 실행을 재현합니다. 부정 검사 결과는 VALIDATION.md에서 따로 확인할 수 있습니다. 컴파일러는 해시가 확인된 커뮤니티 사전 빌드이며 독립 소스 재빌드는 하지 않았습니다.

## English

These models verify bounded descriptor credits, linear generation-based recovery, and composed buffer-range arithmetic. All three normal proof-enabled builds and executions succeeded. Two deliberately broken implementations were rejected by the prover. The range mutant was not evaluated because its test selector matched both a contract and the function body. This is a software reference model, not physical device qualification.

## 참고

- [Rattle Guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Rattle Reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
