# Scatter-Gather와 데이터 무결성 실행 기록 | 2026-12-26

Ubuntu 24.04 x86-64, rustc 1.100.1, cargo 1.100.1.

| 검사 | 결과 |
|---|---|
| Debug | 11/11 PASS |
| Release | 11/11 PASS |
| Clippy -D warnings | PASS |
| 주소 분할의 작은 전수 조합 | 16,384개 |
| 모든 u8 쌍 비교 | 65,536개 |
| 실제 4 MiB 파일 정상 비교 | exit 0 |
| 오류 주입 비교 | exit 1, 3 bytes / 11 bits |
| 한 바이트 누락 | exit 1, 길이 불일치 |
| DMA mask 범위 초과 | exit 2, AddressRange |

```text
PYTHON_ORACLE 3 11
DESC 0x1ff0 16 0
DESC 0x2000 32 16
DESC 0x1000 4 48
PLAN_PASS descriptors=3
STATUS PASS
BYTES expected=4194304 actual=4194304 compared=4194304
ERRORS bytes=0 bits=0
STATUS FAIL
ERRORS bytes=3 bits=11
LANES [2, 1, 2, 1, 1, 1, 1, 2]
MISMATCH offset=0xffff expected=0xff actual=0x7e
MISMATCH offset=0x10000 expected=0x00 actual=0x04
MISMATCH offset=0x3fffff expected=0xff actual=0x00
STATUS FAIL
BYTES expected=4194304 actual=4194303 compared=4194303
ERRORS bytes=0 bits=0
ERROR AddressRange
SG_STREAMING_CROSSCHECK_PASS
```

위 로그는 실제 실행 결과에서 발췌했습니다. Python fixture의 정상 데이터 SHA-256은 2b07811057df887086f06a67edc6ebf911de8b6741156e7a2eb1416a4b8b1b2e입니다.

## 소스 SHA-256

```text
8fabe6274b08d4a70d19b953613d4d0116bd10e6edfd6495dd512213a5fcf3d2  Cargo.toml
b6a8eb40bae3a6a3d17c8894736f837a32ea4ee580ed5e1aace3755c85798eef  src/compare.rs
749e799f378fed6b29f31c72c015c3247cd3003bbce801d8248148a63891db03  src/lib.rs
a87642e6bd2c7375809065a46f8660aa7c84117aa352102b0899a1418cf72593  src/main.rs
501818737a0cbdfdbbf25a7b13ddf9a5780ebae814ecdf7a807c3d9630612ff0  src/sg.rs
c06e4c330322d3b078bde6094f156a76c4d269f6dd288ffe8f690749747957bb  tests/compare.rs
e7bc3a5c500e59f2670066e98da6c5bd61966021c43868d7cbd19c67c1503dc0  tests/sg.rs
2e442541eb6be3ea57846b398e5bc581052c81b5e7c437c673dfea2e090e3c91  tools/fixtures.py
```

게시 전에 8개 파일의 바이트를 실제 검증 로그의 해시와 대조했습니다. 실제 물리 DMA, IOMMU, PCIe 또는 SerDes 전송은 수행하지 않았습니다.
