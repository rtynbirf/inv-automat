# CI evidence register — 2026-12-08

Inventory baseline: `R20261208T201641Z`, SHA `5475bed17f2317d619260c1e10b05dfc379f4d1b`.

**Rule:** workflow success is not automatically proof of a README test-count assertion. No verdict is upgraded by this register alone.

| Repository | Run | Result | Observed evidence |
|---|---:|---|---|
| lex-naturae | [47949019504](https://github.com/rtynbirf/lex-naturae/actions/runs/47949019504) | success | pytest test_lex_naturae.py: 71 passed in 0.70s |
| relomat | [48154305137](https://github.com/rtynbirf/relomat/actions/runs/48154305137) | success | emergent relations 11/11 |
| runtime-protocol | [47948901534](https://github.com/rtynbirf/runtime-protocol/actions/runs/47948901534) | success | steps for 12 cases, two formulas (v6 vs v7), and enforced protocol FSM all success |
| svobodny-dom | [47949829180](https://github.com/rtynbirf/svobodny-dom/actions/runs/47949829180) | success | JS syntax, domains↔rules bijection, unit logic witness, manifest guard all success |
| lex-domus | [48116052239](https://github.com/rtynbirf/lex-domus/actions/runs/48116052239) | success | python3 tests/test_smoke.py success |
| revo | [48112872198](https://github.com/rtynbirf/revo/actions/runs/48112872198) | success | canonical gate reconciliation step success |
| factum | [48115111583](https://github.com/rtynbirf/factum/actions/runs/48115111583) | success | witness measurement, JSON contract export, integrity checks, and ledger push all success |
| nemoy-svidetel | [48117989871](https://github.com/rtynbirf/nemoy-svidetel/actions/runs/48117989871) | success | finding measurement, SHA256 ledger chain, factum-cell integrity, and ledger push all success |
| global-practice-atlas | [48154177709](https://github.com/rtynbirf/global-practice-atlas/actions/runs/48154177709) | success | checked out relomat, executed relation automaton, and independent atlas QA all success |
| invariant-manifest | [48154341510](https://github.com/rtynbirf/invariant-manifest/actions/runs/48154341510) | success | core takt, FSM, artifact-anchor verification all success |

## Exact test output captured

- `lex-naturae`: `pytest test_lex_naturae.py -q` → **71 passed in 0.70s**. README claim 68 is not yet automatically equated with this suite; suite identity needs confirmation.
- `relomat`: emergent relation checks **11/11** passed in the job log.
- `runtime-protocol`: CI steps for 12 cases, two formulas and protocol FSM passed; this does not prove the separate 17-acceptance total.

## Pages

[Pages deployment run 48154171793](https://github.com/rtynbirf/inv-automat/actions/runs/48154171793) completed successfully: build, status reporting and deploy jobs passed on main. External HTTP content fetch remains unconfirmed.

## Why this matters

Several previously UNVERIFIABLE test and workflow claims now have direct CI activity attached. Others remain only partially supported: smoke/monitor/witness workflows are not interchangeable with the README's specific test suite. Keep those claims UNVERIFIABLE until the exact command and exact count are visible in logs.

Full machine-readable details: `ci-evidence-2026-12-08.json`.