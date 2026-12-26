#!/usr/bin/env bash
set -euo pipefail
mode=${1:-}
seed=${SEED:-17}
wide=${WIDE:-0}
inject=${INJECT:-0}
case "$mode" in
  patterns)  target='PATTERNS_OK left=21 right=21 seen=1111/1111'; fault=WORD_MISMATCH ;;
  registers) target='RAL_OK total=10 rejected=2 forwarded=8'; fault=MIRROR_DIFF ;;
  *) echo 'Usage: bash uvm/run.sh patterns|registers' >&2; exit 2 ;;
esac
if [[ ! $seed =~ ^[1-9][0-9]{0,8}$ || ! $wide =~ ^[01]$ || ! $inject =~ ^[01]$ ]]; then
  echo 'Expected SEED in 1..999999999, INJECT=0|1 and WIDE=0|1' >&2
  exit 2
fi
if [[ $mode == registers && $wide == 1 ]]; then
  echo 'WIDE applies to uvm-patterns only' >&2
  exit 2
fi
for tool in vcs timeout mktemp; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 2; }
done
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
mkdir -p "$root/build/$mode"
out=$(mktemp -d "$root/build/$mode/seed$seed.XXXXXX")
echo "RUN_DIR=$out"
cd "$out"
printf 'mode=%s\nseed=%s\nwide=%s\ninject=%s\n' "$mode" "$seed" "$wide" "$inject" > params.txt
vcs -full64 -sverilog -timescale=1ns/1ps -ntb_opts uvm-1.2 \
  -top "${mode}_top" -o simv \
  "$root/labs/apb/apb_regs.sv" "$root/labs/uvm/apb_link.sv" \
  "$root/uvm/bus_pkg.sv" "$root/uvm/$mode.sv" 2>&1 | tee compile.log
test -x simv
args=("+ntb_random_seed=$seed")
if [[ $inject == 1 ]]; then args+=(+INJECT); fi
if [[ $wide == 1 ]]; then args+=(+WIDE); fi
timeout 120s ./simv "${args[@]}" 2>&1 | tee run.log
if [[ $inject == 1 ]]; then
  if grep -Fq "[$fault]" run.log && ! grep -Fxq "$target" run.log; then
    echo "Detected $fault as intended. This is a negative test." >&2
  else
    echo "Expected $fault without a success marker. Inspect run.log." >&2
  fi
  exit 1
fi
grep -Fxq "$target" run.log
for key in UVM_ERROR UVM_FATAL; do
  grep -Eq "^[[:space:]]*$key[[:space:]]*:[[:space:]]*0[[:space:]]*$" run.log
done
if grep -Eq '^(UVM_(ERROR|FATAL)[[:space:]]+[^ :0]|(Error|Fatal)(:|-))' run.log; then exit 1; fi
printf 'CHECKED mode=%s seed=%s wide=%s\n' "$mode" "$seed" "$wide" | tee verdict.txt
