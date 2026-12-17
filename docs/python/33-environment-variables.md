# Environment Variables

> **⚠️ BREAKING CHANGE - Tina4 v3.12.0**
>
> Every framework env var now requires the `TINA4_` prefix. The legacy un-prefixed names (`DATABASE_URL`, `SECRET`, `SMTP_HOST`, `HOST_NAME`, etc.) no longer work. Setting them at startup makes the framework refuse to boot with a list of renames.
>
> Run `tina4 env --migrate` to rewrite your existing `.env` automatically, or rename manually using the table below. The runtime guard prints the same mapping if it detects legacy names.
>
> **Conventional names stay un-prefixed:** `PORT`, `HOST`, `NODE_ENV`, `RACK_ENV`, `RUBY_ENV`, `ENVIRONMENT`. These are runtime/PaaS conventions, not framework config.

Tina4 Python is configured through environment variables, read from `.env` at the project root. Every variable has a sensible default, and most projects set three or four values and leave the rest alone.

This chapter lists every variable the Python framework reads, grouped by subsystem. Start with the minimum-config examples at the end, then come back here when you need to tune something specific.

---

## Core Server

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Bind address. `0.0.0.0` listens on every interface. `127.0.0.1` restricts to localhost. |
| `TINA4_HOST` | _(inherits `HOST`)_ | Explicit Tina4-specific bind address override. Takes precedence over `HOST` when both are set. |
| `PORT` | `7146` | HTTP server port. The Rust CLI prefers `TINA4_PORT` but falls back to `PORT`. |
| `TINA4_PORT` | _(inherits `PORT`)_ | Explicit Tina4-specific port override. Takes precedence over `PORT` when both are set. |
| `TINA4_HOST_NAME` | `localhost:7146` | Fully-qualified host used in generated absolute URLs (Swagger, OAuth redirects, emails). |
| `TINA4_DEBUG` | `false` | Master debug toggle. Enables Swagger UI, dev dashboard, live reload, template dump filter, error overlay. Never set to `true` in production. |
| `TINA4_STRICT_DISCOVER` | unset | Whether a file in `src/` that fails to load stops startup. Unset, startup stops outside debug (it exits naming the file) and carries on in debug, so a typo never kills the dev server. `true` makes a debug start strict too; `false` serves without the broken file, as before 3.13.169 (ADR-0112). |
| `TINA4_ENV` | `development` | Runtime environment label. Values like `development`, `staging`, `production` control dev-only features. |
| `TINA4_ENV_FILE` | `.env` | Alternative `.env` path. Read at boot before any other framework config; point at `.env.staging` or `.env.production` to switch the whole config tree. |
| `TINA4_SUPPRESS` | `false` | Suppresses the framework startup banner. Useful in CI runs or systemd units where stdout is parsed by another process. |
| `TINA4_HEALTH_PATH` | `/__health` | URL for the built-in liveness endpoint. The legacy `/health` path is kept as an alias. The body is `{status, uptime, framework}`, plus `version` when `TINA4_DEBUG=true`. |
| `TINA4_NO_BROWSER` | `false` | Stops `tina4 serve` from opening your browser on every restart. Any truthy value works (`true`, `1`, `yes`, `on`). A browser only ever opens with `TINA4_DEBUG` on, without `--no-browser`, and never when a `CI` variable is set. |
| `TINA4_OPEN_BROWSER` | `true` | Alternative flag, set to `false` to prevent the browser opening on start. |
| `TINA4_NO_RELOAD` | `false` | Disables the dev hot-reload signal from the Rust CLI. Use when you want a stable server for debugging. |
| `TINA4_DEV_POLL_INTERVAL` | `1.0` | Seconds between dev-mode mtime polls. Lower for faster reload, higher to reduce CPU. |
| `TINA4_SHUTDOWN_TIMEOUT` | `30` | Seconds a graceful shutdown (SIGTERM or SIGINT) waits for in-flight requests before it force-closes them. Under uvicorn it becomes `timeout_graceful_shutdown`. An invalid value warns and keeps 30. |
| `TINA4_REQUEST_TIMEOUT` | `30` | Built-in asyncio server: seconds a client may stay silent. Partway through a request it gets 408; between two requests the idle keep-alive connection closes quietly. `0` switches the timer off. |
| `TINA4_PUBLIC_DIR` | `src/public` | Directory served as static files under `/`. |

---

## Secrets and Authentication

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SECRET` | _(empty)_ | JWT signing secret, at least 32 bytes (`openssl rand -hex 32`). There is no built-in default: a blank or shorter secret is refused. Must be unique per environment. **Never commit.** |
| `TINA4_TOKEN_EXPIRES_IN` | `60` | Default token lifetime in minutes, for every token helper and Frond form tokens. Wins over `TINA4_TOKEN_LIMIT` when both are set. A value that isn't a positive whole number gives 60, with one warning. A lifetime argument of `0` means this default. |
| `TINA4_TOKEN_LIMIT` | `60` | The older name for `TINA4_TOKEN_EXPIRES_IN`, read only when that one is unset. |
| `TINA4_API_KEY` | _(empty)_ | Static API key. Sent as `Authorization: Bearer <key>`, it opens secured routes with no user attached, so `role()`/`can()` routes answer 403, and with `TINA4_CSRF` on such a write needs no form token. Unset means no key. |
| `API_KEY` | _(empty)_ | Legacy alias, read by `Auth.validate_api_key()` when `TINA4_API_KEY` is unset. |

---

## Database

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_DATABASE_URL` | `sqlite:///data/app.db` | Connection URL. Scheme selects the driver: `sqlite`, `postgres`, `mysql`, `firebird`. |
| `TINA4_DATABASE_USERNAME` | _(empty)_ | Overrides the username embedded in `TINA4_DATABASE_URL`. |
| `TINA4_DATABASE_PASSWORD` | _(empty)_ | Overrides the password embedded in `TINA4_DATABASE_URL`. |
| `TINA4_DATABASE_FIREBIRD_PATH` | _(empty)_ | Overrides the database path/alias parsed from `TINA4_DATABASE_URL` for Firebird. Useful for Windows backslash paths and split-config setups. |
| `TINA4_DB_CACHE` | `false` | Enables in-memory query-result caching for read queries. |
| `TINA4_DB_CACHE_TTL` | `60` | Query cache TTL in seconds when `TINA4_DB_CACHE=true`. |
| `TINA4_DB_POOL` | `10` | Default `pool` size for `Database(url)` when the caller doesn't pass `pool=` explicitly. `0` uses a single connection, lent to one request at a time. Connections open as they are needed. |
| `TINA4_DB_POOL_TIMEOUT` | `30` | Seconds a request waits for a free database connection when every one is lent out. After that it fails with an error naming `TINA4_DB_POOL`. `0` or less waits forever. |
| `TINA4_DB_RECONNECT_RETRY` | `true` | When the database connection drops, reconnect, replay the connect hooks, and run the failed statement once more. A statement is never re-run inside a transaction the server had open. Set `false` if each request keeps session state the hooks can't replay, such as row-level security set with `set_config` (ADR-0110). |
| `TINA4_ORM_PLURAL_TABLE_NAMES` | `true` | When `true`, the ORM pluralises class names into table names (`User` → `users`). Set `false` to keep them singular. |

---

## CORS

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CORS_ORIGINS` | _(empty)_ | Allowed origins, comma-separated or a JSON array. Empty denies every cross-origin request; set the origins your front end is served from. Each is `scheme://host[:port]` (http or https, no path, query, userinfo or wildcard host) or `null`, compared lower-cased with the default port dropped. `*` allows any origin, must be the only entry and has to be set explicitly. |
| `TINA4_CORS_METHODS` | `GET,POST,PUT,PATCH,DELETE,OPTIONS` | Allowed request methods (HTTP method tokens). |
| `TINA4_CORS_HEADERS` | `Content-Type,Authorization,X-Request-ID` | Allowed request headers (header-name tokens). |
| `TINA4_CORS_EXPOSE_HEADERS` | `X-Request-ID` | Sent as `Access-Control-Expose-Headers` on an allowed cross-origin response, never on a preflight or a refusal, so browser code can read those headers. `*` is not accepted. |
| `TINA4_CORS_CREDENTIALS` | `false` | Send `Access-Control-Allow-Credentials: true` to a listed origin. Required for cross-origin cookies. `true`/`false`/`1`/`0`/`yes`/`no`/`on`/`off`. |
| `TINA4_CORS_MAX_AGE` | `86400` | Preflight cache lifetime in whole seconds, 0 or more. |

The six settings are read once, at startup, after `.env` is loaded. An empty value takes the default. A value that cannot work stops startup with `CorsConfigError` (`run()` and `asgi()` exit 1, `TestClient` raises it) naming the setting, and `TINA4_CORS_ORIGINS=*` with `TINA4_CORS_CREDENTIALS=true` names both.

---

## Routing

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TRAILING_SLASH_REDIRECT` | `false` | When truthy, requests to `/foo/` are 301-redirected to `/foo` so search engines and clients only see one canonical URL per route. The root `/` is exempt. |

---

## Security Headers

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CSP` | `default-src 'self'` | `Content-Security-Policy` header. |
| `TINA4_CSRF` | `false` | CSRF token validation on POST/PUT/PATCH/DELETE. A write carrying a valid Bearer token or `Bearer <TINA4_API_KEY>` is exempt; a padded or wrong value is not. |
| `TINA4_HSTS` | _(empty/off)_ | `Strict-Transport-Security` max-age in seconds. Set `31536000` in production with HTTPS. |
| `TINA4_FRAME_OPTIONS` | `DENY` | `X-Frame-Options` header. |
| `TINA4_REFERRER_POLICY` | `strict-origin-when-cross-origin` | `Referrer-Policy` header. |
| `TINA4_COOP` | `same-origin-allow-popups` | `Cross-Origin-Opener-Policy` header. The default keeps OAuth and payment popups working; set `same-origin` for a fully isolated context (pairs with a COEP header to unlock `SharedArrayBuffer`). |
| `TINA4_COEP` | _(unset)_ | `Cross-Origin-Embedder-Policy` header, off until you set it. `require-corp` or `credentialless` (with `TINA4_COOP=same-origin`) makes the page cross-origin isolated, which `SharedArrayBuffer` and WASM threads need; `unsafe-none` is sent as written. Any other value sends no header and logs one warning naming it. |

---

## Proxies and SSRF protection

Behind a load balancer the real client IP rides in a forwarded header. Tina4 will only trust that header when the peer is a proxy you have listed in `TINA4_TRUSTED_PROXIES`. The outbound guard runs the other way: it will refuse a request aimed at a private address unless `TINA4_ALLOW_PRIVATE_REQUESTS` opts out.

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TRUSTED_PROXIES` | _(empty)_ | A comma list or a JSON array of exact proxy addresses or Classless Inter-Domain Routing (CIDR) ranges whose `X-Forwarded-For` / `X-Forwarded-Proto` headers are believed. Empty means the direct peer is always treated as the client. Only a listed proxy's `X-Forwarded-Proto` counts for the session cookie's `Secure` flag, HSTS and the CORS same-origin check, and the rate limiter tells clients apart only through a listed proxy. A malformed entry (an empty member, a port, brackets, a zone id, a hostname, a zero-padded octet, a bad prefix, or a value mixing the two forms) stops startup with `RateLimitConfigError`. A malformed `X-Forwarded-For` from a listed proxy is ignored as a whole and the proxy's own address is the client. |
| `TINA4_ALLOW_PRIVATE_REQUESTS` | _(off)_ | Server-Side Request Forgery (SSRF) opt-out. Off by default, so outbound fetches to private, loopback and link-local addresses are refused. Set truthy only in a trusted internal deployment. |

---

## Rate Limiting

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_RATE_LIMIT` | _(unset: off)_ | Off until you set it. `true`, `on` or `yes` turn the server's limiter on at 240 requests per window per IP; a positive whole number turns it on at that limit. Unset, empty, `0`, `false`, `off` or `no` leave it off, and an explicit off also stands down any `RateLimiterMiddleware` you attached (logged once). Anything else stops startup with `RateLimitConfigError`. Read once, at startup. |
| `TINA4_RATE_WINDOW` | `60` | Window in seconds, a plain decimal above zero (`0.5` works, `1e2` and `.5` don't). Checked even while the limiter is off; a bad value stops startup the same way. |
| `TINA4_RATE_LIMIT_URL` | `memory://` | Where the buckets live. `memory://` counts in this one process. `redis://` or `valkey://` shares one quota between workers: `redis://[[user]:password@]host[:port][/db][?prefix=name]` (port 6379, db 0, prefix `tina4:rl` by default). With the limiter on, `memory://` with `WEB_CONCURRENCY` above 1 and an unreachable Redis at startup stop startup. If Redis stops answering later, requests are let through, one error is logged a minute, and `is_degraded()` in `tina4_python.core.rate_limiter` reports `true` until it answers. It never falls back to memory. |

---

## Sessions

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_BACKEND` | `file` | Storage backend. Options: `file`, `redis`, `valkey`, `mongodb` (or `mongo`), `memcached`, `database`. |
| `TINA4_SESSION_TTL` | `3600` | Session expiry in seconds (1 hour). `0` means the session never expires and its cookie lasts for the browser session. A negative, decimal or text value uses 3600, with one warning. |
| `TINA4_SESSION_SAMESITE` | `Lax` | SameSite cookie attribute. Options: `Strict`, `Lax`, `None`. |
| `TINA4_SESSION_PATH` | `data/sessions` | Filesystem path for the file backend. |
| `TINA4_SESSION_NAME` | `tina4_session` | Name of the session cookie sent to the browser. A name that isn't a valid cookie name is replaced by `tina4_session`, with one logged error. |
| `TINA4_SESSION_HTTPONLY` | `true` | Sets the `HttpOnly` cookie attribute so JavaScript on the page cannot read the session ID. |
| `TINA4_SESSION_SECURE` | `false` | Forces the `Secure` cookie attribute so the session cookie is only sent over HTTPS. Without it the flag is set when the request arrived over HTTPS (directly, or through a proxy listed in `TINA4_TRUSTED_PROXIES`). Turn it on behind a TLS proxy you don't list. |

### Redis/Valkey session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_REDIS_HOST` | `localhost` | Redis host. |
| `TINA4_SESSION_REDIS_PORT` | `6379` | Redis port. |
| `TINA4_SESSION_REDIS_PASSWORD` | _(none)_ | Redis auth password. |
| `TINA4_SESSION_REDIS_DB` | `0` | Redis database number. |
| `TINA4_SESSION_VALKEY_HOST` | `localhost` | Valkey host. |
| `TINA4_SESSION_VALKEY_PORT` | `6379` | Valkey port. |
| `TINA4_SESSION_VALKEY_PASSWORD` | _(none)_ | Valkey auth password. |
| `TINA4_SESSION_VALKEY_DB` | `0` | Valkey database number. |

### MongoDB session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_MONGO_URI` | `mongodb://localhost:27017` | MongoDB connection string (`TINA4_SESSION_MONGO_URL` is accepted as a legacy alias). |
| `TINA4_SESSION_MONGO_DB` | `tina4` | MongoDB database name. |
| `TINA4_SESSION_MONGO_COLLECTION` | `sessions` | MongoDB collection name. |
| `TINA4_SESSION_MONGO_USERNAME` | _(none)_ | Login user, for a server that needs one. |
| `TINA4_SESSION_MONGO_PASSWORD` | _(none)_ | Login password. |

With credentials set (here or in the URI), the store logs in through `pymongo` only. Without `pymongo` installed, every session operation fails with an error naming it.

### Memcached session backend

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SESSION_MEMCACHED_HOST` | `localhost` | Memcached host. |
| `TINA4_SESSION_MEMCACHED_PORT` | `11211` | Memcached port. |
| `TINA4_SESSION_MEMCACHED_PREFIX` | `tina4:session:` | Key prefix for session entries, so one Memcached instance can serve several apps. |

---

## Templates

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_TEMPLATE_CACHE_TTL` | `0` | Frond template compile-cache TTL in seconds. `0` keeps compiled templates in memory permanently; set to a positive value if you want the engine to recompile after N seconds (rarely needed; `tina4 serve` invalidates the cache automatically on file change). |

---

## Cache

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_CACHE_BACKEND` | `memory` | Response cache backend. Options: `memory`, `file`, `redis`, `valkey`, `memcached`, `mongodb`, `database`. Falls back to `file` if the configured backend is unreachable. |
| `TINA4_CACHE_DIR` | `data/cache` | Cache directory for the file backend. |
| `TINA4_CACHE_TTL` | `60` | Default cache TTL in seconds. |
| `TINA4_CACHE_MAX_ENTRIES` | `1000` | Maximum cache entries. Oldest entries evicted first. |
| `TINA4_CACHE_URL` | `redis://localhost:6379` | Connection URL for remote cache backends. For `database`, falls back to `TINA4_DATABASE_URL` when unset. |
| `TINA4_CACHE_USERNAME` | _(none)_ | Username for the cache backend. May also be embedded in `TINA4_CACHE_URL`. |
| `TINA4_CACHE_PASSWORD` | _(none)_ | Password for the cache backend. May also be embedded in `TINA4_CACHE_URL` (e.g. `redis://:pass@host`). Memcached is unauthenticated. |

---

## Queues

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_QUEUE_BACKEND` | `lite` | Queue backend. Options: `lite` (file-based), `kafka`, `rabbitmq`, `mongo`, `database`. |
| `TINA4_QUEUE_PATH` | `data/queue` | Filesystem path for the lite backend. |
| `TINA4_QUEUE_URL` | _(none)_ | Connection URL for remote backends. |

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
| `TINA4_WS_BACKPLANE` | _(none)_ | Backplane type. Set `redis` for multi-instance broadcasts. |
| `TINA4_WS_MAX_CONNECTIONS` | `10000` | Open WebSocket connections a server holds. The next upgrade is answered `503 Service Unavailable` before the handshake; a closed connection frees its slot. |
| `TINA4_WS_MAX_FRAME_SIZE` | `1048576` | Largest WebSocket frame payload a server accepts, in bytes (1 MiB). A frame declaring more is refused on its header: a warning is logged and that connection is closed. |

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
| `TINA4_MAIL_IMAP_ENCRYPTION` | `tls` | IMAP transport encryption. Options: `tls`, `starttls`, `none`. Invalid values fall back to `tls` so a typo can't accidentally disable encryption. |
| `TINA4_MAIL_CAPTURE` | `false` | Force local DevMailbox capture and skip SMTP, even when an SMTP host exists. A missing host also captures. |
| `TINA4_MAIL_REDIRECT_TO` | _(none)_ | Comma-separated safety recipients for real SMTP delivery. Replaces To, Cc, and Bcc. |
| `TINA4_MAILBOX_DIR` | `data/mailbox` | Storage directory for captured mail. This setting does not enable or disable capture. |

> `TINA4_DEBUG` does not suppress email. On staging, set `TINA4_MAIL_CAPTURE=true` to keep every message local, or set `TINA4_MAIL_REDIRECT_TO=qa@example.com,product@example.com` to exercise SMTP without reaching original recipients. Capture takes precedence when both are set.

> `TINA4_MAIL_HOST`, `TINA4_MAIL_PORT`, `TINA4_MAIL_USERNAME`, `TINA4_MAIL_PASSWORD`, `TINA4_MAIL_FROM`, `TINA4_MAIL_FROM_NAME`, `TINA4_MAIL_IMAP_HOST`, `TINA4_MAIL_IMAP_PORT` are accepted as legacy aliases. New projects should use the `TINA4_MAIL_*` names.

---

## Logging

Logs default to stdout in `text` format. Set `TINA4_LOG_OUTPUT=file` plus `TINA4_LOG_FILE=app.log` to write to disk; the framework rotates at `TINA4_LOG_ROTATE_SIZE` bytes and keeps `TINA4_LOG_ROTATE_KEEP` backups (`app.log.1` ... `app.log.N`). Switch `TINA4_LOG_FORMAT=json` for one structured record per line, perfect for shipping to Loki, Datadog, or any JSON-aware log aggregator.

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOG_LEVEL` | `ERROR` | Minimum log level written to files. Options: `ALL`, `DEBUG`, `INFO`, `WARNING`, `ERROR`. |
| `TINA4_LOG_FILE` | _(empty - stdout only)_ | Path to a log file. Empty leaves logs on stdout. Relative paths are resolved against `TINA4_LOG_DIR`; absolute paths are used verbatim. |
| `TINA4_LOG_DIR` | `logs` | Directory for log files. Joined with `TINA4_LOG_FILE` when the latter is a relative path. |
| `TINA4_LOG_FORMAT` | `text` | Output format. `text` writes the human-readable `[INFO   ] message` form; `json` writes one structured JSON record per line. |
| `TINA4_LOG_OUTPUT` | `stdout` | Where logs go. Options: `stdout`, `file`, `both`. |
| `TINA4_LOG_CRITICAL` | `false` | Enables the `Log.critical(...)` level above `error`. When off, calls to `Log.critical()` are silent no-ops. |
| `TINA4_LOG_ROTATE_SIZE` | `10485760` | Bytes per file before rotation (default 10 MB). `0` disables rotation entirely. |
| `TINA4_LOG_ROTATE_KEEP` | `5` | Number of rotated files to keep (`app.log.1` ... `app.log.N`). Older files are deleted on the next rotation. |
| `TINA4_LOG_MAX_SIZE` | `10485760` | Legacy alias for `TINA4_LOG_ROTATE_SIZE`. Per-file log size limit in bytes (10 MB). Rotated when exceeded. |
| `TINA4_LOG_KEEP` | `5` | Legacy alias for `TINA4_LOG_ROTATE_KEEP`. Number of rotated log files to retain. |

---

## Uploads

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MAX_UPLOAD_SIZE` | `10485760` | Maximum multipart upload size in bytes (10 MB). |

---

## Localisation

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_LOCALE` | `en` | Default locale for the I18n module. |
| `TINA4_LOCALE_DIR` | `src/locale` | Directory containing locale JSON files. |

---

## Services (background tasks)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SERVICE_DIR` | `src/services` | Directory scanned for service classes. |

---

## Application AI Client and Developer AI Tools

The app-facing `Ai` client and the developer dashboard share the `TINA4_AI_*` namespace. The client supports local OpenAI-compatible servers, OpenAI, and Anthropic. See [Chapter 40: AI Client](40-ai-client.md) for code examples.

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

## Swagger / OpenAPI

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_SWAGGER_TITLE` | `Tina4 API` | OpenAPI spec title. |
| `TINA4_SWAGGER_DESCRIPTION` | _(empty)_ | OpenAPI spec description. |
| `TINA4_SWAGGER_VERSION` | `1.0.0` | OpenAPI spec version. |
| `TINA4_SWAGGER_ENABLED` | _(inherits `TINA4_DEBUG`)_ | Toggle the Swagger UI on or off independently of debug mode. Set `true` in production to keep API docs available without enabling the rest of the dev surface. |
| `TINA4_SWAGGER_CONTACT_EMAIL` | _(empty)_ | Contact email rendered in the OpenAPI spec's `info.contact.email` field. |
| `TINA4_SWAGGER_LICENSE` | _(empty)_ | License name in the OpenAPI spec's `info.license.name` field (e.g. `MIT`, `Apache-2.0`). |
| `TINA4_SWAGGER_CONTACT_TEAM` | _(empty)_ | Contact name rendered in the OpenAPI spec's `info.contact.name` field. |
| `TINA4_SWAGGER_CONTACT_URL` | _(empty)_ | Contact URL rendered in the OpenAPI spec's `info.contact.url` field. |

---

## GraphQL

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_GRAPHQL_ENDPOINT` | `/graphql` | URL path the GraphQL handler is mounted on. POST serves queries, GET serves the GraphiQL IDE. |
| `TINA4_GRAPHQL_AUTO_SCHEMA` | `true` | When `true`, the framework auto-builds the GraphQL schema from every registered ORM model on boot. Set `false` if you want to define the schema manually with `gql.schema.add_type(...)`. |
| `TINA4_GRAPHQL_MAX_NODES` | `1000` | Maximum nodes a single query may request before the handler rejects it. Caps query cost against a deeply nested or aliased request. Set `0` to disable the limit. |

---

## MCP (Model Context Protocol)

| Variable | Default | Description |
|----------|---------|-------------|
| `TINA4_MCP` | _(inherits `TINA4_DEBUG`)_ | Toggle the built-in MCP dev-tools server. Set explicitly to keep the MCP endpoint exposed in a debug-disabled deployment (e.g. for a remote AI assistant). |
| `TINA4_MCP_PORT` | _(framework port + 2000)_ | TCP port for the MCP server. The default offset keeps it clear of both the main server (default `7145`) and the AI test port (`+1000`). |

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

`TINA4_SESSION_SECURE=true` keeps the cookie off plain HTTP. Turn it on once you have TLS. If a proxy ends TLS in front of the app, you can list it in `TINA4_TRUSTED_PROXIES` instead, and the cookie gets `Secure` whenever that proxy says the request arrived over HTTPS.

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
TINA4_RATE_LIMIT=100
TINA4_TRUSTED_PROXIES=10.0.0.5
```

No `TINA4_DEBUG`. It defaults to `false`, which is what you want in production. Set a real secret, a real database, locked-down CORS origins, HSTS, and SMTP credentials if you send email. The rate limiter stays off until `TINA4_RATE_LIMIT` is set, and `TINA4_TRUSTED_PROXIES` names the load balancer in front of the app (use its real address), so the limiter and the session cookie see the real client and scheme. Everything else has a production-appropriate default.
