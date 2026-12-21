Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip

XDMA 4.2 rev 2 on 7 Series | 64-bit C2H | 1-DW MWr64
====================================================

The question is whether the formatter should end a write on the address
when the 4-DW header already occupies two complete 64-bit beats.

Start with the captured request
-------------------------------
STOCK_REPLAY.txt gives the commands for an unmodified formatter.
This is the shortest path to the failure using recorded input timing.
Expected observation with the investigated version:

  STOCK_REPLAY_COMPLETE R12=MATCH R4=EARLY_LAST_AT_ADDRESS

Use Vivado 2025.2 to generate the IP locally. The four tests run at
module level. No board, driver, privilege change or reboot is required.
This archive contains testbenches and observations. It contains no AMD
generated RTL, bitstream, edited formatter or other author's files.

What to run next
----------------
EDGE_CASES.txt     26 isolated requests derived from a public table.
                   8 early endings in the stock model, 0 in the local one.
MODULE_TESTS.txt   Six-case address/length test and the L/H controls.
                   Includes stock_io.vcd timing and the hardware CSV guide.
STOCK_REPLAY.txt   Captured RQ inputs, signal mappings and replay limits.

The 26-case test uses the same generated formatter as the captured replay.
Its synthetic stimuli, reset and timing are independent. All IDs are local
to their testbench. The recorded local variant is an experiment only.

Check the records without Vivado
--------------------------------
Extract all files together. Use Python 3.10+ with the standard library.

  python3 -I -B check_package.py

This command verifies SHA256SUMS and runs all four evidence checks.
It does not invoke Vivado or simulate RTL. Success means the evidence
is internally consistent, including the recorded hardware failure.
Use the following commands for individual checks.

  python3 -I -B verify_evidence.py
  python3 -I -B review_rq.py
  python3 -I -B make_vectors.py rq_capture.csv stock_vectors.txt
  python3 -I -B check_edges.py

Hardware records
----------------
A4, A4_low, A12  Original formatter on the card, hardware_*.csv.
B4               Locally changed build, same files.
C4, C8, C12, C16 Another stock build, host results in hardware_matrix.csv.
L4, L12, H4, H12 Instrumented launch checks on a local build, followup_*.
R4, R12          Separate local build with RQ taps, rq_*.csv.

A4 had no RQ probe or launch-mode readback. Its 512-514 samples are
independent of the R4 timeline. In R4 the input payload is accepted
at sample 433. The pre-mux formatter models disagree at that edge.
The local hardware's registered final TX shows address at 434 and
data at 435. Sample numbers are local to each capture.

rq_launch.csv records the driver and receive observations. rq_capture.csv
includes the trigger at 384 and extends one sample past the transfer.
Values are hexadecimal except sample numbers and labels. Invalid bus
data is zeroed. The RQ valid tap is the FIFO empty register output,
so logical valid = 1 - rq_valid_raw. For DDR read data use 1 - empty_r.
Control was measured at the pre-mux TX point. Data there is modeled.
The final TX bus was probed directly, with only bit 7 of its keep mask.

rq_replay.csv contains selected results of the longer model replay.
For R4, compare stock only through the first divergent accepted beat.
The public short replay uses an idle prefix, synthetic reset and an
inferred unused RQ TKEEP. The longer replay drove that field to zero.
Both gave the same first difference. Neither predicts what a complete
system would do after divergence. All hardware probes were internal.

See page 3 of the accompanying report for attribution and limits of the
public comparison, and page 6 for the reproduction checklist.

This attribution covers every file in this archive. Each ZIP entry also
carries the contact line in its comment. Measurement and simulator files
are kept byte-for-byte intact so existing tools can read them directly.
