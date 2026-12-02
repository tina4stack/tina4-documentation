# Task: single-connection transaction isolation (tina4-nodejs#231)

**Outcome:** in each framework's default connection mode, under its own server, one request's transaction is never committed, rolled back, read or joined by another concurrent request's statements (ADR-0074, amended 2026-12-02).

## Scope
- [x] Reproduce the issue in Node (real server, two concurrent requests): SQLite, PostgreSQL, MySQL all fail
- [x] Reproduce the same scenario in Python (async server, TINA4_DB_POOL=0): not affected
- [x] Reproduce in Ruby (threaded Tina4::WebServer, default pool 0): SQLite, PostgreSQL, MySQL all fail
- [x] Reproduce in PHP (fork-per-request and serial server): PostgreSQL and MySQL fail when forked; SQLite and serial pass
- [x] Node: single connection lent exclusively; borrowers wait up to TINA4_DB_POOL_TIMEOUT; ORM helpers borrow through the lending Database
- [x] Ruby: single connection is a ConnectionPool of its one driver; borrowers wait up to TINA4_DB_POOL_TIMEOUT
- [x] PHP: a forked process leaves connections opened by another pid and opens its own (SQLite exempt)
- [x] Python: regression suite only (no code change)
- [x] Fixture invariant `pool-single-connection-lent-exclusively`, CONTRACT-MAP row, ADR-0074 amendment, database + env chapters
- [x] CI green on every PR at final HEAD (node a517b2e, ruby 66e2418, php 33f8c7e2, python 92f2c3e4, docs)
- [x] Lab full suites at final HEAD (2026-12-02, real PG/MySQL/MSSQL/Firebird/Mongo): Node 23356 passed / 3 failed, Ruby 9194 examples / 1 failure, PHP 7249 tests / 4 failures, Python 10146 passed / 4 failed + 98 errors. Every failure is outside the change and environmental on the lab: Node `sessionBackendFailure` (fails identically on v3 fdf67bab) and `zeroDependencyInstall` (npm network); Ruby `serve_aux_port_degrades`; PHP `GracefulShutdownTest` pool-mode signal (fails identically with v3's Database.php) and `SessionBackendFailurePolicyTest` EACCES-as-root; Python graph/MQTT services down and a Firebird hang from a concurrent run on the same `.fdb` (Python has no code change). The new suites passed in every lab run.

## Parity
| Behaviour | Python | PHP | Ruby | Node |
|-----------|--------|-----|------|------|
| Default mode is safe under concurrent requests | ✅ (pool 10) | ✅ (fixed: fork) | ✅ (fixed) | ✅ (fixed) |
| pool 0 lent exclusively | ✅ | ✅ (one connection per process) | ✅ | ✅ |
| Borrower waits up to TINA4_DB_POOL_TIMEOUT, error names TINA4_DB_POOL | ✅ | n/a (process per request) | ✅ | ✅ |
| ORM borrows like the facade | ✅ | ✅ | ✅ | ✅ (fixed) |
| Forked process leaves inherited connections | n/a (own server never forks) | ✅ | n/a (own server never forks) | n/a (cluster spawns fresh processes) |

## Tests (written first, real - no mocks, positive + negative)
- [x] Node `test/singleConnectionTransactionIsolation.test.ts` - real server, SQLite/PG/MySQL, single + pooled; mutation-proven (shared connection, ORM bypass, fail-fast)
- [x] Python `tests/test_single_connection_transaction_isolation.py` - real server, sync + async API + ORM; mutation-proven (shared single connection)
- [x] Ruby `spec/single_connection_transaction_isolation_spec.rb` - real server, facade + ORM; mutation-proven (shared driver, fail-fast)
- [x] PHP `tests/SingleConnectionTransactionIsolationTest.php` - real server, forked + serial; mutation-proven (pid check removed)

## Bugs
- [x] Node/Ruby: default single connection shared across concurrent requests (#231)
- [x] Node: ORM writes bypassed the facade's lending in every pool mode (a pooled save also committed an open transaction)
- [x] PHP: forked request children shared the parent's server session
- [x] Decided: default pool 10 in Node and Ruby (tina4-nodejs#247, tina4-ruby#210); PHP keeps one connection per process (ADR-0074 second amendment)
- [x] Decided: fork rule in Python and Ruby (tina4-python#355, tina4-ruby#210); Node workers inherit no socket (measured)
- [ ] Open: PHP under Swoole/OpenSwoole coroutines - apply the default of 10 on that path

## Commits
- tina4-nodejs a517b2e  fix(orm): lend the single connection exclusively; the ORM borrows too (#231)
- tina4-ruby 0057349  fix(database): lend the single connection exclusively across threads
- tina4-php 2b4ba1e3  fix(database): a forked process never uses a connection it inherited
- tina4-python 92f2c3e4  test(database): pin single-connection isolation under concurrent requests
- tina4-ruby 66e2418  fix(database): the single-connection lease lends the Database's current driver (adapter-conformance spec swaps the driver)
- tina4-php 33f8c7e2  test(database): drop curl_close (deprecated since PHP 8.5)
- tina4-nodejs 46992235  feat(orm): default pool of 10 (ADR-0074), opened as needed; SQLite stays one connection
- tina4-ruby c3daa7e  feat(database): default pool of 10 (ADR-0074); forked processes leave inherited connections
- tina4-python bdb16d4b  fix(database): a forked process never uses a connection it inherited

## Status: Complete (PRs open: tina4-nodejs#241, tina4-ruby#203, tina4-php#399, tina4-python#347, tina4-documentation#230; two decisions open under Bugs)
