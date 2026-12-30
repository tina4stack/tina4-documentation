# Task: MySQL parameters under NO_BACKSLASH_ESCAPES, and the MySQL transport

**Outcome:** no Tina4 framework lets a bound MySQL parameter end its string when
the server's `sql_mode` holds `NO_BACKSLASH_ESCAPES`
([GHSA-f763-mv98-7rv9](https://github.com/advisories/GHSA-f763-mv98-7rv9), in
mysql2 <= 3.24.6). All four connect to MySQL the way Python does: TLS when the
server offers it, plaintext only when it doesn't, and never the server's RSA key
fetched over plaintext.

## Scope
- [x] Node: raise the mysql2 floor to `^3.26.0` (both manifests), lock 3.27.0, licence inventory
- [x] Node: TLS when offered, plaintext fallback on `HANDSHAKE_NO_SSL_SUPPORT`, no `allowPublicKeyRetrieval` (adapter + database session handler)
- [x] Node: the SQL Server session store encrypts its connection, by the MSSQL adapter's rule
- [x] Python: confirm not exploitable (mysql-connector follows the session's mode); guard test
- [x] PHP: confirm not exploitable (mysqli prepared statements); guard test
- [x] PHP: TLS when offered, plaintext fallback on `CR_SERVER_GONE_ERROR`, no plaintext key fetch (`MYSQLI_SERVER_PUBLIC_KEY` = `data:,`)
- [x] Ruby: confirm not exploitable by reading the driver (mysql2 gem `prepare`); guard spec
- [ ] Ruby: run both MySQL specs and the mutation proof locally (blocked: the MSYS2 MariaDB client package, see Bugs)
- [x] A no-TLS MySQL 8 in CI for all four (`mysql-notls`, port 3307) and on the lab (`lab-verify.sh`)
- [x] `mysql-notls` registered in all four require-services gates; `NOTLS_URL` / `NOTLS_SHA2_URL` in the shared env fixture
- [ ] Draft advisory for tina4-nodejs reviewed and published by the owner after the release

## Parity
| Behaviour | Python | PHP | Ruby | Node |
|---------|--------|-----|------|------|
| Parameters safe under NO_BACKSLASH_ESCAPES | ✅ driver follows the mode | ✅ prepared statements | ✅ prepared statements | ✅ mysql2 >= 3.25 |
| TLS when the server offers it | ✅ | ✅ #505 | ✅ libmysqlclient default (CI) | ✅ #318 |
| Plaintext on a server without TLS | ✅ | ✅ #505 | ✅ libmysqlclient default (CI) | ✅ #318 |
| No RSA key over plaintext | ✅ | ✅ #505 | ✅ libmysqlclient default (CI) | ✅ #318 |
| SQL Server session store encrypted | n/a | n/a | n/a | ✅ #318 |

Ruby on Windows (RubyInstaller links libmariadb, MariaDB Connector/C) is not verified.

## Tests (real servers, no doubles)
- [x] Node `test/mysqlNoBackslashEscapes.test.ts`: RED on mysql2 3.24.6 (25 failed), GREEN on 3.27.0 and 3.26.0 (66 passed); mutations: no `ssl`, no fallback, `allowPublicKeyRetrieval: true`
- [x] Node `test/sessionMssqlEncryption.test.ts`: RED before (2 failed), GREEN after (4 passed); mutations: `encrypt: false`, TLS options off the bridge key
- [x] Python `tests/test_mysql_no_backslash_escapes.py`: 26 passed; mutation (adapter interpolates with `\'`) 11 failed
- [x] Python `tests/test_mysql_transport.py`: 3 passed; mutations: `ssl_disabled=True`, warmed sha2 cache
- [x] PHP `tests/MySQLNoBackslashEscapesTest.php`: 26 passed; mutation 11 of 26 failed
- [x] PHP `tests/MySQLTransportTest.php`: RED on v3 (2 of 3), GREEN (3); mutations: no TLS flags, no fallback, no empty key
- [ ] Ruby `spec/mysql_no_backslash_escapes_spec.rb` and `spec/mysql_transport_spec.rb`: CI only so far; mutation proof owed
- [x] Gate entries proven by mutation in PHP, Python and Ruby

## Bugs
- [ ] Ruby can't load the mysql2 gem on the Windows dev box: its MSYS2 keyring (msys2-keyring 1~20251012) doesn't trust the key that signs the current package databases, so `pacman -S mingw-w64-ucrt-x86_64-libmariadbclient` can't verify anything. Needs the owner's call: `ridk install 2` (full MSYS2 update) or a newer keyring.
- [ ] tina4-php `DatabaseConnectTimeoutTest`: the Firebird case against an unroutable host takes 23s on Windows; fails on v3 too, unrelated.

## Pull requests
- tina4stack/tina4-nodejs#318 (supersedes #317)
- tina4stack/tina4-python#442
- tina4stack/tina4-php#504 (guard test), tina4stack/tina4-php#505 (transport)
- tina4stack/tina4-ruby#270
- this plan and the lab recipe: tina4stack/tina4-documentation#284

## Commits
- tina4-nodejs `59b813c9` orm: raise mysql2 floor to 3.26 and use TLS when MySQL offers it
- tina4-nodejs `61dc42d1` session: encrypt the SQL Server session store's connection
- tina4-nodejs `686aedde` test: reference mssqlTls.ts from the SQL Server session test
- tina4-python `ee54801c` database: guard MySQL parameters under NO_BACKSLASH_ESCAPES
- tina4-python `fda1f508` database: pin the MySQL transport and register mysql-notls in the gate
- tina4-python `79647ea6` ci: find the MySQL service container apart from mysql-notls
- tina4-php `c9e92192` database: guard MySQL parameters under NO_BACKSLASH_ESCAPES
- tina4-php `56906c81` database: connect to MySQL over TLS when offered
- tina4-ruby `a0bc25a` database: guard MySQL parameters under NO_BACKSLASH_ESCAPES
- tina4-ruby `cec6ca3` database: pin the MySQL transport and register mysql-notls in the gate

## Status: In Progress
