#!/usr/bin/env bash
# Run in a shell initialized for the matching Synopsys release.
set -euo pipefail
mode=${1:-help}
book=$(cd "$(dirname "$0")/.." && pwd)
case $mode in
  vcs|v2vx) command -v vcs >/dev/null || { echo 'Missing vcs' >&2; exit 2; } ;;
  compile)
    command -v zCui >/dev/null || { echo 'Missing zCui' >&2; exit 2; }
    : "${ZEBU_UTF:?Provide an absolute path to a configured project UTF}"
    [[ $ZEBU_UTF = /* && -s $ZEBU_UTF ]] || { echo 'Missing project UTF' >&2; exit 2; } ;;
  run)
    [[ $# == 2 && -d $2 ]] || { echo 'Provide the compile directory' >&2; exit 2; }
    from=$(cd "$2" && pwd)
    test -f "$from/compile.ok" && test -x "$from/simv" &&
      test -d "$from/zcui.work/zebu.work" || { echo 'Incomplete build' >&2; exit 2; }
    ;;
  *) echo 'Usage: bash emulation/flow.sh vcs|v2vx|compile|run [compile-directory]' >&2; exit 2 ;;
esac
mkdir -p "$book/build/bridge"
out=$(mktemp -d "$book/build/bridge/$mode.XXXXXX")
printf 'RUN_DIR=%s\n' "$out"
cd "$out"
export RTL_DIR="$book/labs/apb" TB_DIR="$book/emulation" OUT_DIR="$out"
if [[ $mode = run ]]; then
    printf '%s\n' "$from" > compile-dir.txt
    # Keep the build as the working directory for installations with relative IP paths.
    cd "$from"
    "$from/simv" "+zebu.work=$from/zcui.work/zebu.work" 2>&1 | tee "$out/run.log"
else
    printf '%s\n' "$RTL_DIR/apb_regs.sv" "$TB_DIR/tb_bridge.sv" > sources.f
    sha256sum "$RTL_DIR/apb_regs.sv" "$TB_DIR/tb_bridge.sv" > sources.sha256
    if [[ $mode = compile ]]; then
        sha256sum "$ZEBU_UTF" > project.sha256
        zCui -u "$ZEBU_UTF" -c -n -w "$out/zcui.work" 2>&1 | tee compile.log
        test -x ./simv
        test -d zcui.work/zebu.work
        touch compile.ok
        printf 'BUILD_READY=%s\n' "$out"
        exit 0
    fi
    flags=()
    if [[ $mode = v2vx ]]; then
        flags=(-Xhwcosimtest=v2vx -Xhdl_cosim_dut tb_bridge.dut)
    fi
    vcs -full64 -sverilog -top tb_bridge "${flags[@]}" -f sources.f -o simv 2>&1 | tee compile.log
    test -x ./simv
    ./simv 2>&1 | tee run.log
fi
python3 "$book/emulation/compare.py" "$out/run.log"
printf 'TRACE_CHECKED=%s\n' "$mode" | tee "$out/trace.ok"

