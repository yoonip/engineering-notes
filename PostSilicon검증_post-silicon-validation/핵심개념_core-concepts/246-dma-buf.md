# 246. dma-buf & DMA Fence — 장치 간 버퍼 공유와 완료

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux dma-buf framework는 여러 device/subsystem이 공통 buffer를 공유할 수 있도록 하는 interface다. buffer를 공유하는 것과 producer/consumer synchronization은 별도의 문제이며 dma-fence 등이 완료 의존성 표현에 활용될 수 있다.

## 2. 내부 구조와 동작

```text
Exporter creates buffer → Importer attaches/maps → Producer executes → Fence signals → Consumer uses buffer
```

- exporter는 backing storage와 관련 동작을 제공하고 importer는 attachment 및 DMA mapping 계약에 따라 접근한다. file descriptor는 공유 handle이지 physical address가 아니다.
- dma-fence는 비동기 operation의 완료를 표현할 수 있다. sync_file은 지원되는 fence를 사용자 공간에 전달하는 interface다. explicit/implicit synchronization을 구분한다.
- CPU access 시 cache synchronization, mapping lifetime 및 fence completion을 각각 고려한다. fence만으로 모든 cache maintenance가 대체되지는 않는다.

## 3. 세 가지 이해 사례

1. 가상 GPU가 frame을 생성하고 display가 같은 buffer를 읽을 때 producer 완료 이전에 scanout하면 미완성 data를 볼 수 있다.
2. 두 device가 같은 dma-buf를 import해도 각 device의 DMA address는 다를 수 있다.
3. application이 fd를 닫았더라도 다른 reference 또는 attachment가 있으면 backing buffer의 lifetime이 끝나지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

exporter/importer, buffer length, attachment/mapping, fence context/sequence, CPU sync, reference/lifetime 및 actual payload integrity를 확인한다.

## 5. 면접에서 설명하기

**질문:** dma-buf fd는 DMA bus address인가?

**답:** 아니다. 공유 buffer에 대한 file descriptor이며 device mapping은 별도다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [110-linux-dma-api](110-linux-dma-api.md) · [205-c-object-lifetime](205-c-object-lifetime.md) · [240-accelerator-runtime-queues](240-accelerator-runtime-queues.md)

- <https://docs.kernel.org/driver-api/dma-buf.html>

[전체 개념 목차](README.md)
