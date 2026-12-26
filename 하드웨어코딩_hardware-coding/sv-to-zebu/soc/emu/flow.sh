#!/usr/bin/env bash
# soc/에서 작성한 부팅 회로와 호스트를 같은 파일 순서로 준비합니다.
set -euo pipefail                          # 컴파일러가 실패해도 tee가 성공할 수 있습니다.
root=$(cd "$(dirname "$0")/.." && pwd -P) # 호출한 셸의 위치와 무관합니다.
mode=${1:-help}
fail() { echo "$*" >&2; exit 2; }
need() { command -v "$1" >/dev/null || fail "Missing $1"; }
case "$mode" in
    check)   need iverilog; need vvp ;;
    vcs|v2vx) need vcs ;;
    compile)
        need zCui
        [[ ${ZEBU_UTF:-} = /* && -f ${ZEBU_UTF:-} && -s ${ZEBU_UTF:-} ]] ||
            fail "Set ZEBU_UTF to the absolute path of your configured project UTF"
        ;;
    run)
        [[ $# == 2 && -d $2 ]] || fail "Provide the compile folder printed after BUILD_READY="
        src=$(cd "$2" && pwd -P)
        [[ -f $src/compile.ok && -x $src/simv && -d $src/zcui.work/zebu.work ]] ||
            fail "Incomplete build or unsupported installation layout"
        ;;
    *) fail "Usage: bash emu/flow.sh check|vcs|v2vx|compile|run [compile-folder]" ;;
esac
[[ $mode == run || $# == 1 ]] || fail "Unexpected arguments"
# 현장용 목록은 공백 없는 절대 경로를 사용합니다. check에서는 상대 경로를 씁니다.
[[ $mode == check || ! $root =~ [[:space:]] ]] || fail "Use a workspace without spaces"
for tool in make python3 sha256sum mktemp tee; do need "$tool"; done
cd "$root"
make build/design.f cpu-rom                # 패턴 RTL을 만들고 부팅 이미지의 재현성을 확인합니다.
rel=$(mktemp -d "build/emu-$mode.XXXXXX")   # 여러 실행의 로그가 한 파일에 섞이지 않습니다.
out="$root/$rel"
echo "RUN_DIR=$out"
export SOC_ROOT="$root" SOC_LIST="$out/sources.f" SOC_OUT="$out"
files=()
while IFS= read -r file || [[ -n $file ]]; do
    file=${file%$'\r'}                    # Windows에서 체크아웃한 목록도 읽습니다.
    [[ -z $file ]] && continue
    [[ $file == *.sv && $file != /* && -s $file ]] || fail "Invalid RTL source: $file"
    files+=("$file")                       # 빌드 목록의 순서를 그대로 유지합니다.
done < build/design.f
[[ ${#files[@]} == 28 ]] || fail "Expected 28 design files; review the changed build list"
files+=(emu/soc_board.sv emu/tb_host.sv)   # 하드웨어 경계와 시뮬레이션 최상위를 각각 추가합니다.
printf '%s\n' "${files[@]}" > "$rel/relative.f"
for file in "${files[@]}"; do printf '%s/%s\n' "$root" "$file"; done > "$SOC_LIST"
sha256sum "${files[@]}" build/design.f emu/flow.sh emu/compare.py > "$rel/inputs.sha256"
# inputs.sha256는 soc 기준 상대 경로입니다. 계정과 라이선스 정보는 기록하지 않습니다.
case "$mode" in
    check)
        # 상대 경로로 컴파일하면 MSYS 환경에서 네이티브 도구로 한글 경로를 넘기지 않아도 됩니다.
        python3 emu/compare.py --self-test
        for kind in normal FLIP INJECT_RESP; do
            opts=()
            name=run
            if [[ $kind != normal ]]; then
                opts=("-Ptb_host.$kind=1")
                name=$kind
            fi
            iverilog -g2012 -s tb_host "${opts[@]}" -o "$rel/$name.vvp" \
                -f "$rel/relative.f" > "$rel/$name-compile.log" 2>&1 ||
                { tail -n 25 "$rel/$name-compile.log" >&2; exit 1; }
            rc=0
            vvp "$rel/$name.vvp" > "$rel/$name.log" 2>&1 || rc=$?
            if [[ $kind == normal ]]; then
                [[ $rc == 0 ]] || { cat "$rel/run.log" >&2; exit 1; }
                python3 emu/compare.py "$rel/run.log" --exact
            else
                [[ $rc == 1 ]] || fail "Unexpected $kind exit code: $rc"
                python3 emu/compare.py "$rel/$name.log" --case "$kind"
            fi
        done ;;
    vcs|v2vx)
        # 분할 사전 검사는 이 옵션이 지원되는 설치에서만 사용합니다.
        opts=()
        [[ $mode != v2vx ]] || opts=(-Xhwcosimtest=v2vx -Xhdl_cosim_dut tb_host.hw)
        (cd "$out"; vcs -full64 -sverilog -top tb_host "${opts[@]}" -f "$SOC_LIST" -o simv \
            2>&1 | tee compile.log
         ./simv 2>&1 | tee run.log) ;;
    compile)
        # 현장 UTF의 실제 파일 목록, 경계, 클록 설정은 컴파일 보고서에서 확인합니다.
        (cd "$out"
         sha256sum "$ZEBU_UTF" sources.f inputs.sha256 > project.sha256
         zCui -u "$ZEBU_UTF" -c -n -w "$out/zcui.work" 2>&1 | tee compile.log
         [[ -x simv && -d zcui.work/zebu.work ]] || fail "Check simulator and work directory"
         sha256sum simv > binary.sha256)
        sha256sum -c "$rel/inputs.sha256" > "$rel/verify.log"
        (cd "$out"; sha256sum -c project.sha256 >> verify.log)
        printf 'top=tb_host boundary=tb_host.hw\n' > "$out/compile.ok"
        echo "BUILD_READY=$out"
        exit 0 ;;                         # 컴파일 성공만으로 실행 통과를 기록하지 않습니다.
    run)
        # 이전 빌드의 바이너리에 새 소스 결과를 잘못 붙이지 않습니다.
        cmp "$rel/inputs.sha256" "$src/inputs.sha256" || fail "Inputs changed; rebuild"
        cmp "$SOC_LIST" "$src/sources.f" || fail "Source path or order changed; rebuild"
        (cd "$src"; sha256sum -c project.sha256 binary.sha256) > "$out/verify.log"
        printf '%s\n' "$src" > "$out/compile-dir.txt"
        # 일부 설치는 작업 폴더 안의 상대 경로에 의존합니다. 같은 빌드는 한 번에 하나씩 실행합니다.
        (cd "$src"; ./simv "+zebu.work=$src/zcui.work/zebu.work" 2>&1 | tee "$out/run.log") ;;
esac
if [[ $mode != check ]]; then
    # 장비 클록 구현이 달라질 수 있어 주기 수는 별도로 대조합니다.
    python3 emu/compare.py "$rel/run.log"
fi
printf 'CHECKED=%s\n' "$mode" > "$rel/trace.ok"
echo "VERIFIED=$out/trace.ok"
