#!/usr/bin/env bash
# soc 폴더에서 시작합니다. VCS가 설정되어 있어야 실제 시뮬레이션을 수행합니다.
set -euo pipefail                                                # 컴파일 실패를 tee의 성공 코드가 가리지 않게 합니다.
mode=${1:-normal}                                                # 인수가 없으면 정상 회귀만 수행합니다.
case "$mode" in normal|negative) ;; *) echo 'Use normal or negative' >&2; exit 2 ;; esac
command -v vcs >/dev/null || { echo 'VCS with UVM 1.2 required' >&2; exit 2; }
command -v timeout >/dev/null || { echo 'GNU timeout required' >&2; exit 2; }
root=$PWD                                                       # 아래에서 작업 디렉터리를 전환하므로 원래 위치를 잡습니다.
[[ -s build/design.f && -f dv/soc_uvm.sv ]] || { echo 'Run make uvm from soc' >&2; exit 2; }
[[ ! $root =~ [[:space:]] ]] || { echo 'Use a working path without spaces' >&2; exit 2; }
run=$(mktemp -d "$root/build/vcs.XXXXXX")                        # 지난 실행의 잔여 파일을 새 판정에 사용하지 않습니다.
printf 'SOC_VCS_DIR=%s\n' "$run"                               # 정상·결함 로그의 실제 위치를 알려 줍니다.
while IFS= read -r source || [[ -n $source ]]; do                # 단일 경로를 한 줄에 하나씩 읽습니다.
    source=${source%$'\r'}                                      # Windows에서 복사한 목록의 CR 문자를 제거합니다.
    [[ -n $source && $source != \#* ]] || continue               # 빈 줄과 설명은 소스 경로가 아닙니다.
    [[ $source = /* ]] || source="$root/$source"                 # 바뀐 작업 디렉터리에서도 같은 RTL을 읽어야 합니다.
    [[ -f $source ]] || { echo "Missing source $source" >&2; exit 2; }
    printf '%s\n' "$source" >> "$run/design.f"                  # 설계 목록의 원래 순서를 유지합니다.
done < build/design.f
cd "$run"                                                       # 컴파일 부산물을 모두 한 실행 폴더에 둡니다.
vcs -full64 -sverilog -timescale=1ns/1ps -ntb_opts uvm-1.2 \
    -top soc_uvm_top -f design.f "$root/dv/soc_uvm.sv" -o simv 2>&1 | tee compile.log

run_case() {
    local name=$1 marker=$2 rc=0                                # 판정할 시나리오와 기대한 최초 결함을 한 쌍으로 받습니다.
    shift 2                                                     # 나머지는 시뮬레이터의 플러스 인수입니다.
    timeout 180s ./simv "$@" > "$name.log" 2>&1 || rc=$?         # 테스트벤치의 설계 시간 감시와 별개로 실제 시간도 제한합니다.
    cat "$name.log"                                             # 로그 원본은 실행 디렉터리에 보존합니다.
    if [[ -z $marker ]]; then
        [[ $rc == 0 ]]                                          # 실행기 자체의 실패가 없어야 합니다.
        grep -Eq '^SOC_UVM_PASS checked=39 rejected=6 waited=[1-9][0-9]* goals=ff[[:space:]]*$' "$name.log"
        grep -Eq 'UVM_ERROR[[:space:]]*:[[:space:]]*0[[:space:]]*$' "$name.log"
        grep -Eq 'UVM_FATAL[[:space:]]*:[[:space:]]*0[[:space:]]*$' "$name.log"
    else
        [[ $rc -lt 124 ]]                                       # 시간 초과, 명령 실행 실패 및 강제 종료는 검출 근거가 아닙니다.
        grep -Eq "UVM_FATAL .*\[$marker\]" "$name.log"           # 해당 결함의 보고 ID를 요구합니다.
        if grep -q '^SOC_UVM_PASS ' "$name.log"; then exit 1; fi # 성공과 실패가 함께 나오면 판정을 보류합니다.
    fi
    printf 'CHECKED %s\n' "$name"
}
run_case normal ''                                              # 원본 회귀가 통과한 실행 파일에서만 변형을 시험합니다.
if [[ $mode = negative ]]; then
    run_case data RD_DATA +MUTATE_DATA                          # 읽기 ID의 최하위 비트 반전
    run_case error ERR_FLAG +MUTATE_ERROR                       # 주소 해석 오류 누락
    run_case drop PENDING +MUTATE_DROP                          # 마지막 완료 이벤트 누락
fi
