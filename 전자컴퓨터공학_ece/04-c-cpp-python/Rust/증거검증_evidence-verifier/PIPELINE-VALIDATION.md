# 통합 실행 증거 검증 | 2026-12-26

Ubuntu 24.04 x86-64, rustc 1.100.1에서 기존 분석기 및 증거 검사기를 Release로 빌드하고 Python 실행기로 실제 명령 출력과 해시를 수집했습니다.

```text
ACTUAL_EVIDENCE_VERIFIED ELF_LOAD
ACTUAL_EVIDENCE_VERIFIED PCI_STABLE
ACTUAL_EVIDENCE_VERIFIED PCI_REGRESSION
ACTUAL_EVIDENCE_VERIFIED PCI_MISSING
INTEGRATED_PIPELINE_PASS 4
"status": "PASS",
"required": 4,
"passed": 4,
INVALID DigestMismatch("PCI_STABLE.log")
ACTUAL_LOG_MUTATION_REJECTED
```

네 명령의 기대 종료 코드와 marker를 검사하고 실제 생성한 manifest의 각 증거 파일을 Rust가 확인했습니다. 변경 실험에서는 기존 manifest를 수정하지 않고 로그의 한 바이트만 반전했습니다. 종료 코드 3 및 정상 보고서 미출력을 확인했습니다. PCIe 입력은 합성 fixture이며 실제 하드웨어 검증 결과가 아닙니다.

실행 스크립트 SHA-256:

```text
27e19a320c69b7a2f5636592960fcec70bf240b0b948d48c0e616affde4f7e52  tools/run_pipeline.py
```

원본 검증 로그에 있는 내부 작업 경로는 공개하지 않았습니다. 스크립트 및 기존 검증본의 소스는 그대로 보존합니다.
