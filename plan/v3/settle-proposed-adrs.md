# Feature: settle the Proposed ADRs before 3.14

Owner, 2026-12-08: "we need to sort these things out before 3.14 - it will be stable."
Every Proposed ADR was ruled on in one sitting; the accepted ones land in 3.13.x, in all
four frameworks, each with its contract fixture written first.

## Rulings
- [x] ADR-0037 superseded by ADR-0069 (the `[needs:X]` tag gate already ships)
- [x] ADR-0045 accepted, amended: before-hooks keep the pair return (continue) and the
      status >= 400 stop as a fail-closed rule; after-hooks take the new table
- [x] ADR-0046 accepted as written, readiness included
- [x] ADR-0047 accepted as written (a bad, zero or negative timeout stops boot)
- [x] ADR-0048 accepted, wording aligned with ADR-0066 s5
- [x] ADR-0049 accepted, amended: OFF by default in all four (Node turns off)
- [x] ADR-0050 accepted, amended: sniffing stops in the next 3.13 release; JSON types
      match ORM `to_json()`; no return sends the response as left (204 if untouched);
      `file()` confinement stays as shipped; the ADR-0068/0121 early refusals sit outside
      the builder
- [x] ADR-0051 rejected: the owner's 2026-07-29 cap of 100 stands; ADR-0043's stale line fixed
- [x] ADR-0062, ADR-0063, ADR-0064 accepted (already shipped in all four)
- [x] ADR-0097 accepted (policy holds in code)
- [x] ADR-0119 accepted, amended: a page that issues the CSRF cookie is never cached

## Build (fixture first, then Python, PHP, Ruby, Node; real servers, zero skips, mutation-proved)
- [x] ADR-0050 `response_types_contract.json` written (10 invariants, 63 structured cases)
- [x] ADR-0050 the four ports (largest; HTML sniffing
      stops, strict JSON, one buffered builder, Node/PHP stop writing on call, Ruby drops
      `csv`/`add_cors_headers`, streamed `file()`)
- [x] ADR-0045 `middleware_contract.json`; after-hook table in all four
- [x] ADR-0046 system-route tier, monotonic uptime (Python/PHP/Node), `no-store`, readiness
      registry with bounded probes, Docker `HEALTHCHECK`; `health_contract.json` v3
- [x] ADR-0047 `shutdown_contract.json`; coordinator, budget split, LIFO hooks, supervisor;
      Node cluster primary fix first
- [x] ADR-0048 the five owed `cors_contract.json` invariants, PHP automatic CORS,
      `Expose-Headers`, `*`+credentials fails startup
- [x] ADR-0049 `rate_limit_contract.json`; token bucket, opt-in in all four, startup
      validation incl. trusted-proxy entries, `TINA4_RATE_LIMIT_URL`, absolute reset
- [x] ADR-0119 signed CSRF cookie, no-cache rule; cookie cases in `csrf_contract.json`
- [x] ADR-0064 write the owed `ormcollection_contract.json` (proves what ships)
- [x] ADR-0097 the owed `TINA4_COEP` opt-in
- [x] ADR-0037 carry-forward: drop or document PHP's native `ibase_*` Firebird path
- [x] ADR-0122 (added 2026-12-11): foreign key columns indexed by default, constraint opt-in
- [x] Release notes: the migration lines for 0050 (sniffing, JSON types, 204), 0047
      (timeout), 0048 (`*`+credentials), 0049 (Node limiter off)

## Commits
- 3.13.171 (2026-12-17): every build item above shipped in all four frameworks; see `docs/<lang>/36-releases.md`
- docs: rulings on branch adr/settle-proposed-before-3.14

## Status: Complete
