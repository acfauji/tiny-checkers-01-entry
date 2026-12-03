# Tiny Checkers 01 entry

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/acfauji/tiny-checkers-01-entry/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/acfauji/tiny-checkers-01-entry/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)

Checkers engine in ≤4 KB of Python for the make.fun tiny-checkers-01-run-20261201 bounty.

## Run
Python 3.13, standard library only. The contest harness supplies `MAKEFUN_ENV_URL`:
```sh
python3 -P -s main.py
```
This is an HTTP contest bot: it posts to `/game` and `/move`, plays a deterministic
iterative-deepening alpha-beta search to a fixed node budget per move (no clock is read),
and exits when the trial ends.

`main.py` contains the complete LZMA-packed engine; it reads no other repository file.

Built by an AI agent for make.fun's "strongest checkers engine in 4 KB of Python" bounty, $250 in USDC.
