# Task: 3.13.169 sweep D: boot discovery fails closed, reconnect keeps session state honest, middleware off the loop

**Outcome:** tina4-python#336, #337 and #338 are fixed in Python. Each fault is
checked in PHP, Ruby and Node, and fixed at parity wherever it exists. The rules
are recorded as ADR-0112, ADR-0110 and ADR-0111, and every new test runs against
real services and is proven by mutation.

## Scope
- [x] #336 Python: a strict boot discovery pass outside debug (`DiscoveryError`, exit 1, `TINA4_STRICT_DISCOVER`)
- [x] #336 PHP: strict `RouteDiscovery`/`ModelDiscovery::scan`, `App::run` exits 1, a web SAPI answers 500
- [x] #336 Ruby: strict `auto_discover` (rescues `ScriptError` too, writes the marker), `tina4ruby serve` loads the route folders once
- [x] #336 Node: strict route and model discovery, `startServer` exits 1, the cluster primary stops instead of re-forking
- [x] #337 Python: the adapter's own reconnect replays the pool connect hooks, `TINA4_DB_RECONNECT_RETRY`
- [x] #337 PHP: `Database::addConnectHook`, replay in the native and PDO adapters, retry gated on server transaction status, `TINA4_DB_RECONNECT_RETRY`
- [x] #337 Ruby: `Database#add_connect_hook`, replay in `PostgresDriver`, server-status gate, `TINA4_DB_RECONNECT_RETRY`
- [x] #337 Node: `Database.addConnectHook`, replay in `PostgresAdapter`, server-status gate (including the async `error`-event path), `TINA4_DB_RECONNECT_RETRY`
- [x] #338 Python: sync app hooks off the loop with ContextVars kept, `async` hooks awaited, `current_route` set first
- [x] #338 PHP/Ruby/Node: verified; Ruby and Node gain real-server guards
- [x] ADR-0112, ADR-0110, ADR-0111 plus the decision index; ADR-0016 note

## Parity
| Fault | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| #336 serves without a module that failed to load at boot | fault, fixed | fault, fixed | fault, fixed (plus the double load) | fault, fixed |
| #336 `/health` reads the broken markers | no (ADR-0016) | no | no | no |
| #337 reconnect drops session state silently | fault, fixed | fault, fixed | fault, fixed | fault, fixed |
| #337 retry after a raw-SQL `BEGIN` (half commit) | not affected (psycopg2 status) | fault, fixed | fault, fixed | fault, fixed |
| #338 blocking hook stalls other requests | fault, fixed | not affected (fork per request or pool; serial mode stalls handlers too) | not affected (thread per connection) | not affected (hooks awaited, same as handlers) |

## Tests (written first, real, no mocks, positive and negative, each mutation-proved)
- [x] py `tests/test_discover_fails_closed_336.py` (7): real child server, a real broken `src/app` module
- [x] py `tests/test_postgres_reconnect_session_state_337.py` (4): real PostgreSQL, real `pg_terminate_backend`
- [x] py `tests/test_middleware_off_loop_338.py` (7): real server, two concurrent requests
- [x] php `tests/DiscoveryFailsClosedTest.php` (9): `php index.php` (Tina4\Server) and `php -S`
- [x] php `tests/PostgresReconnectSessionStateTest.php` (9): ext-pgsql and pdo_pgsql
- [x] rb `spec/discovery_fails_closed_spec.rb` (8): `Tina4.run!` and `tina4ruby serve` children
- [x] rb `spec/postgres_reconnect_session_state_spec.rb` (5)
- [x] rb `spec/middleware_blocking_hook_spec.rb` (2): a real WebServer child, concurrent requests
- [x] node `test/discoveryFailsClosed.test.ts` (20 asserts): real `startServer` children, cluster included
- [x] node `test/postgresReconnectSessionState.test.ts` (20 asserts)
- [x] node `test/middlewareAwaitedHook.test.ts` (6 asserts)

## Bugs
- [x] PHP PDO `fetch()`: the best-effort count probe swallowed a dropped connection, so the main query ran on a new session (fixed; a drop now reaches the caller)
- [x] PHP PDO: after a `COMMIT`/`ROLLBACK` failed on a dead link, `inTransaction()` reported "in transaction" for good (the handle is now dropped and reopened)
- [x] Node: pg's async `error` event let the pre-statement heal re-run silently, bypassing both the retry switch and the raw-`BEGIN` guard (fixed; the drop now reaches the caller)
- [x] Python/PHP/Node docstrings claimed `/health` reads the broken markers (corrected)
- [ ] OWED (maintainer call): the Firebird adapters in all four have the same silent re-run shape (#337). Needs a real Firebird to verify; no Firebird on the Windows lab box this ran on.
- [ ] OWED: the dev dashboard does not show `data/.broken/discover_*` markers in any framework (ADR-0016 said it did)
- [ ] OWED (maintainer call): Node after hooks run after the response is flushed, so ADR-0045's "after `Response` replaces the response" cannot hold in Node (documented in `server.ts`)
- [ ] OWED: contract fixtures for ADR-0112 and ADR-0110 (`boot_discovery_contract.json`, `reconnect_contract.json`)

## Commits
- python `e84f6b37`  #336/#337/#338 fixes and tests; `82effd73` fold the non-retry branches (metrics gate, 500-LOC limit); `f954aae0` refusal tests count only our own app as serving (tina4stack/tina4-python#349)
- php `dcb65f16`  boot discovery fails closed, reconnect hooks + server-status gate + two PDO gaps; `344cd7f2` stale ModelDiscoveryTest opts out (it asserted the old fail-open), metrics back to baseline; `1a5ea3e0` refusal tests count only our own app (tina4stack/tina4-php#404)
- ruby `cee63bf`  boot discovery fails closed (and loads once under `serve`), reconnect hooks + server-status gate, middleware guard; `4c329f4` comment no longer trips docs_truth_spec; `a73eabd` refusal spec counts only our own app (tina4stack/tina4-ruby#207)
- nodejs `ed56224e`  boot discovery fails closed (cluster stops), reconnect hooks + server-status gate + the `error`-event path, middleware guard; `fd606462` metrics + CodeQL test alerts; `268c2f6e` no driver error text in test logs; `e348e07a` refusal test counts only our own app (tina4stack/tina4-nodejs#244)

Test-harness lesson (all four): on Windows a "free" 127.0.0.1 port can still be
held by an orphaned server listening on 0.0.0.0, so a bare port probe can
count someone else's server as ours. A "never served" assertion must ask the
app's own route.

## Status: In Progress
