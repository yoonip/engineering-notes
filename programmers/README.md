# 프로그래머스 풀이 | Programmers solutions

## 언어별 풀이

| 분류 | 목록 |
|---|---|
| C | [C 풀이](C/README.md) |
| C++ | [C++ 풀이](C%2B%2B/README.md) |
| Python | [Python 풀이](Python/README.md) |

[레벨 0~4 C·C++ 채점과 게시 확인](CC_VERIFICATION.md) · [레벨 5 C·C++ 채점과 게시 확인](LEVEL5_VERIFICATION.md)

## 다른 언어의 독립 실행 연습

[Rust 풀이 및 검증](../전자컴퓨터공학_ece/04-c-cpp-python/Rust/README.md)은 자체 문제와 실제 컴파일러 검증을 보관합니다. 프로그래머스의 제출·채점 기록에는 포함하지 않습니다.

## 알고리즘 유형별 학습

[유형별 학습과 연습문제](유형별학습_algorithm-patterns/README.md)에서 구현·자료구조·완전 탐색·백트래킹·그리디·BFS·DFS·DP·그래프·문자열·수학과 심화 기법을 읽을 수 있습니다. 적용 조건과 정당성, 예제 추적, 반례, C·C++·Python의 구현 비용과 실제 모형을 함께 설명합니다.

[유형별 문제 찾기](유형별학습_algorithm-patterns/연습문제_problem-index.md)는 중복 문제 번호를 합쳐 기존 언어별 보관 풀이로 연결합니다. 비교용 코드와 미완료 시도는 해당 언어의 통과 기록과 구분합니다.

## 레벨별 제출 기록

레벨별 목록에서는 Python 풀이와 SQL 등 다른 언어의 제출 자료를 함께 찾으실 수 있습니다. Python만 보려면 [Python 레벨별 목록](Python/README.md)을 이용하시면 됩니다.

제출 코드, 줄별 문법 설명, 풀이 원리와 채점 기록을 모았습니다. 사이트의 과거 제출 결과와 로컬 검증을 구분하며, 통과한 코드와 미완료 시도는 별도로 보관합니다. 사이트 목록과 대조한 시점과 범위는 [보관 범위](COVERAGE.md)에 있습니다.

| 난이도 / Level | 보관 언어 / Languages |
|---|---|
| [Level 0](level0/README.md) | Python3 |
| [Level 1](level1/README.md) | Python3 · MySQL |
| [Level 2](level2/README.md) | Python3 · MySQL · C++ |
| [Level 3](level3/README.md) | Python3 · MySQL · C++ |
| [Level 4](level4/README.md) | Python3 · MySQL · C++ |
| [Level 5](level5/README.md) | Python3 · MySQL |

[알고리즘별 설명](ALGORITHMS.md) · [보관 범위와 확인 결과](COVERAGE.md) · [검증 기록](VALIDATION.md) · [전체 검색 목록](all_problems.json)

## 자료를 읽는 방법

레벨 2~4의 상세 풀이에는 입력 조건, 알고리즘 선택, 정답이 되는 이유, 기본·대안 코드, 시간·공간 비용, 예제와 검증 코드가 있습니다. 설명은 한국어와 영어로, 코드 주석은 한국어로 적었습니다. [상세 풀이 목록](catalog.json)과 [검증 실행 방법](VALIDATION.md)에서 확인할 수 있습니다.

레벨 0·1과 레벨 5의 제출 자료에는 실행 코드 아래에 동일한 코드 전체를 주석 처리해 각 줄의 문법과 목적을 한국어로 적었습니다. 문제별 README에서도 코드와 풀이를 바로 읽을 수 있습니다. [기존 제출 자료](recent_submissions.json)와 [과거 제출 내역에서 가져온 원본](historical_submissions.json)은 출처를 구분해 보관했습니다.

목록의 `solution_sha256`와 `archive_source_sha256`는 현재 보관 파일의 해시입니다. 주석을 수정한 경우 이전 해시는 `saved_annotation_source_sha256` 또는 `saved_archive_source_sha256`로 남깁니다. `grading.json`과 원본 제출 파일은 당시 기록을 유지하므로, 현재 설명의 수정일을 새 채점일로 읽지 않습니다.

과거 제출본 86개는 사이트 ‘제출 내역’에서 Python3 정답 100/100을 확인하고 가져왔습니다. `submitted_original.py`는 원본이고, `solution.py`는 기존 주석과 빈 줄을 정리한 실행 코드에 줄별 설명을 덧붙인 파일입니다. 두 파일의 실행 구문 AST가 같고 공개 예제 197개를 각각 실행한 결과도 같습니다. 같은 이름의 함수가 여러 번 정의된 원본은 정의 순서를 유지하고 마지막 함수가 쓰이는 이유를 설명했습니다. 이 주석본을 사이트에 새로 제출한 것은 아닙니다.

레벨 0·1은 [사이트 전체 목록](level0_1_catalog.json)과 문제 번호를 대조해 누락과 중복이 없는지 확인했습니다. 빈칸 채우기·한 줄 수정 형식의 16문제는 당시 제출 형식과 학습용 전체 주석본을 구분했습니다.

기존 Python 레벨 5 자료는 일부 문제의 통과 코드만 보관하고 있습니다. C·C++ 레벨 5는 각 언어에서 지원하는 문제를 [별도 목록](LEVEL5_VERIFICATION.md)으로 연결합니다. [문자열과 알파벳과 쿼리](Python/level5/attempts/389632/README.md)는 Python 구현별 부분 통과 기록과 시간 초과 원인을 따로 정리했습니다. 이 시도는 통과 코드로 표시하지 않습니다. 풀이를 보관하지 않은 문제까지 완료한 목록은 아닙니다.

## English

The archive separates accepted submissions from incomplete attempts. Saved website grades, source provenance and local checks are documented separately. The Level 0–1 archive was matched by ID against the site's unfiltered listing at the time of collection; this does not establish coverage of future additions.

The detailed Level 2–4 study notes include conditions, algorithm choice, correctness reasoning, primary and alternative implementations, complexity, examples and executable checks. Explanations are in Korean and English; code comments are in Korean. Their [catalog](catalog.json) and [validation record](VALIDATION.md) describe the checks.

The Level 0–1 and Level 5 submission notes contain executable code followed by an exact commented copy with Korean syntax and purpose notes. Their README files include the code and method explanations. The [earlier archived entries](recent_submissions.json) and [historical submissions](historical_submissions.json) retain separate provenance records.

The catalogs' `solution_sha256` and `archive_source_sha256` identify the current archived files. When annotations change, the previous hashes remain as `saved_annotation_source_sha256` or `saved_archive_source_sha256`. Original submissions and `grading.json` retain their historical contents; an annotation update is not a new judge submission.

The 86 historical Python submissions were copied from accepted 100/100 entries in the website submission history. Original source files are preserved. Annotated copies retain the same executable AST and passed 197 public examples against the originals, for 394 executions. Repeated function definitions retain their original order, with the final binding explained. The annotated copies were not resubmitted. Sixteen restricted-editing exercises distinguish their original submission format from the complete study copies.

The existing Python Level 5 archive is partial. The separate [Level 5 C/C++ record](LEVEL5_VERIFICATION.md) covers the supported problems in those languages. Its [failed Python attempt](Python/level5/attempts/389632/README.md) has a separate timeout analysis and is not marked as accepted. Problems without an archived solution are not presented as completed.

[Coverage](COVERAGE.md) · [All accepted problems](all_problems.json) · [Level 0–1 site catalog](level0_1_catalog.json)

## Python 레벨 5 재풀이

위에서 일부 문제만 보관했다고 설명한 Python 레벨 5 자료는 이전 보관 목록입니다. 2026년 10월 24일 지원 문제 재풀이는 [별도 채점·보존 기록](<Python/LEVEL5_REVISIT.md>)과 [문제별 목록](<Python/level5/revisit_20261024/README.md>)에 연결합니다. 지원 문제 14개 중 정답 13개, 실패 5회 후 중단 1개입니다. 실제 제출은 총 18회이며 실패 결과는 5회입니다.

The earlier partial Python Level 5 archive is preserved. The separate [2026-10-24 revisit record](<Python/LEVEL5_REVISIT.md>) covers 14 supported problems: 13 passed, and one was stopped after five failed attempts.
