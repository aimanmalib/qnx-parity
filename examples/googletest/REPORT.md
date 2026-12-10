# Parity report: googletest

- Upstream revision: `52eb8108c5bdec04579160ae17225d66034bd723`
- QNX target: `QNX qnx-target 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`
- Linux target: `Linux linux-host 6.8.0-147-generic #147-Ubuntu SMP PREEMPT_DYNAMIC Thu Sep 24 11:33:16 UTC 2026 x86_64 x86_64 x86_64 GNU/Linux`
- Result: **no unexplained difference** (exit 0)

| Class | Tests |
|---|---:|
| qnx-only-fail | 0 |
| missing-on-qnx | 0 |
| both-fail | 1 |
| qnx-only-pass | 0 |
| missing-on-linux | 0 |
| both-pass | 52 |

## both-fail

| Test | Linux | QNX | Reason |
|---|---|---|---|
| `CustomOutputTest::Fails` | fail | fail | — |
