# Environment Variables

Every piece of Tina4 configuration lives in one file. A `.env` at the root of your project. All optional. All with sensible defaults. Identical across Python, PHP, Ruby, and Node.js. This chapter is the complete reference.

## How .env Files Work

A `.env` file is plain text. Key-value pairs. Nothing more.

```bash
# This is a comment
TINA4_DATABASE_URL=sqlite:///data/app.db
TINA4_DEBUG=true

# Blank lines are ignored

# Values with spaces need quotes
TINA4_MAIL_FROM="My App <noreply@example.com>"

# No quotes needed for simple values
TINA4_SECRET=my-secret-key-change-in-production
```

### Rules

Eight rules govern the format, and all four frameworks follow every one of them:

1. One variable per line.
2. Format is `KEY=VALUE`. Whitespace around the key is trimmed.
3. Lines starting with `#` are comments.
4. Blank lines are ignored.
5. A shell-style `export KEY=value` works. Paste straight from a shell profile.
6. An unquoted value ends at the first ` #`, so `KEY=value # note` sets `value`.
7. Quotes decide how the value is read:
   - Double quotes (`"value"`) strip the quotes, process `\n`, `\t` and `\\`, and expand `${VAR}` references. A `#` inside stays a `#`.
   - Single quotes (`'value'`) strip the quotes and change nothing else. No escapes, no expansion. This is how you keep a literal `${...}`.
8. `${VAR}` expands against variables already loaded plus the real environment. A name that resolves to nothing is left exactly as written and warned about, so a typo is visible instead of silently becoming an empty string. A bare `$OTHER_VAR` without braces is always a literal.

```
HOST=example.com
API=${HOST}/api          # becomes example.com/api
LITERAL='${HOST}/api'    # stays ${HOST}/api
```

A line the parser cannot use, one with no `=` or an invalid key, is skipped with a warning naming the line number. It never fails in silence, and one bad line never stops the rest of the file loading.

Simple format. No surprises. A developer who has never seen a `.env` file understands it in thirty seconds.

### The .env File Is Not Committed to Git

The `.env` file holds secrets. Database passwords. JWT keys. API tokens. It belongs in `.gitignore`. When you run `tina4 init`, the generated `.gitignore` already excludes it.

Commit a `.env.example` instead. Placeholder values. A map for the next developer:

```bash
# .env.example -- copy to .env and fill in real values
TINA4_DATABASE_URL=sqlite:///data/app.db
TINA4_DEBUG=false
TINA4_SECRET=CHANGE_ME
TINA4_MAIL_HOST=smtp.example.com
TINA4_MAIL_USERNAME=
TINA4_MAIL_PASSWORD=
```

The example file documents what the application expects. The real file stays on the machine that runs it. Never in the repository.

## The Priority Chain

Tina4 resolves every configurable value through a three-level chain:

```
Constructor argument  >  .env file  >  Hardcoded default
```

Three levels. Strict order. No exceptions.

1. **Constructor argument wins.** Pass a value in code and it overrides everything.
2. **.env file is second.** No code override? The `.env` value takes over.
3. **Default is last.** Neither code nor `.env` specifies a value? The framework's built-in default applies.

This pattern holds across all variables and all four language implementations. Learn it once. Apply it everywhere.

## Boolean Values

Environment variables are strings. The `.env` file has no concept of `true` or `false`. Tina4 recognises these values as truthy:

| Value | Treated as |
|-------|-----------|
| `true`, `True`, `TRUE` | `true` |
| `1` | `true` |
| `yes`, `Yes`, `YES` | `true` |
| `on`, `On`, `ON` | `true` |

**Everything else is `false`:**

| Value | Treated as |
|-------|-----------|
| `false`, `0`, `no`, `off` | `false` |
| _(empty string)_ | `false` |
| _(variable not set)_ | `false` |

Write whichever style your team prefers:

```bash
# All of these enable debug mode
TINA4_DEBUG=true
TINA4_DEBUG=1
TINA4_DEBUG=yes
```

---

## Complete .env Reference

### Server

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Bind address. `0.0.0.0` listens on all interfaces (required for Docker). `127.0.0.1` restricts to localhost. |
| `PORT` | See below | HTTP server port. Each framework has a unique default to avoid conflicts when running side-by-side. |
| `TINA4_DEBUG` | `false` | Master toggle. Enables debug overlay, full stack traces, Swagger UI, live reload, query logging. **Never `true` in production.** |

**Default ports by framework:**

| Framework | Default Port |
|-----------|-------------|
| PHP | `7145` |
| Python | `7146` |
| Ruby | `7147` |
| Node.js | `7148` |

### Authentication

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SECRET` | (none) | Secret key for JWT and form-token signing (HMAC). At least 32 bytes; generate one with `openssl rand -hex 32` and never commit it. There is no built-in default: a blank or shorter key is refused for signing and verifying, and the server will not start outside dev without a valid one. In dev a blank secret is generated into the gitignored `.env.local`. ADR-0079. |
| `TINA4_API_KEY` | _(none)_ | Static API key for machine callers. When set, a request with `Authorization: Bearer {TINA4_API_KEY}` passes the gate of every secured route. No user is attached, so a route with a `role()`/`can()` guard answers 403 to it. Read from the Bearer header only, never from a `formToken` field or the session. Unset or blank means no Bearer value counts as the key. |
| `TINA4_TOKEN_EXPIRES_IN` | `60` | Token lifetime in minutes. Read first: when both this and `TINA4_TOKEN_LIMIT` are set, this one wins. |
| `TINA4_TOKEN_LIMIT` | `60` | The older name for the token lifetime, read when `TINA4_TOKEN_EXPIRES_IN` is unset. |

Every token carries an expiry. A lifetime of `0` passed to `get_token()` / `getToken()` means the configured default, and so does a negative one (which also logs a warning). A lifetime setting that isn't a positive whole number (`abc`, `1.5`, `0`, `-5`) gives 60 minutes and logs one warning naming the setting.

A credential the request presents is judged where it sits. A Bearer token that fails is a 401, even if the session would have let the request in. The one exception is a failed token in the body `formToken` field: the gate moves on to the session, so a form from an old tab still posts while the session is live. The `FreshToken` header hands back the token that was sent, with the expiry it arrived with.

A route with a role or permission guard keeps that guard even when it is also marked public (`@noauth()`, `->noAuth()`, `.no_auth`, `.noAuth()`), in either order: no token is a 401 and the wrong role is a 403.

### CSRF Protection

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CSRF` | `false` | Enable CSRF token validation on POST/PUT/PATCH/DELETE. Set to `true` to turn it on; `false` turns it off again. |

CSRF is **off by default**. When enabled:
- POST/PUT/PATCH/DELETE requests must include a `formToken` in the request body or an `X-Form-Token` header.
- GET/HEAD/OPTIONS requests are not checked.
- Requests with a valid `Authorization: Bearer` token skip CSRF validation, and so do writes that carry `TINA4_API_KEY` as the Bearer value. A wrong key earns no exemption.
- The `Bearer` scheme is matched in any case (`bearer`, `BEARER`). A value with spaces around it doesn't exempt the write.
- Routes marked `@no_csrf()` (`->noCsrf()`, `.no_csrf`, `.noCsrf()`) skip CSRF validation. `@noauth()` does not.
- Tokens in query strings are **rejected** (security risk).

To turn it on:

```bash
TINA4_CSRF=true
```

### Database

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_DATABASE_URL` | `sqlite:///data/app.db` | Connection string. The URL scheme selects the driver. |
| `TINA4_DATABASE_USERNAME` | _(from URL)_ | Override the username in `TINA4_DATABASE_URL`. Useful when credentials contain special characters. |
| `TINA4_DATABASE_PASSWORD` | _(from URL)_ | Override the password in `TINA4_DATABASE_URL`. |
| `TINA4_AUTOCOMMIT` | `true` | Standalone writes auto-commit on their own connection (durable + visible across a pool); explicit transactions stay atomic. Set `false` for strict manual-commit mode. |

**Connection string formats:**

```bash
# SQLite (default -- no credentials needed)
TINA4_DATABASE_URL=sqlite:///data/app.db

# PostgreSQL
TINA4_DATABASE_URL=postgresql://user:password@hostname:5432/database_name

# MySQL / MariaDB
TINA4_DATABASE_URL=mysql://user:password@hostname:3306/database_name

# Microsoft SQL Server
TINA4_DATABASE_URL=mssql://user:password@hostname:1433/database_name

# Firebird
TINA4_DATABASE_URL=firebird://user:password@hostname:3050/path/to/database.fdb

# MongoDB (SQL queries are auto-translated)
TINA4_DATABASE_URL=mongodb://user:password@hostname:27017/database_name
```

**Gotcha:** Special characters in your database password -- `@`, `#`, `:`, `/` -- will break URL parsing. URL-encode them (`@` becomes `%40`) or split the credentials into separate variables.

### DB Query Cache

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_DB_CACHE` | `false` | Enable in-memory caching of query results. |
| `TINA4_DB_CACHE_TTL` | `30` | Cache time-to-live in seconds. |

### ORM

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_ORM_PLURAL_TABLE_NAMES` | `false` | Append "s" to auto-generated table names. When `false` (default), `Product` maps to `product`. When `true`, `Product` maps to `products`. |

### CORS (Cross-Origin Resource Sharing)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CORS_ORIGINS` | _(empty)_ | Allowed origins, comma-separated or a JSON array. Empty denies every cross-origin request; `*` allows all, must be the only entry and has to be set explicitly. Each origin is `scheme://host[:port]` (http or https, no path, query, userinfo or wildcard host), or `null`. Tina4 compares them lower-cased with the default port dropped, so `https://App.Example:443/` matches the browser's `https://app.example`. In production, list your actual domains. |
| `TINA4_CORS_METHODS` | `GET, POST, PUT, PATCH, DELETE, OPTIONS` | HTTP methods allowed in cross-origin requests. Python and PHP send the default as `GET,POST,PUT,PATCH,DELETE,OPTIONS`, Ruby as written here, Node as `GET, POST, PUT, DELETE, PATCH, OPTIONS`. |
| `TINA4_CORS_HEADERS` | `Content-Type,Authorization,X-Request-ID` | Headers the client is allowed to send. |
| `TINA4_CORS_EXPOSE_HEADERS` | `X-Request-ID` | Response headers browser code may read, sent as `Access-Control-Expose-Headers` on an allowed cross-origin response (never on a preflight or a refusal). `*` is not accepted. |
| `TINA4_CORS_CREDENTIALS` | `false` | Whether the browser may send cookies and auth headers in cross-origin requests. `true`/`false`/`1`/`0`/`yes`/`no`/`on`/`off`. |
| `TINA4_CORS_MAX_AGE` | `86400` | How long (whole seconds, 0 or more) the browser caches preflight responses. `86400` = 24 hours. |

The six settings are read once, at startup, after `.env` is loaded, and every request uses that one policy. A value that cannot work stops the app at startup with `CorsConfigError` naming the setting: an origin with a path or a wildcard host, `*` beside other origins, an empty list entry (`a,,b`), a method or header name that isn't a token, `*` in `TINA4_CORS_EXPOSE_HEADERS`, a credentials value that isn't a boolean, or a max-age that isn't a whole number of seconds. An empty value takes the default.

**Gotcha:** `TINA4_CORS_ORIGINS=*` combined with `TINA4_CORS_CREDENTIALS=true` is invalid per the Fetch Standard, so Tina4 stops at startup with an error naming both settings. List the exact origins instead, or leave credentials off.

### Security Headers

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_FRAME_OPTIONS` | `SAMEORIGIN` | `X-Frame-Options` header. Prevents clickjacking. Options: `DENY`, `SAMEORIGIN`. |
| `TINA4_HSTS` | _(empty/off)_ | `Strict-Transport-Security` max-age in seconds. Set to `31536000` (1 year) in production with HTTPS. |
| `TINA4_CSP` | `default-src 'self'` | `Content-Security-Policy` header. Controls which resources the browser is allowed to load. |
| `TINA4_REFERRER_POLICY` | `strict-origin-when-cross-origin` | `Referrer-Policy` header. Controls what referrer info is sent with requests. |
| `TINA4_PERMISSIONS_POLICY` | `camera=(), microphone=(), geolocation=()` | `Permissions-Policy` header. Disables browser features your app doesn't need. |
| `TINA4_COOP` | `same-origin-allow-popups` | `Cross-Origin-Opener-Policy` header. The default keeps OAuth and payment popups working; set `same-origin` for a fully isolated context. |
| `TINA4_COEP` | _(unset)_ | `Cross-Origin-Embedder-Policy` header, off until you set it. `require-corp` or `credentialless` (with `TINA4_COOP=same-origin`) makes the page cross-origin isolated, which `SharedArrayBuffer` and WASM threads need; `unsafe-none` is sent as written. Any other value sends no header and logs one warning naming it. |

The `X-Content-Type-Options: nosniff` and `X-XSS-Protection: 0` headers are always set (no env variable -- these are security best practices).

### Rate Limiter

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_RATE_LIMIT` | _(unset: off)_ | Off in all four frameworks until you set it. Unset, empty, `0`, `false`, `off` or `no` leave it off (an explicit off also stands down any rate-limit middleware you attached, logged once). `true`, `on` or `yes` turn it on at 240 requests per window per client address. A positive whole number turns it on at that limit. Anything else stops startup with a `RateLimitConfigError` naming the setting. |
| `TINA4_RATE_WINDOW` | `60` | Window in seconds, a plain decimal above zero (`0.5` works, `1e2` and `.5` don't). Checked even while the limiter is off. |
| `TINA4_RATE_LIMIT_URL` | `memory://` | Where the buckets live. `memory://` counts in one process. `redis://` or `valkey://` shares one quota between workers: `redis://[[user]:password@]host[:port][/db][?prefix=name]` (port 6379, db 0, prefix `tina4:rl` by default). |

The limiter is a token bucket per client address. The limit is the burst, tokens come back at limit/window a second, and a refused request takes no token.

Every allowed response carries three headers. `X-RateLimit-Reset` is the Unix time the bucket will be full again, not a number of seconds:

```
X-RateLimit-Limit: 240
X-RateLimit-Remaining: 85
X-RateLimit-Reset: 1767225645
```

When a client runs out, the server answers `429` with `Retry-After`, `Cache-Control: no-store`, the CORS headers for an allowed origin, and this body (no body for `HEAD`):

```json
{"error":"Too Many Requests","status":429,"retry_after":17}
```

The policy is read once, at startup. A setting that can't work stops the start with a `RateLimitConfigError` that names it (under PHP-FPM, Apache, CGI or `php -S`, every request answers 500 instead). With the limiter on, two more things stop the start: `memory://` with more than one worker (`WEB_CONCURRENCY` above 1, Node.js's production cluster, PHP under php-fpm, Apache, CGI or `php -S`, or a PHP `TINA4_SERVE_WORKERS` pool), and a Redis or Valkey that doesn't answer. Several workers need a shared `TINA4_RATE_LIMIT_URL`, or one worker.

If Redis stops answering after startup, requests will be let through, one error is logged a minute, and the limiter reports itself degraded until Redis is back: `is_degraded()` in `tina4_python.core.rate_limiter`, `\Tina4\Middleware\RateLimit::isDegraded()`, `Tina4::RateLimiter.degraded?`, or `isRateLimitDegraded()` in Node.js. It never falls back to memory.

The global limiter counts every request once, before route matching and the auth gate, so a 404, a `HEAD`, a bare `OPTIONS` and a failed sign-in all count. That makes it the one to lean on to slow down password guessing. Only the exact health and readiness paths (`/__health`, `/health`, `/__ready`, `/ready`, or your `TINA4_HEALTH_PATH` and `TINA4_READINESS_PATH`) and a valid CORS preflight are never counted. `RateLimiterMiddleware`, and a limiter created with no numbers, share the global buckets and never count a request twice. A limiter given its own numbers is that route's own limit, on top of the global one.

The client address comes from forwarding headers only when the peer is listed in `TINA4_TRUSTED_PROXIES`.

### Health and Readiness

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_HEALTH_PATH` | `/__health` | The liveness path. `/health` is always served as well. |
| `TINA4_READINESS_PATH` | `/__ready` | The readiness path. `/ready` is always served as well. |
| `TINA4_READINESS_TIMEOUT` | `5` | Seconds the readiness checks get, all of them together. A number above zero. |

Liveness answers one question: can this process serve at all? It's always `200` while the process runs, so point Kubernetes `livenessProbe` and `startupProbe` at `/health`. Readiness answers a different one: can this instance take traffic right now? It runs every readiness check against one deadline and answers `503` if any of them failed, so point `readinessProbe` at `/ready`. Liveness restarts a pod; readiness only stops sending it requests.

Both are answered before CORS, rate limiting, sessions, your middleware and your routes, so nothing in the app can turn a probe into a `503`. Both send `Cache-Control: no-store`. A path must be a plain absolute path such as `/healthz`: a trailing slash, a parameter, a query or a space stops the start with a message naming the variable, and so does a route of your own on one of these paths.

An opened database registers a `database` check, and a shared rate-limit provider (`TINA4_RATE_LIMIT_URL` other than `memory://`) registers `rate_limit`. Register your own with `Readiness.register("payments", check)`, and unregister `database` if your app can serve without it. A check passes only when it returns `true`. From the moment a graceful shutdown starts, readiness answers `503` while the requests already running finish.

### Sessions

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_BACKEND` | `file` | Session storage backend. Options: `file`, `redis`, `valkey`, `mongo`, `database`. |
| `TINA4_SESSION_PATH` | `data/sessions` | Directory for file-based sessions. Relative to the project root. |
| `TINA4_SESSION_TTL` | `3600` | Session expiry in seconds. `0` means the session never expires, and its cookie lasts for the browser session. A negative, decimal or text value uses 3600 and logs one warning. |
| `TINA4_SESSION_SECURE` | `false` | `true` always sets the cookie's `Secure` flag. Otherwise it is set when the request arrived over HTTPS, read from `X-Forwarded-Proto` only when the peer is listed in `TINA4_TRUSTED_PROXIES`. |
| `TINA4_TRUSTED_PROXIES` | _(none)_ | Proxy addresses whose forwarded headers are believed, as a comma list or a JSON array of exact addresses or Classless Inter-Domain Routing (CIDR) ranges (`10.0.0.5/8` names `10.0.0.0/8`). They decide the cookie's `Secure` flag, HSTS, the CORS same-origin check and the client address the rate limiter sees. A malformed entry (empty member, port, brackets, zone id, hostname, zero-padded octet, bad prefix, or a value mixing the two forms) stops startup. A malformed `X-Forwarded-For` from a trusted proxy is ignored as a whole and the proxy's own address is the client. |
| `TINA4_SESSION_SAMESITE` | `Lax` | SameSite cookie attribute. Options: `Strict`, `Lax`, `None`. |

#### Redis/Valkey Session Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_REDIS_HOST` | `127.0.0.1` | Redis host. |
| `TINA4_SESSION_REDIS_PORT` | `6379` | Redis port. |
| `TINA4_SESSION_REDIS_PASSWORD` | _(none)_ | Redis password. |
| `TINA4_SESSION_REDIS_DB` | `0` | Redis database number. |
| `TINA4_SESSION_REDIS_PREFIX` | `tina4:session:` | Key prefix for session data. |
| `TINA4_SESSION_VALKEY_HOST` | `localhost` | Valkey host. |
| `TINA4_SESSION_VALKEY_PORT` | `6379` | Valkey port. |
| `TINA4_SESSION_VALKEY_PASSWORD` | _(none)_ | Valkey password. |
| `TINA4_SESSION_VALKEY_DB` | `0` | Valkey database number. |
| `TINA4_SESSION_VALKEY_PREFIX` | `tina4:session:` | Key prefix for session data. |

#### MongoDB Session Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_MONGO_URI` | _(none)_ | Full MongoDB connection URI. Overrides host/port. |
| `TINA4_SESSION_MONGO_HOST` | `localhost` | MongoDB host. |
| `TINA4_SESSION_MONGO_PORT` | `27017` | MongoDB port. |
| `TINA4_SESSION_MONGO_USERNAME` | _(none)_ | MongoDB username. |
| `TINA4_SESSION_MONGO_PASSWORD` | _(none)_ | MongoDB password. |
| `TINA4_SESSION_MONGO_DB` | `tina4` | MongoDB database name. |
| `TINA4_SESSION_MONGO_COLLECTION` | `sessions` | MongoDB collection for session data. |

With no credentials, the MongoDB store talks to the server through its own built-in client, with no dependency. Once a user name or password is set (in the URI or the two variables above), it logs in through the official driver only: `pymongo` (Python), ext-mongodb plus `mongodb/mongodb` (PHP), the `mongo` gem (Ruby) or the `mongodb` package (Node.js). Without the driver, each session operation fails with an error naming it.

### Queue

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_QUEUE_BACKEND` | `file` | Queue storage backend. Options: `file`, `rabbitmq`, `kafka`, `mongodb`. |
| `TINA4_QUEUE_PATH` | `data/queue` | Directory for file-based queue storage (when using `file` backend). |
| `TINA4_QUEUE_URL` | _(none)_ | Generic connection URL for queue backend. |

#### RabbitMQ Queue Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_RABBITMQ_HOST` | `localhost` | RabbitMQ host. |
| `TINA4_RABBITMQ_PORT` | `5672` | RabbitMQ port. |
| `TINA4_RABBITMQ_USERNAME` | `guest` | RabbitMQ username. |
| `TINA4_RABBITMQ_PASSWORD` | `guest` | RabbitMQ password. |
| `TINA4_RABBITMQ_VHOST` | `/` | RabbitMQ virtual host. |

#### Kafka Queue Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_KAFKA_BROKERS` | `localhost:9092` | Comma-separated Kafka broker addresses. |
| `TINA4_KAFKA_GROUP_ID` | `tina4_consumer_group` | Kafka consumer group ID. |
| `TINA4_KAFKA_AUTO_OFFSET_RESET` | `earliest` | Where a NEW Kafka consumer group (no committed offset) starts: `earliest` (replay the backlog) or `latest` (skip it). Falls back to the bare `KAFKA_AUTO_OFFSET_RESET`. |

#### MongoDB Queue Backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MONGO_URI` | _(none)_ | Full MongoDB connection URI. Overrides host/port. |
| `TINA4_MONGO_HOST` | `localhost` | MongoDB host. |
| `TINA4_MONGO_PORT` | `27017` | MongoDB port. |
| `TINA4_MONGO_USERNAME` | _(none)_ | MongoDB username. |
| `TINA4_MONGO_PASSWORD` | _(none)_ | MongoDB password. |
| `TINA4_MONGO_DB` | `tina4` | MongoDB database name. |
| `TINA4_MONGO_COLLECTION` | `tina4_queue` | MongoDB collection for queue messages. |

### Response Cache

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CACHE_BACKEND` | `memory` | Cache storage. Options: `memory` (in-process), `file`, `redis`, `valkey`, `memcached`, `mongodb`, `database`. Falls back to `file` if the configured backend is unreachable. |
| `TINA4_CACHE_TTL` | `60` | Default cache TTL in seconds for cached routes. |
| `TINA4_CACHE_MAX_ENTRIES` | `1000` | Maximum cached responses (memory backend). Oldest entries evicted at the limit. |
| `TINA4_CACHE_DIR` | `data/cache` | Directory for file-based cache. |
| `TINA4_CACHE_URL` | `redis://localhost:6379` | Connection URL for remote cache backends (Redis, Valkey, Memcached, MongoDB). For `database`, falls back to `TINA4_DATABASE_URL`. |
| `TINA4_CACHE_USERNAME` | _(none)_ | Username for the cache backend. May also be embedded in `TINA4_CACHE_URL`. |
| `TINA4_CACHE_PASSWORD` | _(none)_ | Password for the cache backend. May also be embedded in `TINA4_CACHE_URL` (e.g. `redis://:pass@host`). Memcached is unauthenticated. |

### Logging

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOG_LEVEL` | `ERROR` | Minimum log level. Options: `ALL`, `DEBUG`, `INFO`, `WARNING`, `ERROR`. |
| `TINA4_LOG_MAX_SIZE` | `10` | Maximum log file size in MB before rotation. |
| `TINA4_LOG_KEEP` | `5` | Number of rotated log files to keep. |

### Messenger (Email / SMTP)

Tina4 supports two naming conventions for SMTP variables. The `SMTP_*` variables are the primary names. The `TINA4_MAIL_*` variables are aliases that take precedence when both are set.

| Variable | Alias | Default | Description |
|----------|-------|---------|-------------|
| `TINA4_MAIL_HOST` | `TINA4_MAIL_HOST` | `localhost` | SMTP server hostname. |
| `TINA4_MAIL_PORT` | `TINA4_MAIL_PORT` | `587` | SMTP port. `587` (TLS), `465` (SSL), `25` (unencrypted). |
| `TINA4_MAIL_USERNAME` | `TINA4_MAIL_USERNAME` | _(none)_ | SMTP authentication username. |
| `TINA4_MAIL_PASSWORD` | `TINA4_MAIL_PASSWORD` | _(none)_ | SMTP authentication password. |
| `TINA4_MAIL_FROM` | `TINA4_MAIL_FROM` | `noreply@localhost` | Default sender address. |
| `TINA4_MAIL_FROM_NAME` | `TINA4_MAIL_FROM_NAME` | _(none)_ | Sender display name. |
| `TINA4_MAIL_ENCRYPTION` | - | `tls` | Connection encryption. `tls`, `ssl`, or `none`. |
| `TINA4_MAIL_CAPTURE` | - | `false` | Force local DevMailbox capture and skip SMTP, even when a host exists. |
| `TINA4_MAIL_REDIRECT_TO` | - | _(none)_ | Replace every SMTP recipient with a comma-separated safety list. |

#### IMAP (for reading email)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAIL_IMAP_HOST` | _(falls back to TINA4_MAIL_HOST)_ | IMAP server hostname. |
| `TINA4_MAIL_IMAP_PORT` | `993` | IMAP port (993 = SSL). |

### Localization (i18n)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOCALE` | `en` | Default locale. Determines which translation file (`src/locales/{locale}.json`) is loaded. |
| `TINA4_LOCALE_DIR` | `src/locales` | Directory containing translation JSON files. |

### Swagger / OpenAPI

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SWAGGER_TITLE` | `Tina4 API` | API title shown in Swagger UI. |
| `TINA4_SWAGGER_VERSION` | `1.0.0` | API version shown in Swagger UI. |
| `TINA4_SWAGGER_DESCRIPTION` | _(none)_ | API description. |

### File Uploads

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAX_UPLOAD_SIZE` | `10485760` | Maximum upload size in bytes. Default: 10 MB. |

### WebSocket

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_WS_PORT` | `8080` | WebSocket server port (when running as separate process). |
| `TINA4_WS_BACKPLANE` | _(none)_ | WebSocket backplane type. Set to `redis` to relay broadcasts across instances. |
| `TINA4_WS_BACKPLANE_URL` | `redis://localhost:6379` | Connection URL for the WebSocket backplane. |

### Services (Background Workers)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SERVICE_DIR` | `src/services` | Directory for service worker scripts. |
| `TINA4_SERVICE_SLEEP` | `5` | Seconds between service worker ticks. |

### Dev Mailbox

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAILBOX_DIR` | `data/mailbox` | Directory for captured mail. It does not control whether capture runs. |

`TINA4_DEBUG` exposes the mailbox in the developer dashboard but does not stop
SMTP. On staging, choose one explicit safety policy:

```bash
# Keep all mail inside the application.
TINA4_MAIL_CAPTURE=true

# Or exercise SMTP while replacing every original To, Cc, and Bcc recipient.
TINA4_MAIL_REDIRECT_TO=qa@example.com,product@example.com
```

Capture wins if both settings exist. Redirect applies only to real SMTP
delivery and records the original recipients in `X-Tina4-Original-To`.

---

## Minimal .env for Development

Getting started? One line:

```bash
TINA4_DEBUG=true
```

Everything else uses sensible defaults:

- Binds to `0.0.0.0` on the framework's default port
- SQLite database at `data/app.db`
- File-based sessions (1 hour TTL)
- File-based queue
- In-memory response cache
- CORS denies every cross-origin request until `TINA4_CORS_ORIGINS` lists one
- No rate limit; set `TINA4_RATE_LIMIT` to switch it on
- No CSRF form-token check; set `TINA4_CSRF=true` to switch it on
- Security headers active

One line. A working development environment. Add variables when you need them. Not before.

## Minimal .env for Production

```bash
TINA4_DEBUG=false
TINA4_SECRET=a-very-long-random-string-at-least-32-characters
TINA4_DATABASE_URL=postgresql://app_user:strong_password@db-host:5432/myapp
TINA4_CORS_ORIGINS=https://myapp.com
TINA4_HSTS=31536000
TINA4_MAIL_HOST=smtp.sendgrid.net
TINA4_MAIL_PORT=587
TINA4_MAIL_USERNAME=apikey
TINA4_MAIL_PASSWORD=SG.xxxxx
TINA4_MAIL_FROM=noreply@myapp.com
```

Ten lines. A production application. Debug disabled. Real database. Signed tokens. Locked CORS. HSTS enabled. Email configured. Everything else keeps its defaults.

## Docker .env

When running in Docker, `HOST` must be `0.0.0.0` so the container accepts connections from outside. This is already the default, but if you override it, keep this in mind:

```bash
# Required for Docker -- do NOT set to 127.0.0.1
HOST=0.0.0.0
PORT=7145
TINA4_DEBUG=false
```

## Full .env Template

Copy this to your `.env.example` as a starting point:

```bash
# =============================================================================
# Tina4 Environment Configuration
# Copy this file to .env and fill in your values
# =============================================================================

# --- Server ---
HOST=0.0.0.0
# PORT=7145
TINA4_DEBUG=false

# --- Authentication ---
TINA4_SECRET=CHANGE_ME
# TINA4_API_KEY=
TINA4_TOKEN_EXPIRES_IN=60

# --- CSRF ---
TINA4_CSRF=true

# --- Database ---
TINA4_DATABASE_URL=sqlite:///data/app.db
# TINA4_DATABASE_USERNAME=
# TINA4_DATABASE_PASSWORD=
# TINA4_AUTOCOMMIT=false

# --- DB Query Cache ---
# TINA4_DB_CACHE=false
# TINA4_DB_CACHE_TTL=30

# --- ORM ---
# TINA4_ORM_PLURAL_TABLE_NAMES=false

# --- CORS ---
# TINA4_CORS_ORIGINS=https://app.example.com
# TINA4_CORS_METHODS=GET,POST,PUT,PATCH,DELETE,OPTIONS
# TINA4_CORS_HEADERS=Content-Type,Authorization,X-Request-ID
# TINA4_CORS_EXPOSE_HEADERS=X-Request-ID
# TINA4_CORS_CREDENTIALS=false
# TINA4_CORS_MAX_AGE=86400

# --- Security Headers ---
# TINA4_FRAME_OPTIONS=SAMEORIGIN
# TINA4_HSTS=
# TINA4_CSP=default-src 'self'
# TINA4_REFERRER_POLICY=strict-origin-when-cross-origin
# TINA4_PERMISSIONS_POLICY=camera=(), microphone=(), geolocation=()
# TINA4_COOP=same-origin-allow-popups
# TINA4_COEP=

# --- Rate Limiting ---
TINA4_RATE_LIMIT=100
TINA4_RATE_WINDOW=60
# TINA4_RATE_LIMIT_URL=redis://redis:6379/0   # needed with more than one worker

# --- Logging ---
TINA4_LOG_LEVEL=ERROR
# TINA4_LOG_MAX_SIZE=10
# TINA4_LOG_KEEP=5

# --- Sessions ---
TINA4_SESSION_BACKEND=file
# TINA4_SESSION_PATH=data/sessions
TINA4_SESSION_TTL=3600
# TINA4_SESSION_SECURE=true
# TINA4_TRUSTED_PROXIES=127.0.0.1
# TINA4_SESSION_REDIS_HOST=127.0.0.1
# TINA4_SESSION_REDIS_PORT=6379
# TINA4_SESSION_VALKEY_HOST=localhost
# TINA4_SESSION_VALKEY_PORT=6379

# --- Queue ---
TINA4_QUEUE_BACKEND=file
# TINA4_RABBITMQ_HOST=localhost
# TINA4_RABBITMQ_PORT=5672
# TINA4_RABBITMQ_USERNAME=guest
# TINA4_RABBITMQ_PASSWORD=guest
# TINA4_KAFKA_BROKERS=localhost:9092
# TINA4_KAFKA_GROUP_ID=tina4_consumer_group
# TINA4_MONGO_HOST=localhost
# TINA4_MONGO_PORT=27017
# TINA4_MONGO_DB=tina4
# TINA4_MONGO_COLLECTION=tina4_queue

# --- Response Cache ---
TINA4_CACHE_BACKEND=memory
TINA4_CACHE_TTL=60
TINA4_CACHE_MAX_ENTRIES=1000

# --- Email (SMTP) ---
# TINA4_MAIL_HOST=smtp.example.com
# TINA4_MAIL_PORT=587
# TINA4_MAIL_USERNAME=
# TINA4_MAIL_PASSWORD=
# TINA4_MAIL_FROM=noreply@example.com

# --- Localization ---
TINA4_LOCALE=en

# --- Swagger ---
TINA4_SWAGGER_TITLE=Tina4 API
TINA4_SWAGGER_VERSION=1.0.0
# TINA4_SWAGGER_DESCRIPTION=

# --- File Uploads ---
# TINA4_MAX_UPLOAD_SIZE=10485760

# --- Services ---
# TINA4_SERVICE_DIR=src/services
# TINA4_SERVICE_SLEEP=5
```

## Summary

| Count | Category |
|-------|----------|
| 3 | Server (HOST, PORT, TINA4_DEBUG) |
| 4 | Authentication (TINA4_SECRET, TINA4_API_KEY, TINA4_TOKEN_EXPIRES_IN, TINA4_TOKEN_LIMIT) |
| 1 | CSRF (TINA4_CSRF) |
| 4 | Database (TINA4_DATABASE_URL, USERNAME, PASSWORD, AUTOCOMMIT) |
| 2 | DB query cache |
| 5 | CORS |
| 5 | Security headers |
| 3 | Rate limiter |
| 3 | Logging |
| 14 | Sessions (base + Redis + Valkey + MongoDB) |
| 15 | Queue (base + RabbitMQ + Kafka + MongoDB) |
| 5 | Response cache |
| 10 | Messenger (SMTP + IMAP + staging safety) |
| 2 | Localization |
| 3 | Swagger |
| 1 | File uploads |
| 3 | WebSocket |
| 2 | Services |
| 1 | Dev mailbox |
| **86** | **Total** |

Every variable follows the same priority chain: constructor > `.env` > default. Every boolean is interpreted consistently across all four frameworks. Every variable has a sensible default that works for development without any configuration.

One file. Eighty-six knobs. Turn what you need. Leave the rest alone.
