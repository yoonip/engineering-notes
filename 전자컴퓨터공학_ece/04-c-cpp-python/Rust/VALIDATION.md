# Rust 검증 기록 | 2026-12-25

GitHub-hosted runner에서 실제 실행한 학습용 코드의 결과입니다. 비공개 검증 공간의 실행 로그에서 도구 정보, SHA-256, 테스트 결과와 프로그램 출력만 옮겼습니다. 비공개 저장소 주소와 실행 서버 식별 정보는 제외했습니다. 동일한 소스 파일을 공개 저장소에 보관합니다. [JSON](VALIDATION.json).

## 도구 및 해시

```text
rustc 1.100.1 (20ddd0171 2026-11-25)
host: x86_64-unknown-linux-gnu
LLVM version: 23.1.5
cargo 1.100.1 (3acc79c0c 2026-11-05)
Linux x86_64
cb2733492e594bd3b3fee3751687a365d7c7fbfbfcec1d0be5d43467a2be906a  Cargo.toml
4ce6c37b2c9302a06cdea1426eaa74627940532acee4110ce09d32da4fbbfba4  src/lib.rs
6f23151da3b4962568ef0a6a733c5b2ae816d8915e0b5822ce98a1acb98eecdb  src/main.rs
```

## 실제 결과 발췌

```text
$ cargo test --offline -- --nocapture
running 11 tests
test tests::binary_search_against_linear ... ok
test tests::brackets_examples ... ok
test tests::count_examples ... ok
test tests::field_against_bit_model ... ok
test tests::bounds_exhaustive_and_edges ... ok
test tests::fifo_non_copy_ownership ... ok
test tests::frames_examples ... ok
test tests::fifo_against_vecdeque ... ok
test tests::mean_examples ... ok
test tests::unicode_examples ... ok
test tests::gcd_against_divisor_search ... ok
test result: ok. 11 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
running 2 tests
error[E0502]: cannot borrow `data` as mutable because it is also borrowed as immutable
test src/lib.rs - (line 10) - compile fail ... ok
error[E0382]: borrow of moved value: `data`
test src/lib.rs - (line 4) - compile fail ... ok
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out

$ cargo test --offline --release
running 11 tests
test result: ok. 11 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
running 2 tests
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out

$ cargo run --offline --quiet
count=2
reverse=🙂한A
lower_bound=1
balanced=true
gcd=6
overflow=None
payload=Ok([10, 20])
fifo=Some(7)
mean=Some(2)
field=Some(53)
```

compile-fail 테스트에서는 의도한 컴파일 실패가 테스트 성공입니다. Debug와 Release의 검사 항목은 동일합니다. 전수/경계 모델 대조는 각 테스트 내부의 입력 건수이며 테스트 함수 개수와 다릅니다. 외부 채점 사이트의 제출은 없으며 보드와 실물 장치에 대한 검증도 수행하지 않았습니다.
