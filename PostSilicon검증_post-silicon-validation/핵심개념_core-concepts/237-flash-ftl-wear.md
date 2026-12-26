# 237. NAND Flash & FTL — erase block·wear leveling·write amplification

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NAND flash는 page program/read와 erase block 등의 물리적 제약을 갖는 nonvolatile memory 계열이다. managed storage의 FTL은 host logical block을 physical location에 mapping하고 garbage collection, wear leveling 및 bad-block 관리에 관여할 수 있다.

## 2. 내부 구조와 동작

```text
Host logical write → FTL mapping → NAND page program → Invalid old page → Garbage collection / erase → Updated mapping
```

- NAND의 erase-before-rewrite 특성과 page/block geometry 때문에 작은 logical write도 내부적으로 다른 physical page에 기록될 수 있다. 세부 program/erase 제한은 제품마다 다르다.
- wear leveling은 erase cycle의 분포를 관리하고 garbage collection은 유효 data 이동과 block 회수를 수행할 수 있다. overprovisioning과 workload가 성능에 영향을 준다.
- write amplification은 정의된 기간의 NAND physical write bytes/host logical write bytes로 표현할 수 있다. controller metadata 및 background operation의 포함 범위를 명시한다.

## 3. 세 가지 이해 사례

1. 가상 host write가 1 GB이고 NAND physical write가 3 GB라면 해당 범위의 write amplification은 3이다.
2. random small writes의 workload에서는 garbage collection과 mapping 업데이트로 tail latency가 커질 수 있다.
3. power-loss 시 mapping metadata가 불일치하면 data page 자체가 남아 있어도 host에서 최신 데이터를 찾지 못할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

logical/physical write metric, workload pattern, free space, endurance/health status, garbage-collection timing, latency 및 persistence contract를 구분한다. 실제 destructive flash 시험은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** host에서 1 GB를 기록하면 NAND에도 반드시 1 GB만 기록되는가?

**답:** 아니다. FTL, metadata, garbage collection, compression 및 device implementation에 따라 physical write량은 달라질 수 있다.

## 6. 관련 개념과 참고 자료

[56-sd-emmc-ufs](56-sd-emmc-ufs.md) · [57-nvme](57-nvme.md) · [63-performance-profiling](63-performance-profiling.md) · [200-storage-persistence](200-storage-persistence.md)

- <https://www.jedec.org/standards-documents>
- <https://nvmexpress.org/specifications/>

[전체 개념 목차](README.md)
