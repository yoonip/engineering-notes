# 97. Kernel Modules — 커널 모듈 수명주기

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

loadable kernel module은 실행 중인 kernel에 기능을 추가하거나 제거할 수 있는 binary 형태다. module은 kernel address space와 권한에서 실행되므로 사용자 프로그램과 오류 영향이 다르다.

## 2. 내부 구조와 동작

```text
Source + target kernel build/config → .ko → Verify/relocate/load → module_init → Use → module_exit/unload
```

- kernel module은 실행 중인 kernel의 ABI, exported symbol, configuration, architecture와 맞아야 한다. vermagic, symbol versioning 및 module signature 정책이 관련될 수 있다.
- module_init는 등록 및 초기화를 수행한다. 실패 시 성공했던 부분을 정리하고 오류를 반환한다. module_exit에서는 in-flight 작업과 참조를 정리해야 한다.
- module reference count, open device file, workqueue 및 asynchronous IRQ 등이 unload 안전성에 영향을 준다. 강제 unload를 정상 복구 방식으로 간주하지 않는다.

## 3. 세 가지 이해 사례

1. 컴파일된 .ko가 다른 kernel release에서 invalid module format으로 거부될 수 있다.
2. 사용 중인 device file이나 work item이 남아 있으면 module unload가 제한될 수 있다.
3. module signature 정책으로 load가 거부되어도 compiler나 device 자체의 기능 오류는 아닐 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

kernel version/config, module vermagic/signature, dependency symbol, init return, reference 및 teardown 상태를 확인한다.

## 5. 면접에서 설명하기

**질문:** 컴파일된 .ko 파일은 일반 사용자 프로그램처럼 실행하는가?

**답:** 아니다. kernel module loader가 kernel 공간에 적재하고 등록된 초기화 함수를 호출한다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [06-linux-device-driver](06-linux-device-driver.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [96-driver-probe-defer](96-driver-probe-defer.md)

- <https://docs.kernel.org/kbuild/modules.html>
- <https://docs.kernel.org/admin-guide/module-signing.html>

[전체 개념 목차](README.md)
