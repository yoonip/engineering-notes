# 114. Memory Test Algorithms — Walking bit·March·주소 패턴

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

메모리 시험은 정해진 주소 범위에 pattern을 기록하고 읽어 예상값과 비교하여 cell, data path, address alias 및 coupling과 관련된 오류를 찾는 접근이다. software buffer 시험과 내장 memory test의 관측 범위는 다르다.

## 2. 내부 구조와 동작

```text
Initialize pattern → Read/check → Change pattern / address order → Compare → Record first failure
```

- walking-1/0은 개별 data bit를 바꿔 stuck-at 또는 특정 data path 오류에 대한 단서를 제공한다. checkerboard와 address-as-data pattern은 다른 조건을 자극한다.
- March 계열은 주소 순서(상승/하강)와 read/write operation을 조합해 특정 fault model을 검사한다. 예를 들어 March C-의 표준적 연산 순서와 fault coverage는 구현 정의를 따로 확인한다.
- CPU cache, ECC correction, memory controller mapping, OS allocation 및 reserved region 때문에 읽은 결과가 raw DRAM cell의 전체 동작을 직접 나타내지는 않는다.

## 3. 세 가지 이해 사례

1. 32-bit walking-1은 0x1,0x2,…,0x80000000 값을 사용해 한 bit씩 검사하는 개념이다.
2. 서로 다른 주소에 고유 pattern을 기록했는데 두 주소가 같은 값으로 바뀌면 address alias 가능성을 검토한다.
3. write→immediate read만 하면 장시간 retention이나 특정 access sequence의 결함은 발견하지 못할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

address range, expected/actual, failing bit mask, pattern, operation sequence, cache/ECC 설정 및 repeatability를 기록한다. 실제 시스템 memory를 파괴적으로 시험하지 않는다.

## 5. 면접에서 설명하기

**질문:** memtest가 통과하면 DDR PHY의 모든 timing margin이 증명되는가?

**답:** 아니다. 선택한 주소·pattern·환경에서 관측한 data integrity이며 PHY margin과 PVT는 별도다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [39-ecc-ras](39-ecc-ras.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [185-mbist-march](185-mbist-march.md)

- <https://docs.kernel.org/admin-guide/mm/index.html>
- <https://www.memtest86.com/>

[전체 개념 목차](README.md)
