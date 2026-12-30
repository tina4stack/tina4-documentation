# Lab test verification recipe

Run the full test suite for all four Tina4 frameworks green on the .99 lab in
minutes, not an afternoon. `lab-verify.sh` provisions the services and runs each
suite as root with the correct environment. This file records WHY each step
exists, so the next person does not rediscover it the hard way.

## Run it

On the lab (a user with passwordless sudo):

```bash
cd ~/rel-3.13.132/tina4-documentation/scripts   # or wherever this repo is checked out
sudo ./lab-verify.sh all                          # provision + run all four
sudo ./lab-verify.sh python                       # or one framework
sudo ./lab-verify.sh provision                     # just (re)provision services
```

Expected result: `PASS` for all four. The only skips are environment-gated
(graph databases, an OIDC provider, an absent optional extension). There must be
zero failures.

Inputs (override via env):

| Var | Default | What |
| --- | --- | --- |
| `TINA4_LAB_ENV` | `~/tina4-test-env-126.sh` | service credentials + `TINA4_TEST_*` vars |
| `TINA4_REL_DIR` | `~/rel-3.13.132` | directory holding the four framework clones |
| `TINA4_FB_CONTAINER` | `tina4-lab-firebird` | Firebird docker container name |
| `TINA4_MAIL_INFRA_DIR` | `~/tina4-lab-mail-infra` | CA and certs for the TLS mail servers |

Run as root: the session and permission tests drop `CAP_DAC_OVERRIDE`, so they
only assert correctly under a real root process.

## The provisioning steps, and why

### Firebird WireCrypt (the Node killer)

With `WireCrypt = Disabled` in `firebird.conf`, every `node-firebird` attach fails
with "Unavailable database", while the native Python, PHP and Ruby clients still
connect, so only Node breaks. With `WireCrypt = Enabled` all four connect. The
recipe checks the value and, only if it is not `Enabled`, sets it and restarts
the container.

An earlier version of this step forced `Disabled`. The lab never showed the bug
because the lab container's env (`FIREBIRD_CONF_WireCrypt=Enabled`) re-applies
`Enabled` on every start, so the restart the step triggered undid its own change.
The Mac testbed, where `Disabled` stuck, exposed it.

### PostgreSQL per-framework databases

The four frameworks do NOT share one Postgres database. Python and PHP use
`tina4_py`, Ruby `tina4_rb`, Node `tina4_node`, and the two-database routing
tests use `tina4_analytics`. A missing one surfaces as
`database "tina4_node" does not exist`. The recipe creates all four (idempotent).

### Per-framework Firebird database

Each framework has its own file so parallel history never crosses:
`tina4_py.fdb`, `tina4_php.fdb`, `tina4_rb.fdb`, `tina4_node.fdb`. The env file
does not set `TINA4_TEST_FIREBIRD_URL`; the recipe sets it per framework.

### MinIO on port 9100

MinIO is published on host port 9100 (container 9000). The env file may still say
`:9000`; the recipe overrides `TINA4_TEST_S3_ENDPOINT` / `_URL` to `:9100`. A
closed 9100 means the S3 storage tests fail.

### TLS + AUTH mail servers

The Messenger transport specs drive real mail servers over STARTTLS, implicit TLS
and AUTH, with certificate verification on. Under `TINA4_REQUIRE_SERVICES=1` they
fail when the servers or the two variables are missing. The recipe ports
tina4-ruby's `spec/support/mail-infra.sh` into `lab-verify.sh`, so it does not
depend on any framework checkout. It uses the same images, ports, account and
cert recipe:

| Port (127.0.0.1) | Server | Used for |
| --- | --- | --- |
| 4025 | GreenMail SMTP, AUTH required | auth accepted and refused |
| 4465 | GreenMail SMTPS, implicit TLS | `encryption: "ssl"` |
| 4143 | GreenMail IMAP, LOGIN required | wrong-password negative |
| 4993 | GreenMail IMAPS, implicit TLS | `imap_encryption: "tls"` |
| 4587 | Mailpit SMTP, STARTTLS required + AUTH | `encryption: "starttls"` |
| 4825 | Mailpit HTTP API | proves the STARTTLS mail arrived |
| 4144 | Dovecot IMAP, STARTTLS | `imap_encryption: "starttls"` |

The containers are `tina4-lab-mail-greenmail`, `tina4-lab-mail-mailpit` and
`tina4-lab-mail-dovecot` (`--restart unless-stopped`). Their ports stay clear of
the plain GreenMail (3025/3143) and the auth GreenMail (3925/3943). A throwaway CA
and a server certificate for `localhost` and `127.0.0.1` live in
`TINA4_MAIL_INFRA_DIR` (default `~/tina4-lab-mail-infra`), not `/tmp`, because the
containers bind-mount them.

Unlike `mail-infra.sh`, which recreates its containers on every run, the recipe
is safe to rerun while other workers are using the servers. It only recreates a
container that is missing, stopped, or was started with a different CA (it checks
the `tina4.mail.ca` label). It only regenerates the certs when they are missing
or within 30 days of expiry, and a `flock` lets one provisioner run at a time.
`load_env` exports `TINA4_TEST_MAIL_TLS_HOST=127.0.0.1` and
`TINA4_TEST_MAIL_TLS_CA_FILE=<dir>/certs/ca.crt`. These are the canonical names
that Python, PHP and Node will read too.

Because the specs fix the ports, only one set of these servers can run per docker
host. Do not also run `mail-infra.sh` on the lab: it would try to bind the same
ports.

### Fresh Mongo per run

All four frameworks share one Mongo (`mongodb://localhost:27017`, database
`tina4`). A leftover queue index from another framework or an older version used
to collide (`IndexKeySpecsConflict`). The recipe drops the `tina4` database
before each framework runs. (The PHP MongoBackend also now tolerates a
pre-existing same-keys index, so this is belt and braces.)

### MySQL over TCP, not a socket

`mysql2`/`libmysqlclient` connects over a UNIX socket whenever the host is
`localhost`, ignoring the port, and the lab MySQL is a TCP-only container with no
socket. The recipe exports `TINA4_TEST_MYSQL_HOST=127.0.0.1` to force TCP.

### A second MySQL 8 without TLS

The MySQL transport tests in all four frameworks need a server that offers no
TLS. On it, a `mysql_native_password` account must still connect in plaintext,
and a `caching_sha2_password` login must be refused, because finishing it would
mean fetching the server's RSA key over plaintext. Python's mysql-connector
refuses that login, and the other three were brought into line with it.

The recipe starts `tina4-lab-mysql-notls` (`mysql:8 --tls-version=
--mysql-native-password=ON`, `--restart unless-stopped`) on 127.0.0.1:3307. It
creates two accounts, and `load_env` exports their URLs:

| Account | Plugin | Variable |
| --- | --- | --- |
| `tina4native` | `mysql_native_password` | `TINA4_TEST_MYSQL_NOTLS_URL` |
| `tina4sha2` | `caching_sha2_password` | `TINA4_TEST_MYSQL_NOTLS_SHA2_URL` |

`tina4sha2` must never have logged in. Once a client finishes a full
`caching_sha2_password` login, the server caches it, and later logins skip the
RSA step until `FLUSH PRIVILEGES` or a restart. An old driver or a mutation proof
can do that, and the refusal case would then pass for the wrong reason. So the
recipe runs `FLUSH PRIVILEGES` on this container every time; it touches nothing
else. A running container is left alone.

Readiness is a TCP ping: the image's first-run temporary server listens on the
socket only. The accounts are created over the socket, which MySQL treats as a
secure transport. The require-services gate knows the `mysql-notls` tag in all
four frameworks, so with the URLs exported the tests run rather than skip.

### PHP: grpc and openswoole are fork-hostile

Neither is a tina4-php dependency; they were added to the lab PHP for other work.
`grpc` runs background threads whose mutexes `pcntl_fork` copies in their locked
state, so forked test children deadlock on `futex_wait` before doing anything and
the suite wedges. `openswoole` (with `enable_coroutine=On`) breaks the fork-based
worker pool so `ServerWorkerPoolTest` reports one worker. The recipe runs the main
suite with a filtered `conf.d` that excludes both, then runs `AppInvokeSwooleTest`
alone with openswoole loaded (it skips cleanly without it).

### Ruby: optional bundler groups

The `fb` (Firebird) and `ruby-odbc` gems live in OPTIONAL bundler groups. Two
traps: a local `.bundle/config` `with` value beats the `BUNDLE_WITH` env var, and
`BUNDLE_WITH` must be COLON-separated (a space-separated value is read as one
nonexistent group). The recipe sets the groups in `.bundle/config` directly
(`bundle config set --local with "databases:firebird:odbc"`), which survives a
`git reset --hard` because `.bundle/config` is untracked, then `bundle install`.

## Code fixes that shipped in 3.13.132 alongside this recipe

These were real bugs found while getting the suites green; they live in the
framework repos, not here:

- tina4-python: `FirebirdAdapter.execute` read `cursor.rowcount` unconditionally,
  and the modern firebird-driver raises `InterfaceError` on a DDL statement (no
  row count), so every `CREATE`/`DROP TABLE` blew up and the run appeared to hang.
  Guarded so DDL yields 0 affected.
- tina4-php: the concurrent `getNextId` test forked with `pcntl_fork` (deadlocks
  under grpc/openswoole); rewritten to spawn fresh processes with `proc_open`. And
  `MongoBackend.ensureIndexes` now tolerates a pre-existing index on the same keys
  under a different name.
- tina4-ruby: the session-engines spec's out-of-band mysql2 reader now rewrites
  `localhost` to `127.0.0.1` to force TCP.

## Known-good result (2026-09-04, run as root)

| Framework | Result |
| --- | --- |
| Python | 6028 passed, 0 failed |
| PHP | 0 failed, 0 errors |
| Ruby | 5733 passed, 0 failed |
| Node | 9070 passed, 0 failed, typecheck clean |
