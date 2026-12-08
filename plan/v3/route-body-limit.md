# Feature: a route can set its own request body limit (ADR-0121)

Origin: tina4-python#360 (jacquestvanzuydam). Owner decision 2026-12-07: "apply to all".
Contract: `fixtures/http_hardening_contract.json` v2, invariant `route-body-limit`.

## Scope
- [x] ADR-0121, fixture v2 (second 413 wording + `route-body-limit` cases), DECISIONS row, CONTRACT-MAP row
- [x] Python: supersede #360 keeping the contributor's commits; decorator reaches every stacked route; tests renamed to the contract cases; loose `status in (413, None)` asserts tightened
- [x] PHP: `->maxBodySize(n)` plus every declaration form that can set `noAuth`
- [x] Ruby: `.max_body_size(n)` plus every declaration form that can set `no_auth`
- [x] Node: `.maxBodySize(n)` plus every declaration form that can set `noAuth`
- [x] Routing docs in all four (in-repo CLAUDE.md/readme; tina4.com pages after merge) say the limit applies before the auth gate (ADR-0121 s9)
- [x] After all four merge: add the four suites to the invariant, re-run the auditor, CONTRACT-MAP to 9 proven
- [x] tina4.com request pages (python/php/ruby/nodejs `03-request-response.md`): "A Limit for One Route", with the before-auth note, the host limits and PHP's `TINA4_MAX_REQUEST_BODY`

## Tests (written first, real servers, no mocks)
- [x] the 10 `route-body-limit` cases in each framework's suite, on every server that framework ships
- [x] each new test proven by mutation (the server ignores the route's value; the before-read check removed; the 413 names the wrong cap)

## Bugs
- [x] Python: `@max_body_size` above two stacked route decorators reached only the last route (review of #360)

## Commits
- tina4-documentation#249  ADR-0121, fixture v2, plan (merged 3d97f972)
- tina4-python#407  supersedes #360 (contributor commit 35d9dd78 kept); 73 tests, 12 mutations, 9577 passed 0 failed (merged 1ea2048e)
- tina4-php#464  662991bc, f0e76e9e; 23 tests, 11 mutations; also fixes php -S 500-on-oversize and the unmeasured chunked body (merged df55056b)
- tina4-ruby#234  a1ce5b4, 689ab47, 255d678, 01909d3; 20 examples, 9 mutations; also caps Request#body_raw (merged 5b0c2fe7)
- tina4-nodejs#277  4ab2d309, 39f7295e, 30227f35, 3af221f7, 25991d1a; 66 tests, 11 mutations (merged 992046b3)
- docs follow-up: suites added to `route-body-limit` (auditor: 414 proven, 63 owed, 0 broken), CONTRACT-MAP 9/9, the four request pages

## Status: Complete
