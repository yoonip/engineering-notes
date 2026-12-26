# 205. C Object Lifetime — stack·heap·static·ownership

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

C 객체에는 storage duration과 lifetime이 있다. object가 유효한 기간과 pointer의 값이 남아 있는 기간은 다르다. allocation, deallocation 및 ownership의 계약을 잘못 설계하면 memory corruption이 발생한다.

## 2. 내부 구조와 동작

```text
Allocate/create object → Initialize → Borrow/share/own → Last valid access → Release → No subsequent access
```

- automatic storage duration의 local object는 일반적으로 해당 block 실행 수명에 관련되고 static object는 program 실행 기간에 존재한다. allocated object는 allocation/deallocation 수명을 따른다.
- stack과 heap은 구현에서 흔히 사용되는 memory 영역이나 C 언어의 storage duration 정의와 완전히 동일한 용어는 아니다.
- use-after-free, dangling pointer, double free, leak, uninitialized read는 서로 다른 failure mode다. async DMA 및 thread callback의 수명은 함수 return 이후까지 이어질 수 있다.

## 3. 세 가지 이해 사례

1. local array의 pointer를 반환한 뒤 caller에서 역참조하면 이미 종료된 object lifetime을 위반할 수 있다.
2. DMA completion 전 buffer를 free하면 늦은 DMA write가 다른 object에 영향을 줄 수 있다.
3. error path에서 allocated object 일부만 해제하면 반복 호출에서 memory/resource leak이 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

allocation site, owner/borrower, refcount, completion, lifetime boundary, cleanup paths 및 first invalid access를 분석한다.

## 5. 면접에서 설명하기

**질문:** free(ptr) 뒤 ptr=NULL을 하면 다른 모든 pointer도 안전해지는가?

**답:** 아니다. 다른 alias는 dangling 상태일 수 있으므로 전체 ownership과 수명 규칙을 관리해야 한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [99-kernel-locking](99-kernel-locking.md) · [101-page-allocator-slab](101-page-allocator-slab.md) · [211-c-sanitizers](211-c-sanitizers.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://clang.llvm.org/docs/AddressSanitizer.html>

[전체 개념 목차](README.md)
