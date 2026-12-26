# 06. 자동화·증거 관리·버그 리포트 — 실무에서 재현 가능한 결과 만들기

[목차](README.md) · [배치 실행](run_all.py) · [검증 기록](09-verified-results.md)

## 1. Validation plan: 기능을 테스트로 변환

| Requirement ID | 시험 조건 | 판정 기준 | 증거 |
| --- | --- | --- | --- |
| BOOT-01 | cold boot, 지정 이미지/strap | 지정 checkpoint 및 boot 완료 | UART, image hash |
| PCIE-01 | 지정 link rate/lane | 기대 enum/driver 및 negotiated state | lspci, sysfs |
| DMA-01 | 승인 크기, offset/direction | exact payload 및 completion before deadline | first mismatch, IRQ, logs |
| SER-01 | 지정 PRBS/rate/channel | lock, errors 및 요구 BER 기준 | actual bits/errors |
| PWR-01 | 지정 workload/rail | power/thermal spec 및 correctness | synchronized V/I, logs |
| REC-01 | 승인 warm reset/timeout | safe state 및 요구 회복 | reset event, post-test |

여기서 구체적인 deadline, BER, 전압, frequency를 임의로 정하지 않는다. 제품 spec에서 받아 plan revision과 함께 고정한다. 한 항목에 기능·성능·전력 기준이 여러 개면 각각 판정하고 최종 결합 rule을 정의한다.

## 2. Test matrix와 coverage

길이(1/63/64/65/4095/4096/4097/최대 지원), alignment, direction, queue depth, link, cold/warm, workload, temperature, firmware/driver revision, board revision, sample unit을 축으로 정의한다. 모든 조합이 현실적으로 가능하지 않으면 mandatory boundary, risk-based sampling, unsupported condition, pairwise/DOE, full sweep를 구분하고 제외 근거를 남긴다. executed/required coverage denominator를 기록하며 미실행을 PASS로 채우지 않는다.

## 3. Host CI와 HIL lab을 분리하는 구조

~~~mermaid
flowchart LR
  G["Versioned source + plan"] --> C["Host CI: compile · unit · static · model"]
  C --> A["Immutable artifacts + checksums"]
  A --> Q["Lab reservation + identity + safety"]
  Q --> H["Authorized physical tests"]
  H --> R["Raw log / waveform / telemetry"]
  R --> J["Verdict + first failure + review"]
~~~

Host CI는 GCC/Clang, sanitizer, unit tests, parser/reference, simulation을 수행할 수 있다. HIL은 보드/프로브/serial/계측기와 권한, exclusive resource lock, remote recovery, approved image, electrical limits가 필요하다. 공개 repo의 임의 외부 pull request 코드를 self-hosted lab runner에서 실행하지 않는다. credential과 board 제어는 최소 권한·격리 환경에 둔다.

## 4. 실제 한 번에 실행하는 코드

~~~bash
python3 run_all.py run-002
~~~

run_all.py는 2개 compiler의 version 조회, 6개 빌드 및 실행, sanitizer 빌드 및 실행, Python unit test를 총 17단계로 기록한다. 새로운 폴더만 사용한다. 빌드가 실패하면 해당 실행을 BLOCKED로 기록한다. stdout/stderr는 별도 파일이며 command/returncode/reason/elapsed가 JSON에 남는다. subprocess timeout 시 부분 출력을 보존한다. 재시도는 하지 않는다. direct child timeout만 처리하므로 모든 descendant나 실제 hardware process의 cleanup을 보장하는 general HIL runner는 아니다.

~~~bash
python3 - <<'PY'
import hashlib, json
from pathlib import Path
root=Path("run-002")
manifest=json.loads((root/"sha256.json").read_text())
for name, expected in manifest.items():
    got=hashlib.sha256((root/name).read_bytes()).hexdigest()
    if got!=expected:
        raise SystemExit("hash mismatch: "+name)
print("all recorded files match")
PY
~~~

위 검증 예는 run_all.py가 생성한 신뢰 가능한 로컬 manifest의 flat filenames를 전제로 한다. 외부에서 온 manifest는 경로 순회/symlink 및 서명을 별도로 검증한다. SHA256은 파일 무결성이고 데이터 진실성/측정 정확도는 별도이다.

## 5. Evidence schema

~~~json
{
  "schema_version": 1,
  "run_id": "demo-001",
  "test_id": "DMA-01",
  "plan_revision": null,
  "evidence_level": "FPGA_HW",
  "status": "NOT_RUN",
  "expected": {"bytes": 4096, "mismatches": 0},
  "observed": null,
  "hardware": {"board_revision": null, "unit_alias": null},
  "software": {"commit": null, "kernel": null, "bitstream_sha256": null},
  "tool_versions": {},
  "conditions": {},
  "artifacts": [],
  "first_failure": null,
  "cleanup": "NOT_RUN"
}
~~~

예시는 실제 결과가 아니다. PASS는 실행했고 모든 요구사항을 충족했을 때만 사용한다. FAIL은 명시적인 불일치, BLOCKED는 환경/권한/의존성 부족, NOT_RUN은 미실행, SKIP은 사전 정의된 적용 제외이다. 통계 분석 성공(프로그램 exit 0)과 제품 시험 PASS를 분리한다. 실제 report에는 tool output units, timestamps/time base, artifact provenance, expected coverage도 추가한다.

## 6. 데이터 분석에서 가장 많이 하는 실수

| 문제 | 잘못된 처리 | 올바른 접근 |
| --- | --- | --- |
| timeout | 데이터 삭제 후 p99 계산만 보고 | 전체 요청수/timeout 분리, 성공 percentile 명시 |
| counter 감소 | 무조건 0 또는 증가로 간주 | wrap width/epoch/reset 확인 |
| capture gap | 연속 sample인 것처럼 검사 | gap 검출, 불완전 판정 |
| shmoo 미측정 | 색깔을 PASS로 채움 | expected grid와 join, BLOCKED/NOT_RUN |
| power | avg V × avg I | time-aligned V×I 및 integration |
| zero errors | BER=0이라고 씀 | 실제 bits 및 통계 상한 |
| log 수집 실패 | 하드웨어가 정상이라 가정 | 관측 불능/BLOCKED |
| flaky test | 재시도 성공만 보존 | 최초 실패와 후속 실행 별도 ID |

## 7. 원격 실험실과 장비 운영

labgrid, LAVA, OpenHTF, pytest, PyVISA, TestStand 등은 resource 관리와 test orchestration에 활용할 수 있다. 도구 자체가 전원 안전, 허용되는 register 접근, 검사기의 정확성을 만들어 주지는 않는다.

실제 흐름: resource acquire → identity check → image hash check → approved setup → baseline → test → capture → verdict → cleanup → release. 실패 시 최초 상태를 보존하고 안전한 recovery 절차를 적용한다. 프로세스 kill만으로 출력이 꺼지거나 DMA가 멈췄다고 가정하지 않는다. physical interlock/limit 및 장비 watchdog가 필요한 시험을 구분한다.

## 8. Windows PowerShell: 원격 결과 회수

~~~powershell
$Remote = "validation-host"
$RunId = "run-002"
$Out = Join-Path $PWD $RunId
if (Test-Path -LiteralPath $Out) { throw "Existing run directory" }
New-Item -ItemType Directory -Path $Out | Out-Null
$Source = "{0}:~/validation/{1}/report.json" -f $Remote,$RunId
scp $Source $Out
if ($LASTEXITCODE -ne 0) { throw "scp failed" }
Get-FileHash -Algorithm SHA256 (Join-Path $Out "report.json")
~~~

사용자가 관리하는 SSH host/path에 맞게 설정한다. manifest와 원격 hash를 비교하고 token/SSH key/serial/customer data를 공개 repo에 올리지 않는다. 이 예시는 물리 장비에서 자동 실행하지 않았다.

## 9. 실제 버그 리포트 작성 양식

~~~text
Title: [subsystem] observable failure under defined condition
Environment: board revision, image/commit, tool versions
Expected: requirement ID and exact expected result
Observed: first failure and raw output
Reproduction: minimal steps, prerequisites, frequency of occurrence
Controls: known-good baseline, one-variable A/B test
Evidence: log/waveform/register snapshot and hash
Suspected cause: hypothesis, supporting and contradicting evidence
Recovery: safe state, workaround, impact
Request: maintainer confirmation / clarification / proposed fix
~~~

공급사 공식 자료의 문제를 발견했을 때 revision/line/RTL/configuration을 특정한다. official issue 여부, user configuration 오류, toolchain mismatch, test oracle error, design bug를 구분한다. maintainer의 답변이 공식 인정/수정과 동일하지 않을 수 있으므로 원문과 issue 상태를 함께 기록한다. 공개 자료로 재현 가능한 최소 코드만 제출한다.

## 10. Review gate

1. 요구사항이 사양에 맞는가? 2. 정상/오류 주입에서 oracle이 동작하는가? 3. 실제 하드웨어/모델 수준을 구분했는가? 4. 최초 실패가 보존됐는가? 5. raw evidence가 실제 있는가? 6. 버전 및 checksum이 일치하는가? 7. 위험한 상태 변경이 통제됐는가? 8. 결과의 한계와 남은 시험을 명시했는가?

공식 자료: [Python subprocess](https://docs.python.org/3/library/subprocess.html), [pytest](https://docs.pytest.org/), [labgrid](https://labgrid.readthedocs.io/), [LAVA](https://docs.lavasoftware.org/), [GitHub Actions](https://docs.github.com/actions), [OpenHTF](https://github.com/google/openhtf).

실제 CI workflow는 자동 등록하지 않았다. 직접 실행 가능한 host batch 및 evidence unit tests를 확인하고 결과를 기록했다.
