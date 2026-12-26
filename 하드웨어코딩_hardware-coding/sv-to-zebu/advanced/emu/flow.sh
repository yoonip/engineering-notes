#!/usr/bin/env bash
# Ubuntu / Bash. Run in the matching vendor shell. Never submit jobs automatically.
set -euo pipefail
base=$(cd "$(dirname "$0")/.." && pwd)
mode=${1:-help}
require() { command -v "$1" >/dev/null || { echo "Missing $1" >&2; exit 2; }; }
require python3
case "$mode" in
    check) require iverilog; require vvp ;;
    vcs|v2vx) require vcs ;;
    compile)
        require zCui
        : "${ZEBU_UTF:?set ZEBU_UTF to the configured absolute project path}"
        [[ $ZEBU_UTF = /* && -s $ZEBU_UTF ]] || { echo 'Invalid UTF' >&2; exit 2; }
        ;;
    run)
        [[ $# = 2 && -d $2 ]] || { echo 'Provide the matching compile folder' >&2; exit 2; }
        src=$(cd "$2" && pwd)
        [[ -f $src/compile.ok && -x $src/simv && -d $src/zcui.work/zebu.work ]] ||
            { echo 'Incomplete build' >&2; exit 2; }
        (cd "$src"; sha256sum -c inputs.sha256; sha256sum -c binary.sha256)
        ;;
    *) echo 'Usage: bash emu/flow.sh check|vcs|v2vx|compile|run [compile-folder]' >&2; exit 2 ;;
esac
[[ ! $base =~ [[:space:]] ]] || { echo "Use a workspace path without spaces" >&2; exit 2; }
mkdir -p "$base/build/emu"
out=$(mktemp -d "$base/build/emu/$mode.XXXXXX")
cd "$out"
printf 'RUN_DIR=%s\n' "$out"
export PROBE_ROOT="$base" PROBE_LIST="$out/sources.f" PROBE_OUT="$out"
files=( "$base"/{core/burst_plan,axi/axi_read_engine,cdc/async_fifo,core/read_path,emu/probe,emu/tb_host}.sv )
printf '%s\n' "${files[@]}" > "$PROBE_LIST"
sha256sum "${files[@]}" "$base/emu/compare.py" > inputs.sha256
case "$mode" in
    check)
        cd "$base"
        iverilog -g2012 -s tb_host -o "$out/check.vvp" core/burst_plan.sv axi/axi_read_engine.sv \
            cdc/async_fifo.sv core/read_path.sv emu/probe.sv emu/tb_host.sv
        cd "$out"
        vvp check.vvp 2>&1 | tee run.log ;;
    vcs|v2vx)
        opts=()
        if [[ $mode = v2vx ]]; then
            opts=(-Xhwcosimtest=v2vx -Xhdl_cosim_dut tb_host.hw)
        fi
        vcs -full64 -sverilog -top tb_host "${opts[@]}" -f "$PROBE_LIST" -o simv 2>&1 | tee compile.log
        ./simv 2>&1 | tee run.log ;;
    compile)
        sha256sum "$ZEBU_UTF" >> inputs.sha256
        zCui -u "$ZEBU_UTF" -c -n -w "$out/zcui.work" 2>&1 | tee compile.log
        test -x simv && test -d zcui.work/zebu.work || { echo 'Check installation layout' >&2; exit 1; }
        sha256sum simv > binary.sha256
        touch compile.ok
        echo "BUILD_READY=$out"
        exit 0 ;;
    run)
        printf '%s\n' "$src" > compile-dir.txt
        cd "$src"
        ./simv "+zebu.work=$src/zcui.work/zebu.work" 2>&1 | tee "$out/run.log" ;;
esac
python3 "$base/emu/compare.py" "$out/run.log"
printf 'CHECKED=%s\n' "$mode" > "$out/trace.ok"
