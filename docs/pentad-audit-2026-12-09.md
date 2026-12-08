# Pentad production ledger audit — 2026-12-09

This is a narrowly scoped, evidence-backed cycle. It does not claim that the full 91-repository dependency graph is complete.

## Question
Did the exact documented CI commands execute successfully on the exact checkout SHAs in three separate repositories?

## Primary witnesses
- factum: https://github.com/rtynbirf/factum/actions/runs/48166501419 — job 147832701066; `python3 run_tests.py`; 15 passed; tested SHA `e2aa7b2a6bfc1961b8a1104b7bf04fbe695e92bd`.
- nemoy-svidetel: https://github.com/rtynbirf/nemoy-svidetel/actions/runs/48167442386 — job 147836002295; `python3 -m pytest -q tests/`; 42 passed; tested SHA `077955d2fd91a1887b3fe89051a867f979200fd4`.
- runtime-protocol: https://github.com/rtynbirf/runtime-protocol/actions/runs/48167525146 — job 147836302649; exact 17-test selector; 17 tests, OK; tested SHA `85596150ce43114cedc597fed519335d8f317d9b`.

Each source is a distinct repository and a separate GitHub Actions job. The event records preserve run ID, job ID, command, observed count, and checkout SHA. The Pentad hypotheses concern only reproducibility of these three executions.

## Expected machine check
`python3 pentad/pentad.py --replay dm/ledger.jsonl` must verify the append-only hash chain, show three executed source groups, a completed review gate, and no fabricated event. The workflow below executes the production self-test and a real observation tick after this documentation change.


## Workflow correction
The workflow now treats exit code 2 from `--tick` as the documented 'observation changed' signal, not a job failure. It then asserts `dm/state.json` has an intact chain and no `TAMPERED` flag. This change is covered by the workflow run triggered by this commit.


## Writer serialization
Pentad and the inventory workflow now use the same GitHub Actions concurrency group per branch. This prevents their state/ledger commits from racing and producing a rebase conflict on `dm/state.json`.
