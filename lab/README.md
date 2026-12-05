# tina4-lab

Every service the four framework suites need (tina4-python, tina4-php,
tina4-ruby, tina4-nodejs), in one compose project. A full suite then runs under
`TINA4_REQUIRE_SERVICES=1`, zero skips for anything the lab provides, on a
developer box: on Windows natively, and on Linux through WSL.

| file | what it does |
| ---- | ------------ |
| `compose.yaml` | the services: `tina4-lab-*` containers, volumes and network, loopback ports 24101-24130 (plus the fixed TLS-mail ports), images copied from the repos' CI |
| `up` | `bash lab/up [service...]`: start, then wait until every service is healthy (healthy = databases created, replica set initiated, realm imported); exit 1 names any that is not |
| `check` | `bash lab/check`: runtime checks a healthcheck cannot see (memcached clock vs the host), repaired and logged to `.state/check.log` |
| `down` | `bash lab/down` stops the lab, keeping data; `--volumes` wipes it |
| `ultipa` | `bash lab/ultipa start\|stop\|status`, in WSL: the Ultipa graph database (Community Edition) on 24131, a process rather than a container; see "Ultipa" below |
| `lab-env.sh`, `lab-env.ps1` | source in the shell that runs a suite: the canonical `TINA4_TEST_*` set (ADR-0038), `TINA4_REQUIRE_SERVICES=1`, per-framework databases / cache indexes / memcached with `python\|php\|ruby\|nodejs`, and a throwaway `HOME` |
| `wsl-test`, `wsl-test.ps1` | run a framework's full suite on Linux (WSL Ubuntu) against the lab, CI-style, and print the summary line |

Ports, credentials and the known pitfalls are listed at the top of
`compose.yaml` and in each env file. The decision record is ADR-0038 (the
canonical names); the plan is `plan/v3/windows-test-suites.md`.

## Windows (Git Bash or PowerShell)

```bash
bash lab/up
. lab/lab-env.sh python        # PowerShell: . .\lab\lab-env.ps1 python
cd ../tina4-python && uv run pytest tests/
```

PowerShell 5.1 refuses unsigned scripts; start it with
`powershell -ExecutionPolicy Bypass`.

## Linux suites in WSL (`lab/wsl-test`)

The same suites on Linux, so the POSIX-only tests (symlinks, fork, signals,
Unix sockets, file modes) run locally instead of only in GitHub's queue. The lab
stays on Docker Desktop; WSL reaches it on `127.0.0.1` exactly as Windows does.

```bash
# inside WSL
bash /mnt/c/.../tina4-documentation/lab/wsl-test python                  # v3
bash /mnt/c/.../tina4-documentation/lab/wsl-test php fix/my-branch
bash /mnt/c/.../tina4-documentation/lab/wsl-test ruby pr/412 spec/orm_spec.rb
```
```powershell
# from Windows
powershell -ExecutionPolicy Bypass -File lab\wsl-test.ps1 nodejs v3
```

What it does:

- **Refuses first, and names the fix, rather than run a partial suite.**
  - It refuses if the language toolchain is missing. Windows binaries on WSL's
    PATH (`/mnt/c/...composer`, `bundle`, `php.exe`) are ignored, so they never
    stand in for a missing Linux toolchain.
  - It refuses if a native client package from CI's workflow is missing, unless
    `TINA4_WSL_ALLOW_MISSING_CLIENTS=1` says to run anyway and accept those failures.
  - It refuses if the lab is not answering.
  - It never installs anything system-level.
- **Keeps a WSL-native clone per repo** in `~/tina4-test/<repo>` (override:
  `TINA4_WSL_ROOT`), never on `/mnt/c`: 9p is slow, and a Windows checkout has
  CRLF endings and loses exec bits and symlinks. Each run fetches and checks out
  the ref detached. `git clean` resets the tree and keeps `.venv`, `vendor`,
  `node_modules` and `.bundle`, so installs are incremental. It never runs `rm -rf`.
- **Sources `lab-env.sh <fw>`**, which gives the per-framework databases,
  `TINA4_REQUIRE_SERVICES=1` and a throwaway `HOME`. The package caches (uv, npm,
  composer) stay in the real home. The lab's CA is found from the running
  mosquitto container's mount (`TINA4_LAB_STATE` overrides it).
- **Uses the native tina4 CLI that CI pins** (3.8.98; `TINA4_WSL_CLI_VERSION`
  overrides it). It is fetched as CI fetches it, the GitHub release checked
  against `SHA256SUMS`, into `~/tina4-test/bin`, and put first on PATH. A
  pip-installed `tina4` console script is a different program, and the metrics
  and CLI-handoff tests fail on it.
- **Installs and runs as CI does:**
  - `uv sync --extra test --extra neo4j --extra arango --extra ultipa` + `pytest tests/`
    (the graph drivers because the lab runs the graph engines). Extra args replace
    `tests/`, so `wsl-test python v3 tests/test_graph.py` runs only that file;
  - ext-interbase built from FirebirdSQL/php-firebird as CI builds it, but user-level
    (`~/tina4-test/php-ext`, loaded through `PHP_INI_SCAN_DIR`), then
    `composer install` + `phpunit`;
  - ext-grpc (for the Ultipa driver) built from the PECL release, pinned by version and
    sha256, user-level the same way; the first build takes about 10 minutes. Then
    `composer require tina4stack/ultipa` in the throwaway clone (it is only a `suggest`);
  - `bundle install` (`BUNDLE_WITH=databases:mysql:odbc:firebird:graph`) + `rspec`;
  - `npm ci` (+ `node-firebird --no-save`, as CI's Firebird job) + `npm test`. Extra
    args for nodejs are test files, each run with `npx tsx`.
- **Logs and reports:** the log goes to `~/tina4-test/logs/`, and the last line
  is `== SUMMARY <fw> @ <sha> (<ref>): <the runner's own summary line>`. The
  exit status is the suite's.

Differences from CI, stated so a mismatch is not chased as a regression:
- The lab provides Firebird, Neo4j, Memgraph, ArangoDB, Ultipa, Keycloak and NATS,
  which CI's test job does not. Those tests RUN here and are excused skips in CI.
- CI splits pytest into 4 groups and runs Firebird and the Mongo 8 replica set
  in separate jobs/steps; here it is one full run against Mongo 7.
- Versions: PHP 8.4 here (CI's test job pins 8.2), Ruby 3.3.10 (CI runs 3.2 and 4.0),
  Python from the repo's .python-version via uv and Node 22 (both as CI).

### One-time toolchain install (WSL Ubuntu 24.04, needs sudo, the owner runs it)

```bash
# native client libraries, as the repos' CI workflows install them
sudo apt-get update
sudo apt-get install -y build-essential git curl \
  unixodbc unixodbc-dev odbc-postgresql libfbclient2 firebird-dev \
  librdkafka-dev default-libmysqlclient-dev freetds-dev libpq-dev

# Python: uv (user-level, no sudo). uv follows the repo's .python-version (3.13 on
# v3) and fetches that Python itself, as CI's `uv sync` does.
curl -LsSf https://astral.sh/uv/install.sh | sh

# PHP 8.4 from ppa:ondrej/php, with CI's extension set. php8.4-sybase (pdo_dblib)
# is required: CI disables sqlsrv on Linux, so the live MSSQL tests run on FreeTDS.
sudo add-apt-repository -y ppa:ondrej/php
sudo apt-get update
sudo apt-get install -y php8.4-cli php8.4-dev php8.4-pgsql php8.4-mysql php8.4-sybase   php8.4-sqlite3 php8.4-odbc php8.4-interbase php8.4-mbstring php8.4-curl   php8.4-xml php8.4-zip php8.4-imap php8.4-mongodb composer
# php8.4-interbase ships only pdo_firebird. The native ext-interbase (ibase_*)
# exists for no PHP 8 distro package; CI builds it from FirebirdSQL/php-firebird,
# and lab/wsl-test does the same, user-level, which is why php8.4-dev (phpize) is here.
# Ubuntu's composer package can pull in a newer PHP and repoint `php`; pin it:
sudo update-alternatives --set php /usr/bin/php8.4
php -v | head -1        # must say 8.4 (lab/wsl-test refuses otherwise)

# Ruby 3.3.10 via rbenv (user-level; lab/wsl-test runs `rbenv init` itself)
git clone https://github.com/rbenv/rbenv.git ~/.rbenv
git clone https://github.com/rbenv/ruby-build.git ~/.rbenv/plugins/ruby-build
sudo apt-get install -y libssl-dev libyaml-dev zlib1g-dev libffi-dev libreadline-dev
~/.rbenv/bin/rbenv install 3.3.10 && ~/.rbenv/bin/rbenv global 3.3.10
~/.rbenv/shims/gem install bundler

# Node 22+ (CI uses 22): already present on Ubuntu installs that have it;
# otherwise use NodeSource's 22.x repository.
```

`bash lab/wsl-test <fw>` then reports exactly what, if anything, is still
missing.

## Ultipa (`lab/ultipa`)

Ultipa publishes its Community Edition as one Linux binary, not an image, so the lab
runs it as a process in WSL instead of in `compose.yaml`. WSL forwards `127.0.0.1`,
so suites on the Windows side reach it on the same address.

```bash
# once, user-level (no sudo): the official installer checks Ultipa's published sha256
curl -fsSL https://download.ultipa.com/gqldb/install.sh | ULTIPA_INSTALL_DIR="$HOME/.local/bin" sh

bash lab/ultipa start      # from Windows: wsl -d Ubuntu -- bash lab/ultipa start
```

- **Where it lives:** `127.0.0.1:24131`, RBAC on, `admin` / the lab password in
  `lab-env.sh`, data under `~/tina4-test/ultipa`. `stop` stops only the process
  `start` launched (by its pid file).
- **Edge ids:** Ultipa 6.3 creates a graph with edge ids off, and the Tina4 graph
  layer returns an id for every edge, so `addEdge` / `add_edge` fails on a fresh
  graph with "EDGE_ID is not enabled". `start` runs
  `ALTER GRAPH default SET EDGE_ID ENABLED` (safe to repeat) through the
  tina4-ultipa client, fetched by `uv`. An app on Ultipa needs the same step.
- **Not in CI:** the Community Edition is for personal and non-commercial use, and
  its notice forbids running it in any hosted environment. GitHub's runners are one,
  so the Ultipa tests run in this lab only.
