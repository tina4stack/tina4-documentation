# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
#
# SOURCE this (do not run it) in the shell that runs a suite:
#
#   . lab/lab-env.sh              CI-identical database names (tina4_py, tina4_test, test.fdb)
#   . lab/lab-env.sh python       per-framework names, so four suites can run at once:
#   . lab/lab-env.sh php          PG tina4_<fw> (as each repo's CI), MySQL/MSSQL
#   . lab/lab-env.sh ruby         tina4_test_<fw>, Firebird tina4_<fw>.fdb
#   . lab/lab-env.sh nodejs
#
#   TINA4_LAB_MONGO_RS=1 . lab/lab-env.sh ...   CI's second Mongo pass: point the
#                                               Mongo names at the MongoDB 8 replica set
#
# Exports the canonical TINA4_TEST_* set (ADR-0038) for the services lab/up
# starts, plus TINA4_REQUIRE_SERVICES=1, so a skip for a service the lab provides
# FAILS the run instead of passing green. Only canonical names: no aliases
# (_USER, _PASS, POSTGRES_URL, CACHE_*, MONGO_URL) are set, so a test still reading
# one fails loudly here instead of finding a value.
#
# Not set, deliberately:
#   - the test-owned fixtures (TINA4_TEST_MODE, _NO_REDIS_DRIVER, _WRITE_PATH_*,
#     _FROM_*, _ENV_DB_URL, _DB_PATH, _LATE_ROUTE_MARKER, _SWOOLE): a test sets
#     these itself; exporting one flips it into the wrong branch.
#   - TINA4_TEST_ULTIPA_URL: Ultipa CE is not distributed as an image (licence:
#     personal / non-commercial). Its specs skip with [needs:ultipa], which the
#     gate excuses only while this name is unset.
#   - TINA4_TEST_FIREBIRD_PATH: no suite reads it today.
#
# HOME ISOLATION. Some suites write into the home directory (the skills-install
# tests rewrote 38 files in a real ~/.claude/skills on 2026-12-04). So HOME and
# USERPROFILE are pointed at a throwaway directory: TINA4_TEST_HOME if the caller
# set it, otherwise a fresh per-run temp directory. The real values are kept in
# TINA4_LAB_REAL_HOME / TINA4_LAB_REAL_USERPROFILE. Source this only in the shell
# that runs the suite: git, gh and ssh in the same shell lose ~/.gitconfig and
# ~/.ssh. TINA4_LAB_ISOLATE_APPDATA=1 also moves APPDATA and LOCALAPPDATA (off by
# default: uv, composer and npm keep their caches there).

_lab_dir="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
# Native Windows programs (php.exe, ruby, node, python) need C:/... paths, not
# Git Bash's /c/...; cygpath -m gives the forward-slash form all of them accept.
if command -v cygpath >/dev/null 2>&1; then _lab_native="$(cygpath -m "$_lab_dir")"; else _lab_native="$_lab_dir"; fi
_lab_state="${TINA4_LAB_STATE:-$_lab_native/.state}"
_lab_ca="$_lab_state/certs/ca.crt"

case "${1:-}" in
  "")            _fw="" ;;
  python|py)     _fw=py ;;
  php)           _fw=php ;;
  ruby|rb)       _fw=rb ;;
  nodejs|node)   _fw=node ;;
  *) echo "lab-env.sh: unknown framework '$1' (python|php|ruby|nodejs)" >&2; return 1 2>/dev/null || exit 1 ;;
esac

# Cache isolation. All four frameworks' cache backends share the key prefix
# "tina4:cache:" and clear() deletes everything under it, so two suites on one
# Redis database wipe each other ("a cleared cache must report zero: 4 == 0").
# Each framework therefore gets its own Redis / Valkey database index and its own
# memcached instance (memcached has no namespaces; a flush empties the server).
#   plain Redis + Valkey index: none -> db 0 (CI), python 1, php 2, ruby 3, nodejs 4
#   auth Redis index:           none -> 3 (CI), python 11, php 12, ruby 13, nodejs 14
#     (the auth Redis is its own server; 11-14 keep clear of CI's 3, which a
#     no-argument run uses, so no framework shares a database with it)
#   memcached port:             none -> 24109 (CI), python 24127, php 24128, ruby 24129, nodejs 24130
if [ -n "$_fw" ]; then
  _pg_db="tina4_$_fw"; _sql_db="tina4_test_$_fw"; _fdb="tina4_$_fw.fdb"
  case "$_fw" in rb) _pg_db2=tina4_rb2 ;; node) _pg_db2=tina4_py ;; *) _pg_db2=tina4_analytics ;; esac
  case "$_fw" in py) _rdb=1 ;; php) _rdb=2 ;; rb) _rdb=3 ;; node) _rdb=4 ;; esac
  _redis_sfx="/$_rdb"; _auth_db=$((_rdb + 10)); _mc_port=$((24126 + _rdb))
else
  _pg_db=tina4_py; _sql_db=tina4_test; _fdb=test.fdb; _pg_db2=tina4_analytics
  _redis_sfx=""; _auth_db=3; _mc_port=24109
fi

# ---- the gate ---------------------------------------------------------------
export TINA4_REQUIRE_SERVICES=1
export TINA4_REQUIRE_OIDC=1            # arms the real Keycloak login flow tests
export TINA4_NO_BROWSER=true           # shared machine: no test opens a browser tab

# ---- PostgreSQL 16 (24101) + PostGIS 16-3.4 (24102) ------------------------------
export TINA4_TEST_PG_HOST=127.0.0.1 TINA4_TEST_PG_PORT=24101
export TINA4_TEST_PG_USERNAME=tina4 TINA4_TEST_PG_PASSWORD=tina4
export TINA4_TEST_PG_DB="$_pg_db" TINA4_TEST_PG_DB_2="$_pg_db2"
export TINA4_TEST_PG_URL="postgres://tina4:tina4@127.0.0.1:24101/$_pg_db"
export TINA4_TEST_POSTGIS_URL="postgres://tina4:tina4@127.0.0.1:24102/tina4_gis"

# ---- MySQL 8 (24103) ----------------------------------------------------------
export TINA4_TEST_MYSQL_HOST=127.0.0.1 TINA4_TEST_MYSQL_PORT=24103
export TINA4_TEST_MYSQL_USERNAME=tina4 TINA4_TEST_MYSQL_PASSWORD=tina4 TINA4_TEST_MYSQL_DB="$_sql_db"
export TINA4_TEST_MYSQL_URL="mysql://tina4:tina4@127.0.0.1:24103/$_sql_db"

# ---- MSSQL 2022 (24104) -------------------------------------------------------
export TINA4_TEST_MSSQL_HOST=127.0.0.1 TINA4_TEST_MSSQL_PORT=24104
export TINA4_TEST_MSSQL_USERNAME=sa TINA4_TEST_MSSQL_PASSWORD='TinaSQL123!Secure' TINA4_TEST_MSSQL_DB="$_sql_db"
# The password's "!" is written as each repo's CI writes it: raw in python, ruby and
# nodejs, percent-encoded (%21) in php. Both are valid URL userinfo.
if [ "$_fw" = php ]; then _mssql_pw='TinaSQL123%21Secure'; else _mssql_pw='TinaSQL123!Secure'; fi
# ?trustServerCertificate=true is a LAB-ONLY, explicit opt-in (ADR-0113 connection
# option): mssql:2022 presents a self-signed certificate, and ext-sqlsrv with ODBC
# Driver 18 on Windows verifies by default. Never trust a CA machine-wide instead.
export TINA4_TEST_MSSQL_URL="mssql://sa:$_mssql_pw@127.0.0.1:24104/$_sql_db?trustServerCertificate=true"

# ---- Firebird 5.0.2 (24105) ---------------------------------------------------
export TINA4_TEST_FIREBIRD_HOST=127.0.0.1 TINA4_TEST_FIREBIRD_PORT=24105
export TINA4_TEST_FIREBIRD_USERNAME=SYSDBA TINA4_TEST_FIREBIRD_PASSWORD=masterkey
export TINA4_TEST_FIREBIRD_URL="firebird://SYSDBA:masterkey@127.0.0.1:24105//var/lib/firebird/data/$_fdb"

# ---- ODBC: the PostgreSQL ODBC driver against tina4_odbc ---------------------
# Needs the psqlODBC CLIENT driver installed on the host (Windows: "PostgreSQL
# Unicode(x64)"; Linux unixODBC + odbc-postgresql: "PostgreSQL Unicode").
case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) _odbc_driver='PostgreSQL Unicode(x64)' ;; *) _odbc_driver='PostgreSQL Unicode' ;; esac
export TINA4_TEST_ODBC_DSN="DRIVER={$_odbc_driver};SERVER=127.0.0.1;PORT=24101;DATABASE=tina4_odbc;UID=tina4;PWD=tina4"
export TINA4_TEST_ODBC_AUTH_DSN="DRIVER={$_odbc_driver};SERVER=127.0.0.1;PORT=24101;DATABASE=tina4_odbc"
export TINA4_TEST_ODBC_USERNAME=tina4 TINA4_TEST_ODBC_PASSWORD=tina4

# ---- Redis 7 (24106), auth Redis (24107), Valkey 8 (24108), memcached 1.6 (24109,
#      per framework 24127-24130). Indexes and ports: see "Cache isolation" above.
# _HOST/_PORT carry no index: a test that builds its own URL from them lands in
# db 0, shared by everyone. Read the _URL.
export TINA4_TEST_REDIS_HOST=127.0.0.1 TINA4_TEST_REDIS_PORT=24106
export TINA4_TEST_REDIS_URL="redis://127.0.0.1:24106$_redis_sfx"
export TINA4_TEST_REDIS_AUTH_URL="redis://:s3cret@127.0.0.1:24107/$_auth_db"
export TINA4_TEST_VALKEY_HOST=127.0.0.1 TINA4_TEST_VALKEY_PORT=24108
export TINA4_TEST_VALKEY_URL="redis://127.0.0.1:24108$_redis_sfx"
export TINA4_TEST_MEMCACHED_HOST=127.0.0.1 TINA4_TEST_MEMCACHED_PORT="$_mc_port"
export TINA4_TEST_MEMCACHED_URL="memcached://127.0.0.1:$_mc_port"

# ---- MongoDB 7 (24110); MongoDB 8 replica set rs0 (24111) ----------------------
if [ "${TINA4_LAB_MONGO_RS:-}" = "1" ]; then _mongo_port=24111; else _mongo_port=24110; fi
export TINA4_TEST_MONGO_HOST=127.0.0.1 TINA4_TEST_MONGO_PORT="$_mongo_port"
export TINA4_TEST_MONGO_URI="mongodb://127.0.0.1:$_mongo_port"

# ---- RabbitMQ 3 (24112, management 24113), Kafka 3.7.0 (24114), NATS 2.10 (24126)
export TINA4_TEST_RABBITMQ_HOST=127.0.0.1 TINA4_TEST_RABBITMQ_PORT=24112
export TINA4_TEST_RABBITMQ_URL="amqp://guest:guest@127.0.0.1:24112"
export TINA4_TEST_KAFKA_HOST=127.0.0.1 TINA4_TEST_KAFKA_PORT=24114
export TINA4_TEST_KAFKA_URL="127.0.0.1:24114"
export TINA4_TEST_KAFKA_CONTAINER=tina4-lab-kafka
export TINA4_TEST_NATS_URL="nats://127.0.0.1:24126"

# ---- MQTT: Mosquitto 2 (24118 anon, 24119 auth, 24120 TLS), EMQX 5.8 (24121) -----
export TINA4_TEST_MQTT_URL="mqtt://127.0.0.1:24118"
export TINA4_TEST_MQTT_AUTH_URL="mqtt://127.0.0.1:24119"
export TINA4_TEST_MQTT_TLS_URL="mqtts://127.0.0.1:24120"
export TINA4_TEST_MQTT_EMQX_URL="mqtt://127.0.0.1:24121"
export TINA4_TEST_MQTT_USERNAME=tina4 TINA4_TEST_MQTT_PASSWORD=testpass
export TINA4_TEST_MQTT_CA_FILE="$_lab_ca"

# ---- Mail: GreenMail plain (24116 SMTP, 24117 IMAP); TLS trio on its fixed ports
export TINA4_TEST_SMTP_HOST=127.0.0.1 TINA4_TEST_SMTP_PORT=24116
export TINA4_TEST_IMAP_HOST=127.0.0.1 TINA4_TEST_IMAP_PORT=24117
export TINA4_TEST_MAIL_TLS_HOST=127.0.0.1
export TINA4_TEST_MAIL_TLS_CA_FILE="$_lab_ca"

# ---- S3: MinIO (24115), minioadmin / minioadmin ------------------------------
# Canonical by the ADR-0038 amendment of 2026-12-04 (service S3, attribute URL).
# The suites still hardcode localhost:9100 until each repo reads this name.
export TINA4_TEST_S3_URL="http://127.0.0.1:24115"

# ---- Graph: Neo4j 5.26 (24122), Memgraph 2.21 (24123), ArangoDB 3.12 (24124) ----
export TINA4_TEST_NEO4J_URL="neo4j://neo4j:tina4-graph@127.0.0.1:24122"
export TINA4_TEST_MEMGRAPH_URL="memgraph://127.0.0.1:24123"
export TINA4_TEST_ARANGO_URL="arango://root:tina4@127.0.0.1:24124"
# Ultipa GQLDB CE (24131): not a container - a process in WSL, started by
# `bash lab/ultipa start` (licence and edge-id setup are explained there).
export TINA4_TEST_ULTIPA_URL="ultipa://admin:Tina4-graph1@127.0.0.1:24131/default"

# ---- OIDC: Keycloak 26.0 (24125), realm tina4-contract ------------------------
export TINA4_TEST_OIDC_ISSUER="http://127.0.0.1:24125/realms/tina4-contract"

# ---- HOME isolation -------------------------------------------------------------
if [ -z "${TINA4_LAB_REAL_HOME:-}" ]; then
  export TINA4_LAB_REAL_HOME="${HOME:-}" TINA4_LAB_REAL_USERPROFILE="${USERPROFILE:-}"
fi
if [ -n "${TINA4_TEST_HOME:-}" ]; then
  _lab_home="$TINA4_TEST_HOME"; mkdir -p "$_lab_home"
else
  _lab_home="$(mktemp -d "${TMPDIR:-/tmp}/tina4-test-home.XXXXXX")"
fi
if command -v cygpath >/dev/null 2>&1; then
  # C:/... (cygpath -m) for HOME, so native php/ruby/node/python read a real path.
  export HOME="$(cygpath -m "$_lab_home")" USERPROFILE="$(cygpath -w "$_lab_home")"
else
  export HOME="$_lab_home" USERPROFILE="$_lab_home"
fi
if [ "${TINA4_LAB_ISOLATE_APPDATA:-}" = "1" ]; then
  mkdir -p "$_lab_home/AppData/Roaming" "$_lab_home/AppData/Local"
  if command -v cygpath >/dev/null 2>&1; then
    export APPDATA="$(cygpath -w "$_lab_home/AppData/Roaming")" LOCALAPPDATA="$(cygpath -w "$_lab_home/AppData/Local")"
  else
    export APPDATA="$_lab_home/AppData/Roaming" LOCALAPPDATA="$_lab_home/AppData/Local"
  fi
fi

[ -s "$_lab_ca" ] || echo "lab-env.sh: warning: $_lab_ca is missing - run lab/up first" >&2
echo "tina4-lab env loaded (${1:-CI names}); HOME=$HOME" >&2
unset _lab_dir _lab_native _lab_state _lab_ca _fw _pg_db _pg_db2 _sql_db _fdb _odbc_driver _mssql_pw _mongo_port _rdb _redis_sfx _auth_db _mc_port _lab_home
