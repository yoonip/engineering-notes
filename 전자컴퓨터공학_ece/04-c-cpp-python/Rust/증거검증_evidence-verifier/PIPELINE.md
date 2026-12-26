# 실제 실행 로그 기반 통합 검증 파이프라인

[증거 검사기](README.md) · [ELF·PCIe 분석기](../바이너리분석_binary-inspection/README.md) · [실행 스크립트](tools/run_pipeline.py) · [관측 결과](PIPELINE-VALIDATION.md)

합성 로그를 직접 만들어 해시만 대조하는 검증에서 더 나아가, 실제 ELF 및 PCIe 분석 CLI를 실행하고 그 stdout/stderr와 종료 코드를 수집하여 결과 manifest를 생성합니다. PCIe 입력 자체는 여전히 합성 덤프입니다. 네 개의 시험은 모두 실제 프로세스를 실행한 소프트웨어 검증입니다.

## 계층

```mermaid
flowchart LR
    A[Independent C linker / Python fixtures] --> B[ELF and PCIe CLI]
    B --> C[Python runner]
    D[Required test plan and expected exit codes] --> C
    C --> E[stdout/stderr evidence]
    C --> F[Result manifest]
    E --> G[Rust SHA-256 and coverage audit]
    F --> G
    D --> G
    G --> H[Machine-readable report]
```

## 시험 계획

| 시험 ID | 실제 명령의 기대 종료 | 추가 확인 |
|---|---:|---|
| ELF_LOAD | 0 | LOAD 출력 |
| PCI_STABLE | 0 | STATUS Pass |
| PCI_REGRESSION | 1 | FAIL new correctable AER status |
| PCI_MISSING | 2 | INCOMPLETE AER snapshot missing |

여기서 시험의 PASS는 도구가 기대된 정상 또는 오류 판정을 수행했다는 뜻입니다. PCI_REGRESSION의 입력은 의도적으로 FAIL해야 시험 자체가 PASS입니다. 실제 PCIe 장치가 정상이라는 의미가 아닙니다.

## 실행 및 구현

Python의 subprocess.run에 인자 목록을 전달하며 shell interpolation을 하지 않습니다. 각 명령은 30초 제한으로 한 번만 실행합니다. 기대 종료 코드와 출력 marker를 함께 확인합니다. 프로세스 실행 오류나 timeout은 ERROR로 기록합니다. 실제 출력과 기대/관측 exit code, 실행 인자를 파일에 남긴 후 Python hashlib로 SHA-256을 계산합니다. Rust 감사기가 그 결과의 시험 집합과 파일 길이 및 해시를 독립적으로 다시 검사합니다. 이 구현은 사용자가 지정한 신뢰된 실행 파일과 작은 로컬 fixture의 출력을 전제로 합니다. 출력 크기는 프로세스가 완료된 뒤 검사하므로 비신뢰 실행 파일의 메모리 사용을 제한하는 sandbox는 아닙니다.

## 재현

이 문서의 상위 Rust 폴더에서 실행합니다. UTF-8 경로를 지원하는 Linux 환경과 GNU C 컴파일러, Python 3, Rust/Cargo가 필요합니다.

```bash
inspect="바이너리분석_binary-inspection"
audit="증거검증_evidence-verifier"
cargo build --offline --release --manifest-path "$inspect/Cargo.toml"
cargo build --locked --release --manifest-path "$audit/Cargo.toml"
work=$(mktemp -d)
cc -std=c17 -Wall -Wextra -Wpedantic -Werror -no-pie "$inspect/fixtures/sample.c" -o "$work/sample64"
python3 "$audit/tools/run_pipeline.py" \
    --output "$work/run" --run-id "local-demo" \
    --inspector "$inspect/target/release/rust_binary_inspection" \
    --verifier "$audit/target/release/rust_evidence_verifier" \
    --fixture-generator "$inspect/tools/generate_fixtures.py" \
    --elf "$work/sample64"
cat "$work/run/audit.json"
```

생성 디렉터리에는 plan.json, results.json, evidence/*.log, audit.json, audit.stderr, 합성 PCIe 입력 파일이 들어 있습니다. 동일한 출력 디렉터리를 다시 사용하면 덮어쓰지 않고 실패합니다. 실행된 검사의 evidence_verified 값은 실제 증거 파일의 일치를 뜻합니다. 사용자가 제출한 계획이나 결과를 암호학적으로 인증하는 것은 아닙니다.

## 검증된 결과와 실무 한계

2026-12-26 실제 GitHub Actions에서 네 명령의 결과를 수집하고 Rust 감사기가 네 파일을 검증했습니다. 이후 PCI_STABLE.log의 마지막 바이트를 반전하고 기존 manifest로 재감사하자 INVALID 및 종료 코드 3을 반환했습니다. 원본 로그를 고의 변경한 부정 실험은 별도의 일회성 검증 환경에서 수행했습니다. 실제 장치 시험에는 동일한 실행 경로에 별도의 하드웨어 수집기, 장치 ID, 펌웨어/비트스트림 해시, 테스트 조건, 신뢰된 증거 보관 정책을 연결해야 합니다.
