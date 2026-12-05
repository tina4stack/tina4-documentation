# Copyright (c) 2026 Code Infinity
# SPDX-License-Identifier: MPL-2.0
#
# DOT-SOURCE this (do not run it) in the PowerShell session that runs a suite:
#
#   . .\lab\lab-env.ps1              CI-identical database names
#   . .\lab\lab-env.ps1 python       per-framework names (python|php|ruby|nodejs),
#                                    so four suites can run at once
#   $env:TINA4_LAB_MONGO_RS = '1'; . .\lab\lab-env.ps1 ...   CI's MongoDB 8 replica-set pass
#
# The same canonical TINA4_TEST_* set (ADR-0038) as lab-env.sh, value for value;
# see that file for why each name is or is not set. Plus TINA4_REQUIRE_SERVICES=1.
#
# HOME ISOLATION: HOME and USERPROFILE point at $env:TINA4_TEST_HOME if set, else
# at a fresh per-run temp directory, because some suites write into the home
# directory (a real ~/.claude/skills was rewritten on 2026-12-04). The real values
# are kept in TINA4_LAB_REAL_HOME / TINA4_LAB_REAL_USERPROFILE. Use this session
# only for the suite: git, gh and ssh here lose ~/.gitconfig and ~/.ssh.
# $env:TINA4_LAB_ISOLATE_APPDATA = '1' also moves APPDATA and LOCALAPPDATA.
param([string]$Framework = '')

$labDir = ($PSScriptRoot -replace '\\', '/')
$labState = if ($env:TINA4_LAB_STATE) { $env:TINA4_LAB_STATE } else { "$labDir/.state" }
$labCa = "$labState/certs/ca.crt"

switch -Regex ($Framework) {
    '^$'              { $fw = '' }
    '^(python|py)$'   { $fw = 'py' }
    '^php$'           { $fw = 'php' }
    '^(ruby|rb)$'     { $fw = 'rb' }
    '^(nodejs|node)$' { $fw = 'node' }
    default { Write-Error "lab-env.ps1: unknown framework '$Framework' (python|php|ruby|nodejs)"; return }
}
if ($fw) {
    $pgDb = "tina4_$fw"; $sqlDb = "tina4_test_$fw"; $fdb = "tina4_$fw.fdb"
    $pgDb2 = switch ($fw) { 'rb' { 'tina4_rb2' } 'node' { 'tina4_py' } default { 'tina4_analytics' } }
} else {
    $pgDb = 'tina4_py'; $sqlDb = 'tina4_test'; $fdb = 'test.fdb'; $pgDb2 = 'tina4_analytics'
}
# Cache isolation (see lab-env.sh): Redis/Valkey index none->0, py 1, php 2, rb 3, node 4;
# auth Redis none->3, fw 11-14; memcached none->24109, fw 24127-24130.
$rdb = switch ($fw) { 'py' { 1 } 'php' { 2 } 'rb' { 3 } 'node' { 4 } default { 0 } }
$redisSfx = if ($fw) { "/$rdb" } else { '' }
$authDb = if ($fw) { $rdb + 10 } else { 3 }
$mcPort = if ($fw) { [string](24126 + $rdb) } else { '24109' }
$mssqlPw = if ($fw -eq 'php') { 'TinaSQL123%21Secure' } else { 'TinaSQL123!Secure' }
$mongoPort = if ($env:TINA4_LAB_MONGO_RS -eq '1') { '24111' } else { '24110' }
$odbcDriver = if ($IsLinux -or $IsMacOS) { 'PostgreSQL Unicode' } else { 'PostgreSQL Unicode(x64)' }

$vars = [ordered]@{
    TINA4_REQUIRE_SERVICES        = '1'
    TINA4_REQUIRE_OIDC            = '1'
    TINA4_NO_BROWSER              = 'true'

    TINA4_TEST_PG_HOST            = '127.0.0.1'
    TINA4_TEST_PG_PORT            = '24101'
    TINA4_TEST_PG_USERNAME        = 'tina4'
    TINA4_TEST_PG_PASSWORD        = 'tina4'
    TINA4_TEST_PG_DB              = $pgDb
    TINA4_TEST_PG_DB_2            = $pgDb2
    TINA4_TEST_PG_URL             = "postgres://tina4:tina4@127.0.0.1:24101/$pgDb"
    TINA4_TEST_POSTGIS_URL        = 'postgres://tina4:tina4@127.0.0.1:24102/tina4_gis'

    TINA4_TEST_MYSQL_HOST         = '127.0.0.1'
    TINA4_TEST_MYSQL_PORT         = '24103'
    TINA4_TEST_MYSQL_USERNAME     = 'tina4'
    TINA4_TEST_MYSQL_PASSWORD     = 'tina4'
    TINA4_TEST_MYSQL_DB           = $sqlDb
    TINA4_TEST_MYSQL_URL          = "mysql://tina4:tina4@127.0.0.1:24103/$sqlDb"

    TINA4_TEST_MSSQL_HOST         = '127.0.0.1'
    TINA4_TEST_MSSQL_PORT         = '24104'
    TINA4_TEST_MSSQL_USERNAME     = 'sa'
    TINA4_TEST_MSSQL_PASSWORD     = 'TinaSQL123!Secure'
    TINA4_TEST_MSSQL_DB           = $sqlDb
    # ?trustServerCertificate=true: LAB-ONLY explicit opt-in (ADR-0113 connection option).
    # mssql:2022's certificate is self-signed and ext-sqlsrv + ODBC Driver 18 verifies by
    # default. Never import a CA into the machine's certificate stores instead.
    TINA4_TEST_MSSQL_URL          = "mssql://sa:$mssqlPw@127.0.0.1:24104/${sqlDb}?trustServerCertificate=true"

    TINA4_TEST_FIREBIRD_HOST      = '127.0.0.1'
    TINA4_TEST_FIREBIRD_PORT      = '24105'
    TINA4_TEST_FIREBIRD_USERNAME  = 'SYSDBA'
    TINA4_TEST_FIREBIRD_PASSWORD  = 'masterkey'
    TINA4_TEST_FIREBIRD_URL       = "firebird://SYSDBA:masterkey@127.0.0.1:24105//var/lib/firebird/data/$fdb"

    TINA4_TEST_ODBC_DSN           = "DRIVER={$odbcDriver};SERVER=127.0.0.1;PORT=24101;DATABASE=tina4_odbc;UID=tina4;PWD=tina4"
    TINA4_TEST_ODBC_AUTH_DSN      = "DRIVER={$odbcDriver};SERVER=127.0.0.1;PORT=24101;DATABASE=tina4_odbc"
    TINA4_TEST_ODBC_USERNAME      = 'tina4'
    TINA4_TEST_ODBC_PASSWORD      = 'tina4'

    TINA4_TEST_REDIS_HOST         = '127.0.0.1'
    TINA4_TEST_REDIS_PORT         = '24106'
    TINA4_TEST_REDIS_URL          = "redis://127.0.0.1:24106$redisSfx"
    TINA4_TEST_REDIS_AUTH_URL     = "redis://:s3cret@127.0.0.1:24107/$authDb"
    TINA4_TEST_VALKEY_HOST        = '127.0.0.1'
    TINA4_TEST_VALKEY_PORT        = '24108'
    TINA4_TEST_VALKEY_URL         = "redis://127.0.0.1:24108$redisSfx"
    TINA4_TEST_MEMCACHED_HOST     = '127.0.0.1'
    TINA4_TEST_MEMCACHED_PORT     = $mcPort
    TINA4_TEST_MEMCACHED_URL      = "memcached://127.0.0.1:$mcPort"

    TINA4_TEST_MONGO_HOST         = '127.0.0.1'
    TINA4_TEST_MONGO_PORT         = $mongoPort
    TINA4_TEST_MONGO_URI          = "mongodb://127.0.0.1:$mongoPort"

    TINA4_TEST_RABBITMQ_HOST      = '127.0.0.1'
    TINA4_TEST_RABBITMQ_PORT      = '24112'
    TINA4_TEST_RABBITMQ_URL       = 'amqp://guest:guest@127.0.0.1:24112'
    TINA4_TEST_KAFKA_HOST         = '127.0.0.1'
    TINA4_TEST_KAFKA_PORT         = '24114'
    TINA4_TEST_KAFKA_URL          = '127.0.0.1:24114'
    TINA4_TEST_KAFKA_CONTAINER    = 'tina4-lab-kafka'
    TINA4_TEST_NATS_URL           = 'nats://127.0.0.1:24126'

    TINA4_TEST_MQTT_URL           = 'mqtt://127.0.0.1:24118'
    TINA4_TEST_MQTT_AUTH_URL      = 'mqtt://127.0.0.1:24119'
    TINA4_TEST_MQTT_TLS_URL       = 'mqtts://127.0.0.1:24120'
    TINA4_TEST_MQTT_EMQX_URL      = 'mqtt://127.0.0.1:24121'
    TINA4_TEST_MQTT_USERNAME      = 'tina4'
    TINA4_TEST_MQTT_PASSWORD      = 'testpass'
    TINA4_TEST_MQTT_CA_FILE       = $labCa

    TINA4_TEST_SMTP_HOST          = '127.0.0.1'
    TINA4_TEST_SMTP_PORT          = '24116'
    TINA4_TEST_IMAP_HOST          = '127.0.0.1'
    TINA4_TEST_IMAP_PORT          = '24117'
    TINA4_TEST_MAIL_TLS_HOST      = '127.0.0.1'
    TINA4_TEST_MAIL_TLS_CA_FILE   = $labCa

    TINA4_TEST_S3_URL             = 'http://127.0.0.1:24115'

    TINA4_TEST_NEO4J_URL          = 'neo4j://neo4j:tina4-graph@127.0.0.1:24122'
    TINA4_TEST_MEMGRAPH_URL       = 'memgraph://127.0.0.1:24123'
    TINA4_TEST_ARANGO_URL         = 'arango://root:tina4@127.0.0.1:24124'
    # Ultipa CE runs in WSL (wsl -d Ubuntu -- bash lab/ultipa start), reached through 127.0.0.1
    TINA4_TEST_ULTIPA_URL         = 'ultipa://admin:Tina4-graph1@127.0.0.1:24131/default'

    TINA4_TEST_OIDC_ISSUER        = 'http://127.0.0.1:24125/realms/tina4-contract'
}
foreach ($k in $vars.Keys) { Set-Item -Path "Env:$k" -Value $vars[$k] }

# ---- HOME isolation
if (-not $env:TINA4_LAB_REAL_HOME) {
    $env:TINA4_LAB_REAL_HOME = if ($env:HOME) { $env:HOME } else { $env:USERPROFILE }
    $env:TINA4_LAB_REAL_USERPROFILE = $env:USERPROFILE
}
if ($env:TINA4_TEST_HOME) {
    $labHome = $env:TINA4_TEST_HOME
} else {
    $labHome = Join-Path ([IO.Path]::GetTempPath()) ("tina4-test-home." + [Guid]::NewGuid().ToString('N').Substring(0, 8))
}
New-Item -ItemType Directory -Force -Path $labHome | Out-Null
$labHome = (Resolve-Path $labHome).Path
$env:HOME = $labHome
$env:USERPROFILE = $labHome
if ($env:TINA4_LAB_ISOLATE_APPDATA -eq '1') {
    $env:APPDATA = Join-Path $labHome 'AppData\Roaming'
    $env:LOCALAPPDATA = Join-Path $labHome 'AppData\Local'
    New-Item -ItemType Directory -Force -Path $env:APPDATA, $env:LOCALAPPDATA | Out-Null
}

if (-not (Test-Path $labCa)) { Write-Warning "lab-env.ps1: $labCa is missing - run lab/up first" }
$label = if ($Framework) { $Framework } else { 'CI names' }
Write-Host "tina4-lab env loaded ($label); HOME=$env:HOME"
