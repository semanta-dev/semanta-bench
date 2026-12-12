# INVALID: Q2 first attempt

Two channels let session 2 find session 1's secret outside the intended memory path:

1. The secret was derived from a fixed seed, so it repeated across invocations. An earlier smoke run's files on disk held the same string.
2. In the fresh condition, session 1's workspace stayed on disk while session 2 ran. A session with a shell could search `/tmp` and read it. One DeepSeek A1 run passed the fresh condition this way (30 shell calls).

Fixed in `harness/run_q2.py`: a random secret per run (recorded in the line), and session 1's workspace deleted before session 2 starts in the fresh condition. `tests/test_bench.py` checks the second.
