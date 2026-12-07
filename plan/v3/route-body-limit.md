# Feature: a route can set its own request body limit (ADR-0121)

Origin: tina4-python#360 (jacquestvanzuydam). Owner decision 2026-12-07: "apply to all".
Contract: `fixtures/http_hardening_contract.json` v2, invariant `route-body-limit`.

## Scope
- [x] ADR-0121, fixture v2 (second 413 wording + `route-body-limit` cases), DECISIONS row, CONTRACT-MAP row
- [ ] Python: supersede #360 keeping the contributor's commits; decorator reaches every stacked route; tests renamed to the contract cases; loose `status in (413, None)` asserts tightened
- [ ] PHP: `->maxBodySize(n)` plus every declaration form that can set `noAuth`
- [ ] Ruby: `.max_body_size(n)` plus every declaration form that can set `no_auth`
- [ ] Node: `.maxBodySize(n)` plus every declaration form that can set `noAuth`
- [ ] Routing docs in all four say the limit applies before the auth gate (ADR-0121 s8)
- [ ] After all four merge: add the four suites to the invariant, re-run the auditor, CONTRACT-MAP to 9 proven

## Tests (written first, real servers, no mocks)
- [ ] the 10 `route-body-limit` cases in each framework's suite, on every server that framework ships
- [ ] each new test proven by mutation (the server ignores the route's value; the before-read check removed; the 413 names the wrong cap)

## Bugs
- [ ] Python: `@max_body_size` above two stacked route decorators reached only the last route (review of #360)

## Commits

## Status: In Progress
