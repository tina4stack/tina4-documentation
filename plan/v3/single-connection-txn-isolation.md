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
- [ ] Full suites green at final HEAD in all four (lab) and CI green on every PR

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
- [ ] Open (decision owner): default pool size is 10 in Python, 0 in Node/PHP/Ruby
- [ ] Open (decision owner): Python/Ruby under third-party pre-fork servers (gunicorn --preload, Puma cluster preload) could inherit a connection the same way; a pid guard like PHP's would close it

## Commits
- tina4-nodejs a517b2e  fix(orm): lend the single connection exclusively; the ORM borrows too (#231)
- tina4-ruby 0057349  fix(database): lend the single connection exclusively across threads
- tina4-php 2b4ba1e3  fix(database): a forked process never uses a connection it inherited
- tina4-python 92f2c3e4  test(database): pin single-connection isolation under concurrent requests

## Status: In Progress (full-suite verification pending)
