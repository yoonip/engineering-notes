# 실행 검증 기록 | Rust curriculum, 2026-12-25

검증은 공개 게시 전에 별도의 GitHub-hosted runner에서 수행했습니다. 실행 로그에서 소스 해시, 도구 버전, 판정 및 의도적 컴파일 오류를 발췌했습니다. 비공개 저장소 이름, 실행 서버 식별 정보는 제외했습니다.

| 검사 | 실제 결과 |
|---|---|
| Debug 단위 검사 | 284/284 PASS |
| Debug 통합 검사 | 2/2 PASS |
| Debug 문서 검사 | 7/7 PASS (정상 1, compile_fail 6) |
| Release 단위·통합·문서 검사 | 284/284, 2/2, 7/7 PASS |
| diagnostics feature 단위·통합·문서 검사 | 284/284, 2/2, 7/7 PASS |
| 독립 no_std 라이브러리 release 빌드 | PASS |
| Clippy --all-targets --all-features -- -D warnings | PASS |

140개 주제의 283개 실행 예제와 no_std 라이브러리 연동 검사 1개가 284개의 단위 테스트를 구성합니다. 3개 빌드 구성에서 같은 테스트를 다시 실행했으므로 879개의 서로 다른 문제가 아닙니다. 별도 공개 API 통합 검사 2개와 문서 검사 7개를 포함합니다.

## 실행 로그의 도구·해시 발췌

```text
rustc 1.100.1 (20ddd0171 2026-11-25)
host: x86_64-unknown-linux-gnu
LLVM version: 23.1.5
cargo 1.100.1 (3acc79c0c 2026-11-05)
Linux x86_64
cf2d2407814f108cd75ad80d6460d3fc00a9efd7f8be67cf3563c3d3713527ff  Cargo.toml
884bb2ec75a80dbd925287ee52cf6e42bbde3c3a138e11df0fe6e2ff37e25f11  src/ch01.rs
959f2ad7adacd09cbf1620e327f0b5b4b472759eb0dd994d7bce49998e2db732  src/ch02.rs
526e79a934c87ce9468d6373d85015fedac0c1d04497b71356065ccca7db568f  src/ch03.rs
9af7fb6e8108fe554a51f5f4210492cc7dd0e60305f646710dfc47c90aa3c600  src/ch04.rs
0e5b81adde0824524ab8e15bb951cb9f48887fab30e54a9e63acf4ee27898791  src/ch05.rs
51786722a9879beba796fe6cb98db2febf86a1fec70477b541dd319f93d9eb43  src/ch06.rs
5b2eacf6e00a9916c8b02d2de92f4ccf6aaf281b3c8c2dae0884e0a449fb3948  src/ch07.rs
27496c20153f25765035ee6d992a7e82bad86a975dfbe8e800c509c7e37b3ff1  src/ch08.rs
2fde6ef62ae94fb46934c3b21830a270f2183500b4e68fe8ded3ca68c54e215e  src/ch09.rs
d0a2ab50bb7b1cff7fc1c7ab09623ddcce3a47b4283c589da29e22be701bbc52  src/ch10.rs
7311fdf5d65c3ac22b896bef837571280bdfe17523f2985b005bb8d960f066dc  src/ch11.rs
a05107accc36f1d5a52ccb1b0d5872f39a876c7f91001e1e780bcd6d73f7f4b1  src/ch12.rs
22c6154aa3412d1c0ddb9988350b482578b953f0fffa4697b9bafc733aa32a2b  src/ch13.rs
6b8ad69be1f50c8d47bc865f604c54b2fab08e19269522c8eac3c3e2ff185c41  src/ch14.rs
ed9df2396cddfbd754771f9e616612950ac2def13508a4d4492b327dedf08b67  src/lib.rs
c16cec20887eb37c18ac09b390ce1abe2351a9a58ce2ce38495270d247b6b7c9  src/public_api.rs
8e1b92fbe35c119fc93ee771a843b88b03d1bd231331a4235839f297df3e8d81  tests/public_api.rs
32ba2c8e6a3fa056d2b4ccb38d43cf961b7a869ef996699e1c72b58208096413  core-model/Cargo.toml
38713374d28102c9f6eff6157d2d12a9c516f658509a65fa763a165e415b5ab0  core-model/src/lib.rs
```

## 실제 검사 결과 발췌

```text
cargo test --offline -- --nocapture
running 284 tests
test result: ok. 284 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
running 2 tests
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
running 7 tests
error[E0515]: cannot return reference to local variable `value`
error[E0502]: cannot borrow `value` as mutable because it is also borrowed as immutable
error[E0277]: `Rc<i32>` cannot be sent between threads safely
error[E0599]: no method named `start` found for struct `Unconfigured` in the current scope
error[E0382]: borrow of moved value: `value`
error[E0308]: mismatched types
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out

cargo test --offline --release
test result: ok. 284 passed; 0 failed
test result: ok. 2 passed; 0 failed
test result: ok. 7 passed; 0 failed

cargo build --offline --manifest-path core-model/Cargo.toml --release
Finished release profile

cargo test --offline --features diagnostics
test result: ok. 284 passed; 0 failed
test result: ok. 2 passed; 0 failed
test result: ok. 7 passed; 0 failed

cargo clippy --offline --all-targets --all-features -- -D warnings
Finished dev profile
```

compile_fail은 오류 코드가 컴파일러에서 거절되는 것을 확인하는 의도적인 실패입니다. 이전 실행에서 발견한 Clippy 제안(고정 크기 chunks, bool assertion 등)을 반영했고 큰 유한 부동소수점 값의 허용오차 판정 반례도 추가한 뒤 최종 코드를 다시 실행했습니다. 문서에 포함된 423개 Rust 코드 블록을 검사 소스와 대조했습니다. 비교 시 모듈/코드 블록의 들여쓰기 차이는 무시했습니다.

SHA-256은 현재 실행 소스 및 빌드 설정의 식별자이며 검증 로그에서 읽은 값입니다. [기계 판독 결과](VALIDATION.json). 실제 장치, 타깃 MCU 실행, 외부 사이트 채점, 형식 증명은 이 기록의 범위 밖입니다.
