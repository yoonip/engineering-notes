# Public-source and prior-report comparison

Yoon Il Pyung | dlfvud777@naver.com | https://github.com/yoonip

Review date: 29 December 2026. No claim of first discovery is made.

The seven archived vendor files match public xilinx_v2025.2 Git blobs. The ISR and example were compared across eight 2025.2 through 2026.2/release/master references. After removal of comments and whitespace, the recorded comparisons found the same ordered 872 ISR and 1,015 example C tokens. The reviewed current source is pinned to commit 5aebf0defbccabe8ba3b46ed937a045a7059decb:

https://github.com/Xilinx/embeddedsw/tree/5aebf0defbccabe8ba3b46ed937a045a7059decb/XilinxProcessorIPLib/drivers/uartps

This is source comparison only. It is not a new hardware trial, preprocessed-build comparison or guarantee of identical machine code on newer releases. Exact references are in upstream_versions.json.

The bounded search reviewed 23 distinct public issues, 3 pull requests and 64 distinct commit-search results, with additional AMD forum/documentation searches. Eleven issue/PR search terms and five commit-search terms were used in the underlying review. It did not identify an exact same-request, same-IRQ duplicate RECV_DATA report or correction. It cannot exclude an internal ticket, unindexed report, alternative terminology or unpublished patch.

Related records are distinct: https://github.com/Xilinx/embeddedsw/issues/220 (timeout units), https://github.com/Xilinx/embeddedsw/issues/243 (missing SENT notification), https://github.com/Xilinx/embeddedsw/issues/245 (unused overrun event), issues 143/253/286 (interrupt mapping or wait behavior), and issue 29 / PR 27 (older extra FIFO-byte handling). They are not treated as the same issue.

An explicit once-per-request completion guarantee was not established. The maintainer request therefore asks whether the observed notification sequence is intended and whether the candidate is appropriate. Novelty and defect classification remain unconfirmed.

