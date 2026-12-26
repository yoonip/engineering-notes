#!/usr/bin/env bash
# Run from advanced/ after make closure. Keep compile products for diagnosis.
set -euo pipefail
case "$1" in normal|poison) ;; *) exit 2 ;; esac
command -v vcs >/dev/null || { echo "VCS + UVM 1.2 required" >&2; exit 2; }
root=$PWD
dir=$(mktemp -d "$root/build/dv.XXXXXX")
printf 'REPLAY_DIR %s\n' "$dir"
cp build/dv.trace "$dir/input.trace"
cd "$dir"
vcs -full64 -sverilog -timescale=1ns/1ps -ntb_opts uvm-1.2 \
    -top replay_top -o simv "$root/dv/replay.sv" 2>&1 | tee compile.log
args=(+TRACE_FILE=input.trace "+ntb_random_seed=${SEED:-17}")
if [[ $1 == poison ]]; then args+=(+POISON); fi
rc=0
timeout 120s ./simv "${args[@]}" >run.log 2>&1 || rc=$?
cat run.log
if [[ $1 == poison ]]; then
    [[ $rc -lt 124 ]]
    grep -Eq 'UVM_FATAL .*\[M_VALUE\].*epoch=1 row=21 id=0 ' run.log
    ! grep -q '^REPLAY_OK ' run.log || exit 1
    echo 'PASS POISON rejected by M_VALUE'
else
    [[ $rc == 0 ]]
    grep -q '^REPLAY_OK ar=9 cancelled=1 retired=8 beats=16' run.log
    grep -Eq 'UVM_ERROR[[:space:]]*:[[:space:]]*0[[:space:]]*$' run.log
    grep -Eq 'UVM_FATAL[[:space:]]*:[[:space:]]*0[[:space:]]*$' run.log
    echo 'PASS UVM_REPLAY'
fi
