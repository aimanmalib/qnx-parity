# Parity report: cjson

- Upstream revision: `c859b25da02955fef659d658b8f324b5cde87be3`
- QNX target: `QNX qnx-target 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`
- Linux target: `Linux linux-host 6.8.0-147-generic #147-Ubuntu SMP PREEMPT_DYNAMIC Thu Sep 24 11:33:16 UTC 2026 x86_64 x86_64 x86_64 GNU/Linux`
- Result: **no unexplained difference** (exit 0)

| Class | Tests |
|---|---:|
| qnx-only-fail | 1 |
| missing-on-qnx | 0 |
| both-fail | 0 |
| qnx-only-pass | 0 |
| missing-on-linux | 0 |
| both-pass | 21 |

## qnx-only-fail

| Test | Linux | QNX | Reason |
|---|---|---|---|
| `misc_tests` | pass | fail | platform-difference: Unity test cjson_should_not_follow_too_deep_circular_references calls cJSON_Duplicate on a circular list; cJSON recurses up to CJSON_CIRCULAR_LIMIT (10000) levels before giving up. That depth fits in the 8 MiB main-thread stack a Linux process gets by default, not in the smaller one a QNX 8.0 process starts with, so the program dies with SIGSEGV before the limit is reached. Checked on both systems: on Linux the same binary also crashes under `ulimit -s 512`; on QNX all 30 misc_tests pass when built with -DCJSON_CIRCULAR_LIMIT=1000, and `ulimit -s unlimited` does not change the main-thread stack. |
