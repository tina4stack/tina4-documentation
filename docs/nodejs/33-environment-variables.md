# Environment Variables

> **⚠️ BREAKING CHANGE: Tina4 v3.12.0**
>
> Every framework env var now requires the `TINA4_` prefix. The legacy un-prefixed names (`DATABASE_URL`, `SECRET`, `SMTP_HOST`, `HOST_NAME`, etc.) no longer work. Setting them at startup makes the framework refuse to boot with a list of renames.
>
> Run `tina4 env --migrate` to rewrite your existing `.env` automatically, or rename manually using the table below. The runtime guard prints the same mapping if it detects legacy names.
>
> **Conventional names stay un-prefixed:** `PORT`, `HOST`, `NODE_ENV`, `RACK_ENV`, `RUBY_ENV`, `ENVIRONMENT`. These are runtime/PaaS conventions, not framework config.

Tina4 Node.js is configured through environment variables, read from `.env` at the project root. Every variable has a sensible default; most projects set three or four values and leave the rest alone.

This chapter lists every variable the Node.js framework reads, grouped by subsystem. Start with the minimum-config examples at the end, then come back here when you need to tune something specific.

---

## Core Server

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Bind address. `0.0.0.0` listens on every interface. `127.0.0.1` restricts to localhost. |
| `TINA4_HOST` | `0.0.0.0` | Framework-prefixed bind address. Takes precedence over `HOST` when both are set. |
| `PORT` | `7148` | HTTP server port. The Rust CLI prefers `TINA4_PORT` but falls back to `PORT`. |
| `TINA4_PORT` | _(inherits `PORT`)_ | Explicit Tina4-specific port override. Takes precedence over `PORT` when both are set. |
| `TINA4_HOST_NAME` | `localhost:7148` | Fully-qualified host used in generated absolute URLs (Swagger, OAuth redirects, emails). |
| `TINA4_DEBUG` | `false` | Master debug toggle. Enables Swagger UI, dev dashboard, live reload, template dump filter, error overlay. Never set to `true` in production. |
| `TINA4_STRICT_DISCOVER` | unset | Whether a file in `src/` that fails to load stops startup. Unset, startup stops outside debug (it exits naming the file) and carries on in debug, so a typo never kills the dev server. `true` makes a debug start strict too; `false` serves without the broken file, as before 3.13.169 (ADR-0112). |
| `TINA4_SUPPRESS` | `false` | Suppresses the boot banner on startup. Useful for clean CI logs and embedded usage. |
| `TINA4_ENV_FILE` | `.env` | Path to the dotenv file loaded at startup. Relative paths resolve from the project root. |
| `TINA4_HEALTH_PATH` | `/__health` | Path for the built-in liveness endpoint. The legacy `/health` path is always registered as well. The body is `{status, uptime, framework}`, plus `version` when `TINA4_DEBUG=true`. |
| `TINA4_NO_BROWSER` | `false` | Stops `tina4 serve` from opening your browser on every restart. |
| `TINA4_NO_RELOAD` | `false` | Disables the dev hot-reload signal from the Rust CLI. Use when you want a stable server for debugging. |
| `TINA4_PRODUCTION` | `false` | Forces production-mode startup (cluster mode, debug overlays disabled). Set automatically by `tina4 serve --production`. |
| `TINA4_SHUTDOWN_TIMEOUT` | `30` | Seconds a graceful shutdown (SIGTERM or SIGINT) waits for in-flight requests before it force-closes them. An invalid value warns and keeps 30. |
| `TINA4_REQUEST_TIMEOUT` | `30` | Seconds a client may stay silent. Partway through a request it gets 408; between two requests the idle keep-alive connection closes quietly (node:http's `keepAliveTimeout`). `0` switches Tina4's timers off; node:http still gives an incomplete request head its own 60 seconds. |
| `TINA4_ALLOW_LEGACY_ENV` | `false` | Bypass the v3.12 env-prefix guard. CI / migration scripts only, never enable in production. |

---

## Secrets and Authentication

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SECRET` | _(empty)_ | JWT signing secret. Must be long, random, and unique per environment. **Never commit.** |
| `TINA4_JWT_ALGORITHM` | `HS256` | JWT signing algorithm. Supports `HS256`, `HS384`, `HS512`. |
| `TINA4_TOKEN_EXPIRES_IN` | `60` | Default token lifetime in minutes. Read first; wins when both are set. A value that isn't a positive whole number gives 60 with one warning. |
| `TINA4_TOKEN_LIMIT` | `60` | Older name for the default token lifetime in minutes, read when `TINA4_TOKEN_EXPIRES_IN` is unset. |
| `TINA4_API_KEY` | _(empty)_ | Static API key. Sent as `Authorization: Bearer <key>`, it opens secured routes with no user attached; `.role()`/`.can()` routes answer 403 to it. With `TINA4_CSRF` on, writes it authenticates skip the form-token check. |

---

## Database

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_DATABASE_URL` | _(required)_ | Connection URL. Scheme selects the driver: `sqlite`, `postgres`, `mysql`. |
| `TINA4_DATABASE_USERNAME` | _(empty)_ | Overrides the username embedded in `TINA4_DATABASE_URL`. |
| `TINA4_DATABASE_PASSWORD` | _(empty)_ | Overrides the password embedded in `TINA4_DATABASE_URL`. |
| `TINA4_DATABASE_FIREBIRD_PATH` | _(empty)_ | Overrides the database path/alias parsed from `TINA4_DATABASE_URL` for Firebird. Useful for Windows backslash paths and split-config setups. |
| `TINA4_AUTOCOMMIT` | `true` | Standalone writes auto-commit on their own connection (durable + visible across a pool); explicit transactions stay atomic. Set `false` for strict manual-commit mode. |
| `TINA4_DB_CACHE` | `false` | Enables in-memory query-result caching for read queries. |
| `TINA4_DB_CACHE_TTL` | `30` | Query cache TTL in seconds when `TINA4_DB_CACHE=true`. |
| `TINA4_DB_POOL` | `10` | Connection-pool size when `Database.create()` / `initDatabase()` get no `pool`. Connections open as they are needed. `0` uses a single connection, lent to one request at a time. SQLite always uses one connection. |
| `TINA4_DB_POOL_TIMEOUT` | `30` | Seconds a request waits for a free database connection when every one is lent out. After that it fails with an error naming `TINA4_DB_POOL`. `0` or less waits forever. |
| `TINA4_DB_RECONNECT_RETRY` | `true` | When the database connection drops, reconnect, replay the connect hooks, and run the failed statement once more. A statement is never re-run inside a transaction the server had open. Set `false` if each request keeps session state the hooks can't replay, such as row-level security set with `set_config` (ADR-0110). |
| `TINA4_ORM_PLURAL_TABLE_NAMES` | `true` | When `true`, the ORM pluralises class names into table names (`User` → `users`). |
| `TINA4_MONGO_FORCE_RAW` | _(off)_ | Forces the zero-dependency wire-protocol Mongo path even where a native driver is installed. A truthy value selects raw mode; leave unset to use the driver when present. |

---

## CORS

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CORS_ORIGINS` | _(empty)_ | Allowed origins, comma-separated or a JSON array. Empty denies every cross-origin request; set the origins your front end is served from. Each is `scheme://host[:port]` (http or https, no path, query, userinfo or wildcard host) or `null`, compared lower-cased with the default port dropped. `*` allows any origin, must be the only entry and has to be set explicitly. |
| `TINA4_CORS_METHODS` | `GET, POST, PUT, DELETE, PATCH, OPTIONS` | Allowed request methods (HTTP method tokens). |
| `TINA4_CORS_HEADERS` | `Content-Type,Authorization,X-Request-ID` | Allowed request headers (header-name tokens). |
| `TINA4_CORS_EXPOSE_HEADERS` | `X-Request-ID` | Sent as `Access-Control-Expose-Headers` on an allowed cross-origin response, never on a preflight or a refusal, so browser code can read those headers. `*` is not accepted. |
| `TINA4_CORS_CREDENTIALS` | `false` | Send `Access-Control-Allow-Credentials: true` to a listed origin. Required for cross-origin cookies. `true`/`false`/`1`/`0`/`yes`/`no`/`on`/`off`. |
| `TINA4_CORS_MAX_AGE` | `86400` | Preflight cache lifetime in whole seconds, 0 or more. |

The six settings are read once, at startup, after `.env` is loaded. An empty value takes the default. A value that cannot work stops startup with `CorsConfigError` from `startServer()` naming the setting, and `TINA4_CORS_ORIGINS=*` with `TINA4_CORS_CREDENTIALS=true` names both.

---

## Security Headers

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CSP` | `default-src 'self'` | `Content-Security-Policy` header. |
| `TINA4_CSRF` | `false` | CSRF token validation on POST/PUT/PATCH/DELETE. |
| `TINA4_HSTS` | _(empty/off)_ | `Strict-Transport-Security` max-age in seconds. Set `31536000` in production with HTTPS. |
| `TINA4_FRAME_OPTIONS` | `SAMEORIGIN` | `X-Frame-Options` header. |
| `TINA4_REFERRER_POLICY` | `strict-origin-when-cross-origin` | `Referrer-Policy` header. |
| `TINA4_PERMISSIONS_POLICY` | `camera=(), microphone=(), geolocation=()` | `Permissions-Policy` header. |
| `TINA4_COOP` | `same-origin-allow-popups` | `Cross-Origin-Opener-Policy` header. The default keeps OAuth and payment popups working; set `same-origin` for a fully isolated context (pairs with a COEP header to unlock `SharedArrayBuffer`). |
| `TINA4_COEP` | _(unset)_ | `Cross-Origin-Embedder-Policy` header, off until you set it. `require-corp` or `credentialless` (with `TINA4_COOP=same-origin`) makes the page cross-origin isolated, which `SharedArrayBuffer` and WASM threads need; `unsafe-none` is sent as written. Any other value sends no header and logs one warning naming it. |

---

## Proxies and SSRF protection

Behind a load balancer the real client IP rides in a forwarded header. Tina4 will only trust that header when the peer is a proxy you have listed in `TINA4_TRUSTED_PROXIES`. The outbound guard runs the other way: it will refuse a request aimed at a private address unless `TINA4_ALLOW_PRIVATE_REQUESTS` opts out.

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TRUSTED_PROXIES` | _(empty)_ | A comma list or a JSON array of exact proxy addresses or Classless Inter-Domain Routing (CIDR) ranges whose `X-Forwarded-For` / `X-Forwarded-Proto` / `X-Forwarded-Host` headers are believed. Empty means the direct peer is always treated as the client. These headers decide the session cookie's `Secure` flag, HSTS, the CORS same-origin check, the WSDL address and the rate limiter's client key, so list a TLS-terminating proxy here. A malformed entry (an empty member, a port, brackets, a zone id, a hostname, a zero-padded octet, a bad prefix, or a value mixing the two forms) stops startup with `RateLimitConfigError`. A malformed `X-Forwarded-For` from a listed proxy is ignored as a whole and the proxy's own address is the client. |
| `TINA4_ALLOW_PRIVATE_REQUESTS` | _(off)_ | Server-Side Request Forgery (SSRF) opt-out. Off by default, so outbound fetches to private, loopback and link-local addresses are refused. Set truthy only in a trusted internal deployment. |

---

## Rate Limiting

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_RATE_LIMIT` | _(unset: off)_ | Off until you set it. `true`, `on` or `yes` turn it on at 240 requests per window per IP; a positive whole number turns it on at that limit. Unset, empty, `0`, `false`, `off` or `no` leave it off, and an explicit off also stands down any `RateLimiterMiddleware` you attached (logged once). Anything else stops the start with `RateLimitConfigError`. |
| `TINA4_RATE_WINDOW` | `60` | Window in seconds, a plain decimal above zero (`0.5` works, `1e2` and `.5` don't). Checked even while the limiter is off; a bad value stops the start with `RateLimitConfigError`. |
| `TINA4_RATE_LIMIT_URL` | `memory://` | Where the buckets live. `memory://` counts in this one process. `redis://` or `valkey://` shares one quota between workers: `redis://[[user]:password@]host[:port][/db][?prefix=name]` (port 6379, db 0, prefix `tina4:rl` by default). With the limiter on, `memory://` with more than one worker (the production cluster `TINA4_PRODUCTION=true` starts, or `WEB_CONCURRENCY` above 1) and an unreachable Redis at startup stop the start. If Redis stops answering later, requests are let through, one error is logged a minute, and `isRateLimitDegraded()` reports `true` until it answers. It never falls back to memory. |

The policy is read once at startup, before cluster workers fork. Health and readiness probes are never counted. Counts are kept per process, so each cluster worker counts on its own.

---

## Sessions

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_BACKEND` | `file` | Storage backend. Options: `file`, `redis`, `valkey`, `mongodb`, `memcached`, `database`. |
| `TINA4_SESSION_NAME` | `tina4_session` | Session cookie name. A name that isn't a valid HTTP token is ignored with one logged error, and `tina4_session` is used. |
| `TINA4_SESSION_TTL` | `3600` | Session lifetime in seconds, counted from the last request (the cookie is re-sent on every response). `0` means never expires, with a browser-session cookie. A negative, decimal or text value uses 3600 with one warning. |
| `TINA4_SESSION_SAMESITE` | `Lax` | SameSite cookie attribute. Options: `Strict`, `Lax`, `None`. |
| `TINA4_SESSION_HTTPONLY` | `true` | Emit the `HttpOnly` flag on the session cookie. |
| `TINA4_SESSION_SECURE` | `false` | Emit the `Secure` flag on the session cookie. Enable behind HTTPS, or list your TLS-terminating proxy in `TINA4_TRUSTED_PROXIES`. |
| `TINA4_SESSION_PATH` | `data/sessions` | Filesystem path for the file backend. |

### Redis/Valkey session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_REDIS_HOST` | `127.0.0.1` | Redis host. |
| `TINA4_SESSION_REDIS_PORT` | `6379` | Redis port. |
| `TINA4_SESSION_REDIS_PASSWORD` | _(none)_ | Redis auth password. |
| `TINA4_SESSION_REDIS_DB` | `0` | Redis database number. |
| `TINA4_SESSION_REDIS_PREFIX` | `tina4:session:` | Key prefix for stored sessions. |
| `TINA4_SESSION_VALKEY_HOST` | `127.0.0.1` | Valkey host. |
| `TINA4_SESSION_VALKEY_PORT` | `6379` | Valkey port. |
| `TINA4_SESSION_VALKEY_PASSWORD` | _(none)_ | Valkey auth password. |
| `TINA4_SESSION_VALKEY_DB` | `0` | Valkey database number. |
| `TINA4_SESSION_VALKEY_PREFIX` | `tina4:session:` | Key prefix for stored sessions. |

### MongoDB session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_MONGO_URI` | _(none)_ | Full MongoDB connection string. Overrides host/port when set. |
| `TINA4_SESSION_MONGO_HOST` | `127.0.0.1` | MongoDB host. |
| `TINA4_SESSION_MONGO_PORT` | `27017` | MongoDB port. |
| `TINA4_SESSION_MONGO_USERNAME` | _(none)_ | MongoDB username. Credentials (here or in the URI) need the `mongodb` package; without it every operation fails with an error naming it. |
| `TINA4_SESSION_MONGO_PASSWORD` | _(none)_ | MongoDB password. |
| `TINA4_SESSION_MONGO_DB` | `tina4` | MongoDB database name. |
| `TINA4_SESSION_MONGO_COLLECTION` | `sessions` | MongoDB collection name. |

### Memcached session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_MEMCACHED_HOST` | `localhost` | Memcached host. |
| `TINA4_SESSION_MEMCACHED_PORT` | `11211` | Memcached port. |
| `TINA4_SESSION_MEMCACHED_PREFIX` | `tina4:session:` | Key prefix for session entries, so one Memcached instance can serve several apps. |

---

## Cache

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CACHE_BACKEND` | `memory` | Response cache backend. Options: `memory`, `file`, `redis`, `valkey`, `memcached`, `mongodb`, `database`. Falls back to `file` if the configured backend is unreachable. |
| `TINA4_CACHE_DIR` | `data/cache` | Cache directory for the file backend. |
| `TINA4_CACHE_TTL` | `60` | Default cache TTL in seconds. |
| `TINA4_CACHE_MAX_ENTRIES` | `1000` | Maximum cache entries. |
| `TINA4_CACHE_URL` | `redis://localhost:6379` | Connection URL for remote cache backends. For `database`, falls back to `TINA4_DATABASE_URL` when unset. |
| `TINA4_CACHE_USERNAME` | _(none)_ | Username for the cache backend. May also be embedded in `TINA4_CACHE_URL`. |
| `TINA4_CACHE_PASSWORD` | _(none)_ | Password for the cache backend. May also be embedded in `TINA4_CACHE_URL` (e.g. `redis://:pass@host`). Memcached is unauthenticated. |

---

## Queues

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_QUEUE_BACKEND` | `file` | Queue backend. Options: `file`, `rabbitmq`, `kafka`, `mongodb`. |
| `TINA4_QUEUE_PATH` | `data/queue` | Filesystem path for the file backend. |
| `TINA4_QUEUE_URL` | _(none)_ | Connection URL for remote backends (rabbitmq/kafka). |

### Kafka queue backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_KAFKA_BROKERS` | `localhost:9092` | Comma-separated broker list. |
| `TINA4_KAFKA_GROUP_ID` | `tina4_consumer_group` | Kafka consumer group ID. |
| `TINA4_KAFKA_AUTO_OFFSET_RESET` | `earliest` | Where a NEW Kafka consumer group (no committed offset) starts: `earliest` (replay the backlog) or `latest` (skip it). Falls back to the bare `KAFKA_AUTO_OFFSET_RESET`. |

### RabbitMQ queue backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_RABBITMQ_HOST` | `localhost` | RabbitMQ host. |
| `TINA4_RABBITMQ_PORT` | `5672` | RabbitMQ port. |
| `TINA4_RABBITMQ_USERNAME` | `guest` | RabbitMQ username. |
| `TINA4_RABBITMQ_PASSWORD` | `guest` | RabbitMQ password. |
| `TINA4_RABBITMQ_VHOST` | `/` | RabbitMQ virtual host. |

### MongoDB queue backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MONGO_URI` | _(none)_ | Full MongoDB connection string. Overrides host/port when set. |
| `TINA4_MONGO_HOST` | `localhost` | MongoDB host. |
| `TINA4_MONGO_PORT` | `27017` | MongoDB port. |
| `TINA4_MONGO_USERNAME` | _(none)_ | MongoDB username. |
| `TINA4_MONGO_PASSWORD` | _(none)_ | MongoDB password. |
| `TINA4_MONGO_DB` | `tina4` | MongoDB database name. |
| `TINA4_MONGO_COLLECTION` | `tina4_queue` | MongoDB collection name for jobs. |

---

## WebSocket

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_WS_PORT` | `8080` | Default WebSocket server port when one isn't passed to the constructor. |
| `TINA4_WS_BACKPLANE` | _(none)_ | Backplane type for multi-instance broadcasts. Options: `redis`, `nats`. |
| `TINA4_WS_BACKPLANE_URL` | `redis://localhost:6379` (redis) / `nats://localhost:4222` (nats) | Connection URL for the chosen backplane. |
| `TINA4_WS_MAX_FRAME_SIZE` | `1048576` | Largest WebSocket frame payload a server accepts, in bytes (1 MiB). A frame declaring more is refused on its header: a warning is logged and that connection is closed. |
| `TINA4_WS_MAX_CONNECTIONS` | `10000` | Open WebSocket connections a server holds. The next upgrade is answered `503 Service Unavailable` before the handshake; a closed connection frees its slot. |
| `TINA4_SSE_HEARTBEAT` | `15` | Server-Sent Events (SSE) heartbeat interval in seconds. A comment frame is sent on this cadence to hold an idle connection open. Set `0` (or any non-positive value) to switch heartbeats off. |

---

## Email

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAIL_HOST` | _(none)_ | SMTP server hostname. |
| `TINA4_MAIL_PORT` | `587` | SMTP server port. |
| `TINA4_MAIL_USERNAME` | _(none)_ | SMTP authentication username. |
| `TINA4_MAIL_PASSWORD` | _(none)_ | SMTP authentication password. |
| `TINA4_MAIL_FROM` | _(none)_ | Default sender email address. |
| `TINA4_MAIL_FROM_NAME` | _(none)_ | Default sender display name. |
| `TINA4_MAIL_ENCRYPTION` | `tls` | Connection encryption. Options: `tls`, `ssl`, `none`. |
| `TINA4_MAIL_IMAP_HOST` | _(none)_ | IMAP server for inbound mail. |
| `TINA4_MAIL_IMAP_PORT` | `993` | IMAP server port. |
| `TINA4_MAIL_IMAP_ENCRYPTION` | `tls` | IMAP transport security. Options: `tls`, `starttls`, `none`. Node also accepts `ssl` as an alias for `tls` for back-compat. |
| `TINA4_MAIL_CAPTURE` | `false` | Force local DevMailbox capture and skip SMTP, even when an SMTP host exists. A missing host also captures. |
| `TINA4_MAIL_REDIRECT_TO` | _(none)_ | Comma-separated safety recipients for real SMTP delivery. Replaces To, Cc, and Bcc. |
| `TINA4_MAILBOX_DIR` | `data/mailbox` | Storage directory for captured mail. This setting does not enable or disable capture. |

> `TINA4_DEBUG` does not suppress email. On staging, set `TINA4_MAIL_CAPTURE=true` to keep every message local, or set `TINA4_MAIL_REDIRECT_TO=qa@example.com,product@example.com` to exercise SMTP without reaching original recipients. Capture takes precedence when both are set.

> `TINA4_MAIL_HOST`, `TINA4_MAIL_PORT`, `TINA4_MAIL_USERNAME`, `TINA4_MAIL_PASSWORD`, `TINA4_MAIL_FROM`, `TINA4_MAIL_FROM_NAME`, `TINA4_MAIL_IMAP_HOST`, `TINA4_MAIL_IMAP_PORT`, `TINA4_MAIL_IMAP_USERNAME`, `TINA4_MAIL_IMAP_PASSWORD` are accepted as legacy aliases. New projects should use the `TINA4_MAIL_*` names.

---

## Logging

Logs default to stdout. Set `TINA4_LOG_OUTPUT=file` plus `TINA4_LOG_FILE=app.log` to write to disk; the framework rotates at `TINA4_LOG_ROTATE_SIZE` bytes and keeps `TINA4_LOG_ROTATE_KEEP` backups using stdlib `fs` calls.

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOG_LEVEL` | `DEBUG` | Minimum log level written to console and files. Options: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `ALL`. |
| `TINA4_LOG_MAX_SIZE` | `10` | Per-file log size limit in megabytes. Rotated when exceeded. |
| `TINA4_LOG_KEEP` | `5` | Number of rotated log files to retain. |

### File logging

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOG_FILE` | _(empty = stdout only)_ | Explicit log file path. Absolute paths are used as-is; relative paths resolve against `TINA4_LOG_DIR`. |
| `TINA4_LOG_DIR` | `logs` | Directory for log files when `TINA4_LOG_FILE` is relative or unset. |
| `TINA4_LOG_FORMAT` | `text` | File log format. Options: `text`, `json`. |
| `TINA4_LOG_OUTPUT` | `stdout` | Where to write logs. Options: `stdout`, `file`, `both`. |
| `TINA4_LOG_CRITICAL` | `false` | Enable the `CRITICAL` level shortcut. Off by default to keep the log surface compact. |
| `TINA4_LOG_ROTATE_SIZE` | `10485760` | Rotate the file when it reaches this many bytes (10 MB). `0` disables rotation. Node uses an atomic `fs.renameSync` shift on each write. |
| `TINA4_LOG_ROTATE_KEEP` | `5` | Number of rotated historical files to retain. |

---

## Localisation

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOCALE` | `en` | Default locale for the `I18n` module. |
| `TINA4_LOCALE_DIR` | `src/locales` | Directory containing locale JSON files. |

---

## Uploads

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAX_UPLOAD_SIZE` | `10485760` | Maximum multipart upload size in bytes (10 MB). |

---

## Services (background tasks)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SERVICE_DIR` | `src/services` | Directory scanned for service classes. |
| `TINA4_SERVICE_SLEEP` | `5` | Seconds the service runner sleeps between empty polls. |

---

## Routing

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TEMPLATE_ROUTING` | `on` | Auto-route any request without a matching handler to a same-named Frond template. Set to `off`, `false`, `0`, `no`, or `disabled` for explicit-only routing. |
| `TINA4_TRAILING_SLASH_REDIRECT` | `false` | When `true`, requests with a trailing slash are 301-redirected to the canonical no-trailing-slash form. |

---

## Templates

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TEMPLATE_CACHE_TTL` | `0` | Frond template cache TTL in seconds. `0` (the default) caches permanently for the process lifetime. |

---

## GraphQL

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_GRAPHQL_AUTO_SCHEMA` | `true` | Read by the exported `graphqlAutoSchemaEnabled()` for your own start-up code. The framework doesn't act on it, and `gql.fromOrm()` doesn't check it. |
| `TINA4_GRAPHQL_ENDPOINT` | `/graphql` | Path `gql.registerRoute()` mounts the GraphQL route on when it's called without a path. It's read when `registerRoute()` runs, so a route module imported before `startServer()` loads `.env` needs it in the real environment. The route answers POST only. |
| `TINA4_GRAPHQL_MAX_NODES` | `1000` | Maximum nodes a single query may request before the handler rejects it. Caps query cost against a deeply nested or aliased request. Set `0` to disable the limit. |

---

## Application AI Client and Developer AI Tools

The app-facing `Ai` client and the developer dashboard share the `TINA4_AI_*` namespace. The client supports local OpenAI-compatible servers, OpenAI, and Anthropic. See [Chapter 39: AI Client](39-ai-client.md) for code examples.

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_AI_PROVIDER` | `local` | Provider used by the app-facing client: `local`, `openai`, or `anthropic`. |
| `TINA4_AI_URL` | Provider-specific | Base URL or full endpoint. Local defaults to `http://localhost:11437`; OpenAI and Anthropic use their public API bases. |
| `TINA4_AI_MODEL` | Provider-specific | Default model. Local uses `llama3.2`, OpenAI uses `gpt-4o-mini`, and Anthropic uses `claude-3-5-haiku-latest`. |
| `TINA4_AI_KEY` | _(none)_ | Required before an OpenAI or Anthropic request. Local requests need no key. |
| `TINA4_AI_TIMEOUT` | `60` | Total request deadline in seconds, including retries and response reads. |
| `TINA4_AI_CONNECT_TIMEOUT` | `10` | Connection-establishment deadline in seconds. |
| `TINA4_AI_MAX_RETRIES` | `2` | Retries before output for connection failures, HTTP 429, and HTTP 5xx. |
| `TINA4_EMBED_URL` | _(inherits `TINA4_AI_URL`)_ | Optional embedding base URL or full endpoint. |
| `TINA4_RAG_URL` | `http://localhost:11438` | RAG service used by the developer dashboard. |
| `TINA4_VISION_URL` | `http://localhost:11437/api/chat` | Vision endpoint used by developer tools, not the app-facing AI client. |
| `TINA4_IMAGE_URL` | `http://localhost:11437/api/generate` | Image endpoint used by developer tools, not the app-facing AI client. |
| `TINA4_SUPERVISOR_URL` | `http://localhost:9999` | Rust supervisor URL used by developer tools. |
| `TINA4_MCP_REMOTE` | `false` | Allows MCP to bind beyond localhost. Do not enable it on a public production interface. |
| `TINA4_NO_AI_PORT` | `false` | Disables the developer AI port listener. |
| `TINA4_OVERRIDE_CLIENT` | `false` | Lets the framework start without the Rust client in containers and CI. |

---

## MCP

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MCP` | _(inherits `TINA4_DEBUG`)_ | Enables the MCP server. Defaults to `true` when `TINA4_DEBUG=true`, `false` otherwise. |
| `TINA4_MCP_PORT` | _(main port + 2000)_ | Port the MCP server listens on. Defaults to the framework HTTP port plus 2000. |

---

## Swagger / OpenAPI

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SWAGGER_TITLE` | `Tina4 API` | OpenAPI spec title. |
| `TINA4_SWAGGER_DESCRIPTION` | `Auto-generated API documentation` | OpenAPI spec description. |
| `TINA4_SWAGGER_VERSION` | `0.0.1` | OpenAPI spec version. |
| `TINA4_SWAGGER_CONTACT_EMAIL` | _(empty)_ | Contact email written into the generated OpenAPI `info.contact` block. |
| `TINA4_SWAGGER_LICENSE` | _(empty)_ | License name written into the generated OpenAPI `info.license` block. |
| `TINA4_SWAGGER_ENABLED` | _(inherits `TINA4_DEBUG`)_ | Mount the Swagger UI. Defaults to enabled when `TINA4_DEBUG=true`. Force `true`/`false` to override. |
| `TINA4_SWAGGER_CONTACT_TEAM` | _(empty)_ | Contact name rendered in the OpenAPI spec's `info.contact.name` field. |
| `TINA4_SWAGGER_CONTACT_URL` | _(empty)_ | Contact URL rendered in the OpenAPI spec's `info.contact.url` field. |

---

## Configuration Recipes

The tables above list every knob. These are the setups most apps actually reach for, ready to paste into `.env`. Each block sets only what the feature needs. Everything else keeps its default.

### PostgreSQL in production

One URL points the ORM, the migrations, and the query builder at Postgres. Credentials can ride in the URL or sit in their own variables, which keeps the password out of your shell history.

```bash
TINA4_DATABASE_URL=postgresql://localhost:5432/myapp
TINA4_DATABASE_USERNAME=myapp
TINA4_DATABASE_PASSWORD=changeme
TINA4_DB_POOL=4
```

`TINA4_DB_POOL=4` caps the pool at four connections (the default is 10, opened as they are needed). Set it to `0` for a single connection.

### A shared cache on Redis

The response cache and the cross-request query cache both speak to the same Redis. Point them at it and every instance shares one cache, invalidated globally on every write.

```bash
TINA4_CACHE_BACKEND=redis
TINA4_CACHE_URL=redis://localhost:6379
TINA4_DB_CACHE=true
TINA4_DB_CACHE_BACKEND=redis
TINA4_DB_CACHE_URL=redis://localhost:6379
```

If Redis is down or the driver is missing, the cache logs a warning and falls back to the file backend. It never silently stops caching.

### Sessions that survive more than one box

The file backend is fine for a single server. Move sessions to Redis the moment you run more than one instance, so a user stays logged in whichever instance answers the next request.

```bash
TINA4_SESSION_BACKEND=redis
TINA4_SESSION_REDIS_HOST=localhost
TINA4_SESSION_REDIS_PORT=6379
TINA4_SESSION_SECURE=true
TINA4_SESSION_SAMESITE=Strict
```

`TINA4_SESSION_SECURE=true` keeps the cookie off plain HTTP. Turn it on once you have TLS.

### A queue on RabbitMQ or Kafka

One URL is enough for RabbitMQ; the per-field variables only exist for split configs. The queue API stays identical whichever backend you pick.

```bash
TINA4_QUEUE_BACKEND=rabbitmq
TINA4_QUEUE_URL=amqp://guest:guest@localhost:5672/
```

Kafka reads a broker list instead:

```bash
TINA4_QUEUE_BACKEND=kafka
TINA4_KAFKA_BROKERS=localhost:9092
TINA4_KAFKA_GROUP_ID=myapp_workers
```

### WebSocket broadcasts across instances

A single server broadcasts in memory. Add a backplane and a message sent on one instance reaches clients connected to every other instance.

```bash
TINA4_WS_BACKPLANE=redis
TINA4_WS_BACKPLANE_URL=redis://localhost:6379
TINA4_WS_ALLOWED_ORIGINS=https://myapp.com
```

Set the origin allow-list in production. Empty allows every origin, which is fine in dev and risky on the public internet.

### Locked-down production headers

The defaults are already safe. These four tighten the screws for a public site on HTTPS.

```bash
TINA4_CORS_ORIGINS=https://myapp.com,https://www.myapp.com
TINA4_HSTS=31536000
TINA4_FRAME_OPTIONS=DENY
TINA4_SESSION_SECURE=true
```

Never pair `TINA4_CORS_CREDENTIALS=true` with `TINA4_CORS_ORIGINS=*`: the app refuses to start with it. Name your real origins instead.

### The dev dashboard AI, kept local

The dashboard AI talks to a local model through Ollama by default, so nothing leaves your machine. Point the URLs elsewhere only when you run the hosted Tina4 AI services.

```bash
TINA4_AI_URL=http://localhost:11437/api/chat
TINA4_AI_MODEL=qwen2.5-coder:14b
TINA4_RAG_URL=http://localhost:11438
```

---

## Minimal `.env` for Development

```bash
TINA4_DEBUG=true
TINA4_LOG_LEVEL=DEBUG
TINA4_NO_BROWSER=true
```

Debug mode lights up the Swagger UI, the dev dashboard, detailed error pages, and live reload. Keeping the browser flag on stops a new tab opening every time you save a file.

---

## Minimal `.env` for Production

```bash
TINA4_SECRET=your-long-random-secret-here
TINA4_DATABASE_URL=postgresql://user:password@db-host:5432/myapp
TINA4_CORS_ORIGINS=https://myapp.com,https://www.myapp.com
TINA4_HSTS=31536000
TINA4_MAIL_HOST=smtp.example.com
TINA4_MAIL_PORT=587
TINA4_MAIL_USERNAME=noreply@myapp.com
TINA4_MAIL_PASSWORD=your-smtp-password
TINA4_MAIL_FROM=noreply@myapp.com
```

No `TINA4_DEBUG`. It defaults to `false`, which is what you want in production. Set a real secret, a real database, locked-down CORS origins, HSTS, and SMTP credentials if you send email. Everything else has a production-appropriate default.
