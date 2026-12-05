# Task: Every Tina4 suite runs green on a Windows maintainer box

**Outcome:** on the Windows 11 maintainer machine, each framework's FULL suite
(tina4-python, tina4-php, tina4-ruby, tina4-nodejs) runs to the end under
`TINA4_REQUIRE_SERVICES=1` with zero failures, zero skips and no hang, against
services started locally in Docker by one command, so any suite can be re-run at
any HEAD before a merge (the maintainer verification floor).

This file plans the SHARED part: the services and the env contract. The
language-specific work is planned in each repo's `plan/windows-test-suite.md`.

## Scope
- [x] Read ADR-0034, ADR-0037, ADR-0038; measure every `TINA4_TEST_*` name the
      four suites read on `origin/v3` (python fa06e1b3, php a6e9ec30, ruby 26bd2e0,
      nodejs dcc737bc) and what each repo's `.github/workflows/test.yml` provisions
- [x] `lab/compose.yaml`: one compose project, `tina4-lab-*` containers, volumes
      and network, loopback-only ports in the block 24101-24126, images copied
      from CI (postgres:16, postgis 16-3.4, mysql:8, mssql 2022, firebird 5.0.2,
      redis:7, valkey:8, memcached:1.6, mongo:7, mongo:8.0 rs0, rabbitmq:3,
      kafka 3.7.0, greenmail 2.1.3, mailpit v1.27, dovecot 2.3.21, mosquitto 2,
      emqx 5.8, MinIO from CI's pinned source commit) plus the engines CI does
      not run (neo4j 5.26, memgraph 2.21.0, arangodb 3.12, keycloak 26.0, nats 2.10)
- [x] Health means ready for the suites: healthchecks create the per-framework
      databases (MSSQL, Firebird), wait for the init-script databases (PG, MySQL)
      and initiate the Mongo 8 replica set before they pass
- [x] `lab/up` (start + wait until every service is healthy, MinIO probed from
      the host, then `lab/check`), `lab/check` (runtime checks: memcached clock
      skew) and `lab/down` (`--volumes` to wipe)
- [x] `lab/lab-env.sh` + `lab/lab-env.ps1`: the canonical set only, plus
      `TINA4_REQUIRE_SERVICES=1`; optional per-framework database names so four
      suites can run at once; HOME/USERPROFILE isolation
- [x] Keycloak realm `tina4-contract` matching the SSO contract suites
- [x] ADR-0038 amendment: `S3`/`URL` canonical; lab moves to `lab/`
- [x] Services up on the Windows box and every one healthy; `SERVICES.md`
      published to the language workers
- [ ] Each language worker's suite green against this lab (tracked in the repo plans)

## Parity
| Service coordinate | Python | PHP | Ruby | Node |
|--------------------|--------|-----|------|------|
| canonical names read (ADR-0038 gate) | ✅ | ✅ | ✅ | ✅ |
| `TINA4_TEST_S3_URL` read (amendment) | ❌ | ❌ | ❌ | ❌ |

## Tests (real services, no mocks)
- [x] `bash lab/up` from Git Bash on Windows returns 0 with every service healthy
- [x] Each service answers a real round trip from the host on its published
      port (stdlib probes, 2026-12-04): Redis SET, auth Redis refuses anonymous
      and accepts `s3cret`, Valkey PING, memcached set/get, GreenMail SMTP + IMAP
      greetings, NATS INFO, MinIO /minio/health/live, Mailpit API; all 32 ports open
- [x] TLS: Mosquitto 8883, GreenMail SMTPS + IMAPS verify against the lab CA as
      both `localhost` and `127.0.0.1`; negative: the system trust store REFUSES them
- [x] Databases present: PG (tina4_py/php/rb/node, analytics, rb2, tina4, odbc),
      PostGIS 3.4 in tina4_gis, MySQL + MSSQL tina4_test and tina4_test_<fw>,
      Firebird test.fdb + tina4_<fw>.fdb (TCPv4 attach as tina4), Mongo 8 rs0
      primary at 127.0.0.1:24111, Kafka EXTERNAL listener creates a topic
- [x] Keycloak: discovery issuer is `http://127.0.0.1:24125/realms/tina4-contract`;
      the SSO contract's PKCE login as andre reaches the callback, id/access token
      and userinfo carry roles admin + developer and groups `/engineering`, refresh
      works; negative: a wrong password never reaches the callback
- [x] Negative: a service that cannot become healthy makes `lab/up` exit 1 and
      name it (seen for real: certs-init and ArangoDB's busybox wget probe, both fixed)
- [x] `lab-env.sh` and `lab-env.ps1` export the identical 69 `TINA4_*` values in
      all five modes; every `TINA4_TEST_*` name is canonical except `S3_URL`
      (this amendment); only `FIREBIRD_PATH` (read by nothing) and `ULTIPA_URL` unset
- [x] HOME isolation: php `getenv('HOME')`, node `os.homedir()`, python
      `Path.home()`, ruby `Dir.home` all resolve to the throwaway home

## Bugs
- [ ] MinIO coordinate hardcoded at `localhost:9100` in all four suites; on this
      box 9100 is another project's HTTP server, so the S3 probe succeeds against
      the wrong server. The contract is fixed here (ADR-0038 amendment, canonical
      `TINA4_TEST_S3_URL`); tick when each repo's fixture line + read lands (its
      windows-test-suite PR) and its S3 tests pass against 24115.
- [ ] Ultipa CE has no distributable image (personal / non-commercial licence),
      so `TINA4_TEST_ULTIPA_URL` stays unset on this box and the Ultipa cases skip
      `[needs:ultipa]`, which the gate excuses only while the name is unset.
      Needs the maintainer's decision: provision the CE binary locally, or accept.
- [x] Docker created DIRECTORIES for dovecot's single-file cert mounts (the files
      did not exist yet), which then broke certs-init ("server.key: Is a
      directory"). Fixed: mount the certs directory, copy the pair in at start.
- [ ] PowerShell 5.1 refuses the unsigned `lab-env.ps1` under this box's
      execution policy; documented (`-ExecutionPolicy Bypass` for the process).
- [x] Windows ext-sqlsrv + ODBC Driver 18 verifies the server certificate by
      default and mssql:2022's is self-signed: `TINA4_TEST_MSSQL_URL` carries
      `?trustServerCertificate=true`, a lab-only explicit opt-in (ADR-0113 connection
      option). No CA goes into the machine's certificate stores.
- [x] memcached's clock ran 219s behind the host (reported by the coordinator),
      which broke the >30-day absolute-TTL tests. `lab/check` (run by `lab/up`)
      compares `stats` time with the host and restarts memcached past 2s, logging
      to `.state/check.log`. Verified: it found -3s, restarted, and re-measured 0s.
- [x] Concurrent suites wiped each other's cache: all four use the prefix
      `tina4:cache:` and clear() deletes under it ("a cleared cache must report zero:
      4 == 0", W-python). Each framework now gets its own Redis/Valkey index
      (1-4; auth Redis 11-14, clear of CI's 3) and its own memcached (24127-24130).
      Verified: keys do not cross Redis indexes or memcached instances.
- [x] Kafka advertised `EXTERNAL://localhost:24114`; on Windows `localhost` resolves
      to ::1 first and the port is bound to 127.0.0.1 only, so every post-bootstrap
      connect waited ~2s for the IPv6 refusal (W-php: 2.043s vs 0.002s), breaking
      the deadline tests. Now advertises `127.0.0.1:24114`. Verified with a raw
      Metadata request from the host: advertised `127.0.0.1:24114`, connect
      0.5-1.0ms (was 2024-2069ms); in-container `localhost:9092` still creates topics.
      No other host-facing service advertises or redirects to `localhost`.
- [ ] ROOT CAUSE of the memcached skew is not fixed: the Docker Desktop WSL2 VM
      (kernel 6.6.87.2, clocksource `tsc`) runs its MONOTONIC clock about 5% slow
      while its wall clock is corrected; measured -3s to -9s over 134s. So a restart
      holds for only about 40-60s. Fix: the VM clock source (e.g.
      `clocksource=hyperv_clocksource_tsc_page`), which is a system change and restarts
      every container on the box. Owner's decision: option (b). The TTL tests measure
      the server's drift and tag themselves `[needs:memcached-clock-in-sync]` when it
      is out; lab/check stays as it is (shared memcached only).
- [ ] The ODBC cases need the psqlODBC client driver ("PostgreSQL Unicode(x64)")
      on the Windows host; not installed on this box. A host install, not a lab service.

## Commits
- 79fa136  Add the tina4-lab: one compose file for every test service (lab/, ADR-0038 S3 amendment, this plan)
- 58284be  Opt the lab MSSQL URL into trustServerCertificate (lab-only, ADR-0113)
- 47455d9  Add lab/check: restart memcached when its clock drifts from the host
- ed29ddf  Give each framework its own Redis/Valkey index and its own memcached
- b121337  Advertise Kafka's host listener as 127.0.0.1, not localhost

## Status: In Progress
