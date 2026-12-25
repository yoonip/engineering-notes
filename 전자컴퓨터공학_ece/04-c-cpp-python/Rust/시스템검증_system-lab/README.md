# Rust 시스템 검증 실무 랩 | Boot, DMA, AXI-Lite, Scoreboard

[전체 Rust 학습](../README.md) · [실제 검증 기록](VALIDATION.md)

이 과정은 독립된 문법 연습이 아니라 호스트 측 검증 도구와 장치의 참조 모델을 구현하는 복합 실습입니다. 코드가 정상 입력만 처리하는지보다 잘못된 이미지, 경계 주소, 오래된 완료, 프로토콜 위반과 정상 핸드셰이크 속의 데이터 오류를 구분해 검출하는지에 중점을 둡니다.

## 구성

| 실습 | 구현 | 재현 및 해설 |
|---|---|---|
| 부트 이미지 형식 검사 | [boot.rs](src/boot.rs), [Python 생성기](tools/generate_boot_fixture.py) | [부트 형식·CRC·경계](docs/boot.md) |
| DMA 제출과 완료의 소유권 | [dma.rs](src/dma.rs) | [디스크립터 큐·reset·epoch](docs/dma.md) |
| AXI-Lite 프로토콜 분석 | [axi.rs](src/axi.rs) | [5채널 트레이스·스톨](docs/axi.md) |
| 레지스터 참조 Scoreboard | [scoreboard.rs](src/scoreboard.rs) | [WSTRB·기대값·오류 분리](docs/scoreboard.md) |
| 실제 CLI | [main.rs](src/main.rs) | [통합 실행 테스트](tests/cli.rs) |

```mermaid
flowchart LR
    A[Python boot fixture] --> B[Rust image checker]
    C[Descriptor requests and completions] --> D[Queue reference model]
    E[AXI-Lite CSV samples] --> F[Protocol monitor]
    F --> G[Completed transaction events]
    G --> H[Register scoreboard]
    I[Register map] --> H
    B --> J[PASS or diagnosed FAIL]
    D --> J
    F --> J
    H --> J
```

## 재현

Ubuntu x86-64, Rust/Cargo 1.100.1에서 실제 검증했습니다. Rust 외부 crate는 없습니다. Python 3은 독립 이미지 생성기에만 필요합니다.

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings

work=$(mktemp -d)
python3 tools/generate_boot_fixture.py "$work/python-image.bin"
cargo run --offline --quiet -- boot-check "$work/python-image.bin" 0x1000 0x1000

cargo run --offline --quiet -- axi-check fixtures/axi_good.csv 2
cargo run --offline --quiet -- axi-score fixtures/axi_good.csv 2 fixtures/register_map.csv

# Expected failure: held AWADDR changes before handshake.
cargo run --offline --quiet -- axi-check fixtures/axi_bad.csv 2

# Protocol succeeds, reference-data check fails.
cargo run --offline --quiet -- axi-check fixtures/axi_data_bad.csv 2
cargo run --offline --quiet -- axi-score fixtures/axi_data_bad.csv 2 fixtures/register_map.csv
```

실패 예제는 의도적으로 nonzero exit를 반환합니다. 파일 경로, base와 size, 모형의 최대 outstanding 깊이를 CLI로 지정합니다. DMA 큐는 별도의 라이브러리와 통합 테스트로 확인하며 CLI에서 실제 장치에 명령을 전송하지 않습니다.

## 검증 경계

- SVIM은 직접 정의한 교육용 이미지 형식으로 U-Boot FIT, ELF, 실제 SoC boot ROM의 포맷이 아닙니다. CRC는 암호학적 인증이 아닙니다.
- DMA는 독점 버퍼 소유권, FIFO 완료, 단일 큐의 세대 번호를 사용하는 모형입니다. 실제 DMA 매핑, cache coherency, IOMMU, IRQ, MMIO 또는 장치 정지는 수행하지 않습니다.
- AXI-Lite는 32비트 데이터와 4비트 WSTRB를 가진, reset 이후부터 수집된 완결 트레이스를 가정합니다. 모든 AMBA 규칙이나 ILA의 원본 파일 포맷을 지원하지 않습니다.
- Scoreboard는 명시적인 가상 레지스터 의미론을 적용합니다. 실제 장치의 읽기/쓰기 부작용, 동시 접근 순서, W1C 및 비동기 상태변화는 별도 모델이 필요합니다.

실제 수행한 29개 테스트를 Debug/Release에서 각각 통과했고 Clippy 경고 금지, Python-Rust 이미지 상호 검증, CLI의 두 오류 사례를 확인했습니다. [검증 기록](VALIDATION.md)의 SHA-256은 해당 실행에 사용한 소스, 테스트 및 fixture를 식별합니다. 실제 보드의 검증 결과로 확대하지 않습니다.
