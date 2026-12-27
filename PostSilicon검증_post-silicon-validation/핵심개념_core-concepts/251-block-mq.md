# 251. Linux blk-mq — 블록 I/O의 다중 큐

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

blk-mq는 Linux block layer에서 여러 CPU와 고속 storage device의 병렬 I/O를 처리하기 위한 multi-queue framework다. 파일 접근, block request scheduling 및 device command는 서로 다른 단계다.

## 2. 내부 구조와 동작

```text
Application/filesystem → Bio/request → Software staging queue → Hardware dispatch queue → Driver/device → Completion
```

- software staging queue와 hardware dispatch queue의 역할을 구분한다. 요청은 상황에 따라 직접 dispatch되거나 merge/scheduling 과정을 거칠 수 있다.
- tag는 outstanding request를 completion과 매칭하는 데 활용된다. hardware queue 자원 부족은 dispatch 대기 및 backpressure를 만든다.
- queue 수/depth, CPU affinity, I/O scheduler, request size와 device 내부 queue는 throughput과 tail latency를 함께 결정한다.

## 3. 세 가지 이해 사례

1. 동시에 여러 CPU가 요청할 때 per-CPU 계열 queue 구조가 단일 shared lock의 병목을 줄이는 데 도움을 줄 수 있다.
2. queue depth를 크게 늘려 device 처리율을 높여도 waiting time은 증가할 수 있다.
3. block request가 완료되었어도 application의 요구 persistence까지 충족하는지는 flush/FUA 조건을 별도로 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

request size/opcode, queue/tag, enqueue/dispatch/completion timestamp, CPU mapping, error status, storage cache policy를 분석한다.

## 5. 면접에서 설명하기

**질문:** blk-mq의 hardware queue 수와 NVMe submission queue 수가 언제나 같은가?

**답:** 아니다. driver와 subsystem의 mapping/configuration에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[57-nvme](57-nvme.md) · [100-linux-scheduler](100-linux-scheduler.md) · [200-storage-persistence](200-storage-persistence.md) · [253-little-law](253-little-law.md)

- <https://docs.kernel.org/block/blk-mq.html>

[전체 개념 목차](README.md)
