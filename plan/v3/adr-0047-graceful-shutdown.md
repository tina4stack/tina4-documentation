# Task: ADR-0047 graceful shutdown in all four frameworks

**Outcome:** `TINA4_SHUTDOWN_TIMEOUT` is a total budget split into a bounded drain and a guaranteed
cleanup reserve of `min(5s, timeout/4)`; a bad, zero or negative value stops the boot; one
six-state coordinator per process; removable LIFO `on_shutdown` hooks before framework resources;
the Node cluster primary (and the PHP worker pool) drain every worker on one signal to the
primary. Takes effect in 3.13.171. Ruling: `plan/v3/settle-proposed-adrs.md` (2026-12-08).

## Scope
- [x] Node cluster primary fix first (H9-01): red on origin/v3, fixed, mutation-proved
- [x] `fixtures/shutdown_contract.json` v1 (7 invariants, 42 cases) + CONTRACT-MAP row
- [x] Python (reference): `tina4_python/core/shutdown.py`, built-in server + uvicorn lifespan
- [x] PHP: `ShutdownBudget`/`ShutdownCoordinator`, server + worker pool, `App::onShutdown` LIFO
- [x] Ruby: `Tina4::Shutdown` coordinator, built-in server + Puma
- [x] Node: `shutdown.ts`, single + cluster, signals owned from the start of `startServer`
- [ ] Not in this build line (Feature 39 stays open for them): H9-02 production WebSocket 1001,
      H9-03 queue/service consumers on the coordinator, H9-07 awaitable programmatic close,
      H9-10 Granian, Docker PID 1 / Kubernetes grace, readiness flip (ADR-0046 registry)

## Parity
| Invariant | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| budget-split | ✅ | ✅ | ✅ | ✅ |
| invalid-timeout-fails | ✅ | ✅ | ✅ | ✅ |
| one-state-machine | ✅ | ✅ | ✅ | ✅ |
| lifo-hooks | ✅ | ✅ | ✅ | ✅ |
| signal-drains-then-cleans-up | ✅ | ✅ | ✅ | ✅ |
| cleanup-reserve-is-guaranteed | ✅ | ✅ | ✅ | ✅ |
| worker-supervisor | n/a | ✅ | n/a | ✅ |

## Tests (real processes, real signals, no mocks; each mutation-proved)
- [x] runners named in the fixture's `suites`; audit-contract-fixtures.py: 7 proven, 0 broken

## Bugs
- [x] Node: SIGTERM to the cluster primary killed it 143 and dropped in-flight work (H9-01)
- [x] Node: signals were armed only after the port accepted (the port-takeover probe child and
      the listener both answered first), so an early SIGTERM exited 143 - the intermittent
      `gracefulShutdown.test` "teardown throw ... code=null signal=SIGTERM" CI failure

## Commits
- python 6a39be6c shutdown: one budget, one coordinator, LIFO hooks (ADR-0047); a7fac7e4 split the budget module (tina4-python#419)
- php db8dd5bf shutdown: one budget, one coordinator, LIFO hooks; 54ee3248 split ShutdownLifecycle (tina4-php#481)
- ruby b8b9d52 shutdown: one budget, one coordinator, LIFO hooks; 9af59e9 fold the forced close into shutdown(abort:) (tina4-ruby#248)
- nodejs 6f7f7446 drain the production cluster when its primary is signalled; 42dc6604 one budget, one coordinator, LIFO hooks; dfca14e3 real readiness in gracefulShutdown.test (tina4-nodejs#289)
- docs c32bbabe contracts: shutdown_contract.json for ADR-0047 (tina4-documentation#259)

## Status: In Progress
