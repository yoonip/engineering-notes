# 통합 호스트 도구 실제 실행 기록 | 2026-12-25

Ubuntu 24.04 x86-64, rustc 1.100.1 (20ddd0171 2026-11-25), cargo 1.100.1 (3acc79c0c 2026-11-05). 실제 GitHub Actions 실행에서 결과를 확인했습니다.

| 검사 | Debug | Release |
|---|---:|---:|
| Boot | 6/6 | 6/6 |
| DMA | 6/6 | 6/6 |
| AXI | 6/6 | 6/6 |
| Scoreboard | 6/6 | 6/6 |
| CLI | 5/5 | 5/5 |
| 합계 | 29/29 | 29/29 |

Clippy --all-targets -- -D warnings: PASS.

```text
PASS AXI cycles=4 responses=2
FAIL line 3: PayloadChanged("AW")
AXI_FAULT_DETECTED
PASS AXI_SCORE cycles=4 responses=2
PASS AXI cycles=2 responses=1
FAIL line 3: ReadValue { address: 8, expected: 42, observed: 43 }
SCOREBOARD_FAULT_DETECTED
PASS BOOT load=0x1000 entry=0x1000 bytes=9
PYTHON_RUST_BOOT_FIXTURE_PASS
```

FAIL 두 줄은 의도적 오류의 실제 검출입니다. 워크플로는 부정 명령의 nonzero exit와 해당 진단을 확인했습니다. 테스트 실행 전후에 실제 장치 파일 또는 물리 주소를 접근하지 않았습니다. Python 이미지 생성기와 Rust 파서는 별개 구현이며 이 fixture를 실제 교차 실행했습니다.

## 실행 파일의 출처와 범위

다음 SHA-256은 실행 로그에서 확인한 소스, 테스트, fixture 및 빌드 설정의 해시입니다. 공개 게시 전 17개 파일의 바이트를 해당 로그와 대조했습니다. 실행 바이너리 자체의 해시는 기록하지 않았으므로 바이너리 동일성까지 주장하지 않습니다.

```text
22a84bafd3e2ae226ec8317d965ca03906b7f2a102da8c46d07b10189e1d940d  Cargo.toml
79b143d7d75a9c367f23be0a588c3c81d8a6af54d8ba3d6556394197e8fa3eca  src/axi.rs
c5fb07d091558dda364afdf5dc7360a2b0e8a6ddf826d250dc4f20367409cbaf  src/boot.rs
c22ca0e52e950abc0266673e15ce39645b4d4308d4afa688b196edbf4cb95b66  src/dma.rs
da8c7925b14e7b7b603f4585b16339a6fc77bef02b84b9b597e03c7e07133ff2  src/lib.rs
c54f87c0503e68c94cdded86307a8b4de066d8f69664c935231c8155966d6380  src/main.rs
ea2cd93316e6e283fc479693be17edd2f4beb256613bd14820629d215bb766fc  src/scoreboard.rs
49aa8198a9cf0a671f53a12c6ae21d440d89ae4314bf6314655c80aec6c7e896  tests/axi.rs
b8438d3b2038a3720023be26453e0b5d3ef728fa2da3ff942dc65ab9239447fd  tests/boot.rs
67fe6c40bd4174627be5a7fc8f381290f4b0cf16806cd1d479c2cfb581a4056a  tests/cli.rs
4d87b3557ac9ba27fef199e86b521d797f4d6e47ea02587bef5f6cc20f21b27e  tests/dma.rs
b8ca7c96eb72dc2811dcecd9b6116cf6870253a4d05948c5c7d055b7677ed709  tests/scoreboard.rs
578819488b0a69c166e333b731e79eb285bc8ed6eaa136639cf2f55cfe4ca765  fixtures/axi_bad.csv
9f6a73c2600b474bcc38501d5923b4d556e2fa6dd938223c45db4dde4f3e1027  fixtures/axi_data_bad.csv
887334f52ceadbe2fde49d96aac7a0a448a94054bda560b2e1be89d3c3697930  fixtures/axi_good.csv
92a8391c7e5b42beb988825114a1656ed591fec941aee953a97cedfe3853d4a5  fixtures/register_map.csv
4e87d8719962b3af64fb1f9092cc832d2ef1a3a3bc399ded2e4d09ca747550d4  tools/generate_boot_fixture.py
```

이 결과는 호스트 참조 모델 및 CLI 실행입니다. 실물 보드, 실제 부트 이미지, 물리 DMA, AXI IP 또는 ILA 캡처의 직접 시험이 아닙니다.
