#!/usr/bin/env bash
# Run from the repository root under a licensed VCS shell.
set -euo pipefail
mode=${1:-uvm}
seed=${SEED:-1}
trace=${TRACE:-0}
inject=${INJECT:-0}
case "$mode" in sv|uvm) ;; *) echo "usage: bash labs/uvm/run.sh [sv|uvm]" >&2; exit 2 ;; esac
[[ $seed =~ ^[1-9][0-9]{0,8}$ && $trace =~ ^[01]$ && $inject =~ ^[01]$ ]] || {
  echo "SEED=1..999999999, TRACE=0|1, INJECT=0|1 required" >&2
  exit 2
}
for tool in vcs timeout mktemp; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 2; }
done
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
mkdir -p "$root/build/$mode"
run=$(mktemp -d "$root/build/$mode/seed$seed.XXXXXX")
printf 'RUN_DIR=%s\n' "$run"
cd "$run"
printf 'mode=%s\nseed=%s\ntrace=%s\ninject=%s\n' "$mode" "$seed" "$trace" "$inject" > params.txt
opts=()
args=("+ntb_random_seed=$seed")
if [[ $mode == uvm ]]; then opts+=(-ntb_opts uvm-1.2); fi
if [[ $trace == 1 ]]; then args+=(+TRACE); fi
if [[ $inject == 1 ]]; then args+=(+INJECT); fi
cm=line+cond+branch+tgl+assert
vcs -full64 -sverilog -timescale=1ns/1ps -debug_access+all "${opts[@]}" \
  -top "${mode}_top" -cm "$cm" -o simv \
  "$root/labs/apb/apb_regs.sv" "$root/labs/uvm/apb_link.sv" \
  "$root/labs/uvm/model_pkg.sv" "$root/labs/uvm/${mode}_top.sv" \
  2>&1 | tee compile.log
test -x ./simv
timeout 120s ./simv "${args[@]}" -cm "$cm" -cm_name "${mode}_seed$seed" 2>&1 | tee run.log
if [[ $inject == 1 ]]; then
  echo "Negative control. Look for MODEL_MISMATCH at index 6. PASS is forbidden." >&2
  exit 1
fi
grep -Eq '^MODEL count=40 mismatches=0 seen=1111 ' run.log
if [[ $mode == uvm ]]; then
  grep -q 'UVM_LAB_PASS' run.log
  grep -Eq '^[[:space:]]*UVM_ERROR[[:space:]]*:[[:space:]]*0[[:space:]]*$' run.log
  grep -Eq '^[[:space:]]*UVM_FATAL[[:space:]]*:[[:space:]]*0[[:space:]]*$' run.log
else
  grep -q '^SV_LAB_PASS' run.log
fi
if grep -Eq 'MODEL_MISMATCH|^(Fatal|Error)(:|-)' run.log; then exit 1; fi
printf 'CHECKED mode=%s seed=%s\n' "$mode" "$seed" | tee verdict.txt
