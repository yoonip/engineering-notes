# 272. DRAM Address Mapping — channel·rank·bank·row·column

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

memory controller는 system physical address를 DRAM의 channel, rank, bank group, bank, row 및 column 등의 주소 요소에 mapping한다. 실제 mapping은 interleave, address hashing 및 memory configuration에 따라 다를 수 있다.

## 2. 내부 구조와 동작

```text
System physical address → Controller decode/interleave → Channel/rank/bank/row/column → DRAM commands
```

- CPU virtual address, system physical address, memory controller address와 DRAM physical geometry를 구분한다. 연속 system address가 항상 같은 row에 있는 것은 아니다.
- channel/bank interleave는 parallelism과 bandwidth를 향상시킬 수 있지만 access locality와 bank conflict의 패턴을 바꾼다.
- RAS log의 address를 실제 DIMM/rank/row로 연결하려면 platform의 decode와 address remapping, interleave 및 valid-address 정보가 필요하다.

## 3. 세 가지 이해 사례

1. 가상 address bit 6이 channel select이면 연속 64-byte cache line이 서로 다른 channel로 분산될 수 있다. 실제 제품 mapping을 뜻하지 않는다.
2. 특정 stride에서 bandwidth가 급락하면 동일 bank의 row conflict 또는 controller mapping을 조사한다.
3. ECC error의 system address만 보고 특정 DRAM chip이나 cell 위치를 단정하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

physical address range, memory topology, interleave/hash rules, address remapping, access stride, controller counters 및 RAS location을 확인한다.

## 5. 면접에서 설명하기

**질문:** 물리 주소를 알면 어느 DRAM row인지 항상 바로 알 수 있는가?

**답:** 아니다. controller의 address mapping과 memory topology가 추가로 필요하다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [115-dram-bank-scheduling](115-dram-bank-scheduling.md) · [119-secded](119-secded.md) · [241-numa-memory](241-numa-memory.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.kernel.org/admin-guide/RAS/main.html>

[전체 개념 목차](README.md)
