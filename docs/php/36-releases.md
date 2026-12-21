# Release Notes

## v3.13.173 (2026-12-21) - Security release

Update to this one. It closes seven holes, and three of them need no login.

**Python, Ruby and Node: what a block prints is text, never template code.** This is the one to update for. Every block of a template with `{% extends %}` was rendered, pasted into the layout, and the whole page was rendered again. Somebody who put `{{ ... }}` in their display name had it run as part of your template. In Python that could reach the operating system. A block is rendered once now and its output is left alone. PHP was never affected. Python's templates also refuse names such as `__globals__` on any object now, as Node already did.

**PHP: a template calls only the functions you gave it.** `{{ fmt(x) }}` used to call any PHP function whose name was in the render data. An app that passes request values into `render()` could be made to run a function of the visitor's choice. A string or an array from the data is never called now, and it can't hide a helper you registered with `addGlobal`.

**Ruby and Node: `limit` and `offset` are whole numbers, or nothing runs.** Both were written into the SQL as given. In Ruby a GraphQL list query built by `from_orm` carried them straight from the visitor, without signing in. In Node an app that passed a query-string value to `Model.cached`, `hasMany` or a server database had the same problem. Ruby's GraphQL now checks the type of every argument too.

**Mail refuses a line break in a field.** An address, a header, the reply-to, the subject, the from name or an attachment name with a line break could add headers or recipients, or send a whole message of its own. PHP, Ruby and Node were affected. Python's standard library already refused them; all four now follow one rule and give one message. A header value may still be folded.

**Node: SQL Server logins are encrypted.** The adapter told the server it couldn't encrypt, so the password crossed the network in the open. Connections now use TLS by default. The server's certificate isn't checked unless you ask, and the log says so once per host.

**All four: a logout can no longer be undone.** A request that was busy saving when another one logged out would write the deleted session back. The browser had dropped its cookie by then, but a stolen copy was signed in again. Now a save writes a session only while the store still holds it, on files, Redis, Valkey, Memcached, MongoDB and databases.

**All four: a login guard must ask who, not only whether.** The guards in our own chapters let in any valid token, and the form token on a public page is one. Every example now checks for an identity. The built-in guards always did.

Two template fixes came with it. In Python, Ruby and Node a block inside a `{% live %}` region refreshes with fresh data. In PHP a child's block replaces the layout's inside `{% spaceless %}`, `{% autoescape %}`, `{% cache %}` and `{% live %}` too, where it was ignored.

Node's `RequestLogger` also escapes control characters, so a URL can't write its own log line, and `TINA4_SESSION_TTL=0` keeps a PHP session as documented.

**Behaviour changes**

- **Check your own login guards.** If you copied one from our docs, add the identity check: `is_identity_payload(payload)` in Python, `Auth::isIdentityPayload($payload)` in PHP, `Tina4::Auth.identity_payload?(payload)` in Ruby, `isIdentityPayload(payload)` in Node.
- Python, Ruby and Node: template code in your data prints as text inside a block, as it always did outside one.
- **Log out with `destroy()`, not `clear()`.** Some of our examples used `clear()`, which empties the session and leaves it alive.
- Python, Ruby and Node: a session handler you wrote yourself works as before. Add `update(id, data, ttl)` to it, writing only a session that is still stored and returning whether it did, and a logout holds there too.
- PHP: a function registered by name, `addGlobal('up', 'strtoupper')`, no longer runs. Register `strtoupper(...)` or a closure.
- Ruby and Node: a limit or offset that isn't a whole number raises. A string of digits still works. Ruby GraphQL arguments declared as a hash are checked for type and for being required.
- Node: add `?encrypt=false` for a SQL Server too old for TLS 1.2, or `?trustServerCertificate=false` to check its certificate.

Thank you to M1gael and justin-k-bruce, who reported five of these privately and sent fixes for four.

## v3.13.172 (2026-12-18) - After hooks forgiven, guards that don't guard refused

Every framework moves to 3.13.172. If 3.13.171 turned your pages into a 500, this is the fix. PHP apps on the built-in server should take it for the security fix too.

**An after hook may return the pair again.** Up to 3.13.170 we told you to end an after hook with the request and response pair. 3.13.171 made that a 500, so one global hook took down every routed page, health checks included. The pair now keeps the response, exactly as returning nothing does, and the log asks for the newer form once per hook. A pair that carries a different response is still a logged 500, because ignoring it would lose the response you built.

**A middleware class without a hook stops the boot.** The dispatcher only calls hooks it can recognise: `before_*` and `after_*` in Python and Ruby, a `public static` `before*` or `after*` in PHP, a `static` one in Node. A class with none used to be accepted and never run, so a guard with a misnamed hook guarded nothing. The app now refuses to start, and the error names the class, the route it is on and the methods it has. A class attached after the app has started refuses its requests with a logged 500.

**PHP: request headers stay out of the proxy setting.** The built-in server no longer lets a request header set `$_SERVER['HTTP_PROXY']`, which command-line HTTP clients read as the outgoing proxy. The header is still on `$request->headers`. Apps served by Apache, nginx or PHP-FPM don't use this server.

**Behaviour changes**

- If the boot stops with `MiddlewareConfigError`, give the class a hook such as `before_check` (`beforeCheck` in PHP and Node), or remove it. If it was meant to guard a route, that route has been open, so check what was reachable.
- Python: a two-argument function in a middleware list never ran, and is refused as well. Give it a third `next_handler` argument, or make it a class with a hook.
- Python's example app had this very bug: its admin pages carried a guard that never ran. If you copied `AdminAuth` from it, rename `before` to `before_admin`.
- The Python chapter's request timer stored its start time on the request, which raises. It keeps it in a `ContextVar` now.

## v3.13.171 (2026-12-17) - Settled before 3.14: the type decides, one shutdown, and an index on every foreign key

Every framework moves to 3.13.171. This release settles the Proposed decisions before 3.14, the stable line, and most of them change how a handler's answer leaves the server. Read the behaviour changes at the end first: a string you return is no longer HTML.

**The type decides what a handler sends (ADR-0050).** What a handler returns picks the representation, and nothing is guessed from the content any more. A string is `text/plain`, even when it starts with `<h1>`: use `html()` or `render()` for markup. A map, a list, an ORM model or a database result is strict JSON. A number or a bool is a JSON value, so `return 404` is the body `404` and never a status. Bytes are `application/octet-stream`. A handler that returns nothing sends the response as it left it, or 204 when it never touched it. Every helper sets one buffered response, and nothing is written until the after-middleware has run (python#408, php#465, ruby#235, nodejs#278).

**JSON means the same thing everywhere.** A response, `to_json()` on a model and `to_json()` on a result all follow one rule: ISO 8601 dates with a `T`, bytes as base64, UUIDs and decimals as strings. A set, NaN, Infinity, an integer past 2^53-1, a cycle or an object JSON can't represent raises a serialisation error that names the `$.path` and the type, never the value, and in production that's a 500.

**`file()` streams.** `file(path, status, content_type, download, filename, root)` opens the file once and streams it in 64 KiB pieces at the client's pace, so a large file never sits in memory. A `..` segment is a 403, a path outside `root` is refused, and a directory, FIFO or missing file is a 404. `download` adds an RFC 6266 `Content-Disposition` with a UTF-8 `filename*`.

**Binary bytes come back whole.**
- PHP on SQLite cut a binary string at its first NUL byte, without an error, through `execute()`, `insert()` and `save()`; a payload starting with `\x00` came back empty. PostgreSQL stored nothing past the first NUL, through both ext-pgsql and pdo_pgsql. Firebird trimmed trailing spaces off every string. MSSQL over pdo_dblib trimmed trailing spaces from `VARCHAR(n)` and trailing `0x00` from `VARBINARY(n)` on every write. All four now store and return the bytes as sent (php#468, php#469).
- Ruby raised `string contains null byte` when binding bytes with a NUL to PostgreSQL; they now bind as `bytea`. MSSQL `(MAX)` values were cut at 4096 bytes without a warning, and now come back whole. `load("filter", params)` no longer adds a `LIMIT 1` that Firebird and MSSQL reject (ruby#237).
- Node's SQLite adapter returned a bare `Uint8Array` for a BLOB; it's now a `Buffer`, like every other adapter (nodejs#279).
- Python and Ruby gain the same SQLite NUL guard as real tests (python#409, ruby#236).

**Firebird reports its primary key.** PHP read the key query's column under the wrong case, so `primaryKey()` returned nothing and every keyed `update()`/`delete()` without a filter was refused. All four now report the key and its position, so a composite `PRIMARY KEY (b, a)` comes back in declared order (php#470, python#410, ruby#238, nodejs#280).

**Middleware hooks answer from one table (ADR-0045).** A before hook returns a Response to answer, `false` to refuse with a 403, or nothing (or the framework's pair) to carry on. After nothing or the pair, a status of 400 or more still stops the chain, so a guard that sets a 401 fails closed. An after hook returns nothing to keep the response, or a Response to replace it, and the after chain always runs to the end. Any other value, from either kind of hook, is a logged 500 instead of being guessed at. The pre-match after hooks now run on a short-circuit in PHP too, and Python keeps what they return (python#414, php#476, ruby#244, nodejs#285).

**A clean 500 from middleware keeps what the request already set.** It replaces only the failed body's Content-Type, Content-Length and Content-Disposition; the cookies and headers the handler and earlier hooks set all survive. Node used to drop them all, and Python, PHP and Ruby used to keep the failed body's Content-Disposition, so a browser could save the error page as a download (python#421, php#484, ruby#251, nodejs#292).

**Health and readiness are system routes (ADR-0046).** `/health` (liveness) and the new `/ready` (readiness) run ahead of every app middleware, CORS, rate limiting and sessions, and answer with `Cache-Control: no-store`. Readiness runs the registered checks with a bounded deadline (`TINA4_READINESS_TIMEOUT`), so a hung dependency can't hang the probe. An opened database is checked, and so is a shared rate-limit store (`TINA4_RATE_LIMIT_URL`) while it's degraded. From the moment a graceful shutdown starts, readiness answers 503 and runs no checks, so a load balancer stops sending traffic before the server goes. Uptime is measured on a monotonic clock. The Docker images gain a `HEALTHCHECK` that calls `/health` with the image's own runtime (python#433, php#480, ruby#242, nodejs#284).

**One shutdown, in the same order everywhere (ADR-0047).** On SIGTERM a server stops accepting, lets the requests in flight finish, then runs the shutdown hooks newest first, closes the database and writes its last log line. `TINA4_SHUTDOWN_TIMEOUT` is the whole budget: the requests get it less a cleanup reserve of up to five seconds, and the hooks and the database close get the reserve. A failing hook doesn't stop the rest, and a second shutdown does nothing. Node's production cluster used to die on SIGTERM to the primary and drop the request in flight; it now drains and exits 0, and a worker that won't drain is killed at the deadline. A signal that arrived while Node was still starting could kill it outright; Node now owns the signals from the first line of `startServer()` (python#419, php#481, ruby#248, nodejs#289, nodejs#294).

**CORS settings are checked once, at startup (ADR-0048).** All four read the `TINA4_CORS_*` settings after `.env` loads and refuse to start on a bad one, naming it. That covers an origin with a path, query or wildcard host, `*` mixed with other origins, an empty entry, a method or header that isn't a valid token, and a max-age that isn't whole seconds. Configured origins are compared as `scheme://host[:port]`, so `https://Allowed.Example/` matches the browser's `https://allowed.example`. Allowed cross-origin responses now carry `Access-Control-Expose-Headers: X-Request-ID`, set with `TINA4_CORS_EXPOSE_HEADERS`. PHP applies CORS by itself now, with no `Router::use(CorsMiddleware::class)` needed (python#413, php#475, ruby#243, nodejs#286).

**The rate limiter is a token bucket, and it's off until you ask (ADR-0049).** All four now refill a bucket per client instead of counting a fixed window, so a burst at a window's edge can't double the allowance. The limiter is off by default everywhere, Node included. `TINA4_RATE_LIMIT=<n>` turns it on at n requests a minute, and `true`, `on` or `yes` means 240. `TINA4_RATE_LIMIT_URL=redis://...` shares the buckets between processes and machines; if that store stops answering, the limiter degrades and says so instead of failing requests. `X-RateLimit-Reset` is now the Unix time the bucket is full again, and a 429 carries `Retry-After`. A malformed `TINA4_TRUSTED_PROXIES` entry stops startup and names the entry. Node's Redis client now reconnects after an outage (python#418, php#479, ruby#245, nodejs#287).

**A form for a visitor without a session stores nothing (ADR-0119).** `form_token()` for a visitor with no session used to create a session record just to check the post. The token is now bound to a signed `tina4_csrf` cookie instead, and the session store isn't touched. A visitor who has a session keeps the session binding and gets no cookie. A cookie-bound token passes only with its own signed cookie: a missing, tampered, unsigned or borrowed cookie is a 403 `CSRF_INVALID`. A page that issues the cookie is never cached: the response cache refuses it, and it goes out with `Cache-Control: no-store` (python#415, php#472, ruby#239, nodejs#281).

**New opt-in: `TINA4_COEP` (ADR-0097).** It sets the Cross-Origin-Embedder-Policy header to `require-corp`, `credentialless` or `unsafe-none`. With `TINA4_COOP=same-origin` the page becomes cross-origin isolated, which `SharedArrayBuffer` and WASM threads need. It's off by default, so cross-origin images, scripts and frames load as before. Any other value sends no header and logs one warning, since a browser reads an unknown value as `unsafe-none` anyway. A route that sets the header itself keeps its own value (python#411, php#473, ruby#240, nodejs#282).

**Proven, not changed.** `ormcollection_contract.json` now drives the same 260-row cases through the collection total and `to_paginate` in all four, on SQLite and PostgreSQL, and found no differences (ADR-0064). The PHP database chapter now says how the Firebird driver is chosen: the native `ibase_*` extension first, `pdo_firebird` when it's missing, and `TINA4_FIREBIRD_DRIVER=pdo` to force it (ADR-0037).

**Foreign key columns get an index, and the constraint is yours to ask for (ADR-0122).** When `create_table()` or a generated migration builds a table, every foreign key column now gets an index, `idx_<table>_<column>`, on every engine. Opt out with `index=False`. A field can also ask for a real constraint, `ForeignKeyField(to=User, constraint=True, on_delete="cascade")`, on PostgreSQL, MySQL, MSSQL and SQLite; Firebird refuses it at create time. Without the opt-in the field still makes no constraint, as before. On the way: Node's `foreignKey` columns are INTEGER instead of TEXT, Ruby's foreign key columns are nullable by default, generated migrations no longer fail on PostgreSQL over `AUTOINCREMENT`, and a Firebird `save()` into a table `createTable()` built no longer sends a NULL id in PHP and Ruby (python#422, php#485, ruby#252, nodejs#293).

**Firebird ids no longer collide with rows already in the table.** `get_next_id` / `getNextId` on Firebird created its generator at 0, so on a table that already held rows it handed out ids the table already had, and the next insert collided with an existing row. In all four frameworks the generator is now created on first use, starting after the table's highest id. On the way, Ruby's MSSQL `commit` no longer fails after a standalone write, and Node's Firebird and MSSQL `commit()` / `rollback()` do nothing when no transaction is open, as Python and PHP already did (python#429, php#491, ruby#256, nodejs#302).

**Ruby's `generate model` names the spec file it writes.** The summary and the `--json` `test_paths` said `spec/<name>_spec.rb`, but the file written was `spec/<table>_model_spec.rb` (ruby#257).

**AutoCrud pages stay inside their bounds.** `?limit=0` or a negative limit used to read the whole table, past the 100-row cap; it now gives a one-row page. A negative offset becomes 0, an offset past 2^53-1 is clamped instead of a 500, and so is the page number reported back, in the AutoCrud list and in `to_paginate()` on results and collections. A non-numeric `?limit=` falls back to the default page of 10. The same rule as the 100-row cap, applied at the other end (PAGE-DEC-01). Thanks to Schalk for the clamp (python#431, php#494, ruby#259, nodejs#305, python#435, php#497, ruby#263, nodejs#308).

**A route declared cached is cached.** Python's `@cached(max_age=...)` set a flag that nothing read, so it did nothing; it now caches the route for that long, as Ruby's `.cache` and the PHP and Node declarations already did. A route that declares a cache and also lists the response-cache middleware now runs one cache, not two, in whichever order they're given. `X-Cache` and `X-Cache-TTL` now mean the same thing in all four: a MISS carries the lifetime the response was stored for, a HIT carries the seconds it has left, and a response the cache didn't store carries neither (python#423, php#482, ruby#249, nodejs#290).

**A logging helper can name its own caller.** Every log method (`debug`, `info`, `warning`, `error`, `critical`) takes `levels_back` (`levelsBack` in PHP and Node), so with `TINA4_LOG_FUNC` on, a helper that logs for somebody else stamps the function that called it. It must be a whole number; anything else is the logger's argument error. The logger now tells its own frames apart by what they are, not by name, so an app function or a facade method called `info` or `error` is stamped correctly too. Node reads past its default ten stack frames, and Ruby takes context as keywords, `Log.warning("msg", error: e.message)`, as Python does. Started by Schalk (python#432, php#495, ruby#261, nodejs#306).

**A Redis or Valkey cache error leaves a trace.** A cache operation that fails after start-up still serves its fail-open answer (a get is a miss, a set does nothing), and now logs `Cache <op> failed; serving fail-open (backend error swallowed)`. It logs at most once per operation a minute, with a count of the lines held back, so an outage can't flood the log. The operation names are the same on every transport (get, set, delete, clear, stats). A database index the server refuses now falls back to the file backend instead of quietly using database 0, and a backend that's down at start-up no longer logs a false "serving fail-open" line before its fallback. Started by Schalk (python#436, php#493, ruby#260, nodejs#304).

**Fixed: Ultipa updates that add several keys.** The Ultipa graph adapter's `update_node` / `updateNode` failed with a "write conflict" whenever it set two or more keys the node didn't have yet (gqldb 6.3). The statement now returns the node itself, and the server accepts it. Python, Ruby and Node CI gain a `graph` job that runs the live graph cases against real Neo4j, Memgraph and ArangoDB, as PHP's already did, so the main test jobs no longer skip them; Ultipa stays lab-only (python#434, php#496, ruby#262, nodejs#307, nodejs#309).

**Node: security updates for the optional database drivers.** `mongodb` is now `^7.9.0` (GHSA-qmhq-mh7j-xr7c, GHSA-c5cf-gf4q-92vj, GHSA-77w5-j825-v4qm) and `tedious` is now `^20.4.4` (GHSA-2mw9-3rwf-qwcg). The ORM, queue, session, cache and DocStore paths were proven against MongoDB 7 and 8 and SQL Server 2022 (nodejs#312, nodejs#301).

**The skills.** Each developer skill now says plainly that a foreign key column needs an index, and that PostgreSQL never makes one, even when the constraint is there. It also teaches the ADR-0050 return types. The `tina4-maintainer` copies agree across the four repos again.

**Behaviour that changed.** Check these before you upgrade:
- A returned string is `text/plain`, never HTML. Return `response.html(...)` or `response.render(...)` for a page.
- A returned number is a JSON body, never a status. Set the status with `status()` or the helper's status argument.
- A value JSON can't represent is a 500 in production, not a string.
- Ruby: `response.csv` and `response.add_cors_headers` are gone. CSV is `call(csv, 200, "text/csv; charset=utf-8")` or `file(path, download: true)`; CORS is the middleware and `TINA4_CORS_ORIGINS`.
- PHP, Firebird: a `CHAR(n)` value keeps its padding and a `VARCHAR` keeps its trailing spaces, as stored. Trim in your code if you relied on the old trim.
- PHP, MSSQL over pdo_dblib: `ANSI_PADDING` is fixed per column when the table is created, so a table created earlier over dblib keeps trimming until it is recreated or the column is altered.
- A page that renders `{{ form_token() }}` for a visitor without a session goes out with `Cache-Control: no-store`, whatever the route set.
- During a rolling upgrade, an anonymous form rendered by a 3.13.171 instance and posted to an older one is refused with 403. Finish the rollout, or keep a visitor on one version. Forms rendered before the upgrade keep working until their session expires.
- An after hook that returns the `(request, response)` pair, `false` or anything but nothing or a Response is now a logged 500: change `return request, response` in after hooks to return nothing. (3.13.172 accepts the pair again, with a logged warning.) A before hook that returns something outside its table (`true`, a string, a pair carrying a different response) is a logged 500 too, instead of carrying on. PHP: `Middleware::applyHookResult` is removed. Ruby: `ResponseCache#after_cache` returns `nil`.
- `TINA4_SHUTDOWN_TIMEOUT` must be a positive number of seconds. `0`, a negative value, or anything that isn't a plain number (`abc`, `30s`, `1e3`) now stops the boot with a message naming the setting; it used to warn and use 30. Set a positive number (fractions are fine) or remove it for the default. In Ruby and Node, `0` no longer means "close at once": use a small value such as `0.5`.
- The shutdown timeout is now the whole budget, not just the drain: Python's uvicorn gets `ceil(drain)`, and Ruby's Puma `force_shutdown_after` gets the drain.
- PHP: `$app->onShutdown()` hooks run newest first, before the database closes, and the call returns a removable handle instead of `$app`, so split a chained `->onShutdown($a)->onShutdown($b)` into two calls. `$app->shutdown()` returns a bool.
- Node no longer rate-limits unless you ask. Set `TINA4_RATE_LIMIT=100` to keep the old 100 a minute, or `true` for the new default of 240.
- `X-RateLimit-Reset` is now a Unix time, not a number of seconds: a client that slept for it should sleep for `X-RateLimit-Reset - now`, or use `Retry-After`.
- A malformed `TINA4_TRUSTED_PROXIES` entry now stops startup. Fix the entry the error names.
- `request.ip` is canonical. Compare it with forms like `2001:db8::1` and `203.0.113.9`, not hand-written variants.
- With the limiter on across several processes (Node's production cluster, PHP under php-fpm, Apache or `php -S`), set `TINA4_RATE_LIMIT_URL=redis://...` so they share one count.
- Node: the limiter's `check()` and `reset()` return promises. PHP: use `RateLimit::loadPolicy()`, and a route's own limit is `->middleware([new RateLimiter(5, 60)])`. Ruby: drop any `DefaultRateLimiter` registration of your own.
- `TINA4_CORS_ORIGINS=*` with `TINA4_CORS_CREDENTIALS=true` now stops startup, naming both settings; it used to warn and drop the credentials. List the exact origins, or set credentials to false.
- Any invalid `TINA4_CORS_*` value now stops startup instead of being ignored. The error names the setting.
- Tables that already exist get no new index. Add it yourself in a migration for each foreign key column, especially on PostgreSQL: `CREATE INDEX idx_posts_user_id ON posts (user_id);`
- Firebird: a generator an earlier version already created at 0, on a table with rows, isn't changed by the fix. Move it past the highest id once, for example `ALTER SEQUENCE GEN_ORDERS_ID RESTART WITH <highest id + 1>;`.
- Node: an app on the `mongodb` 6 driver moves to 7 (`npm install mongodb@7`), and an app pinned to `tedious` 19 moves to 20 (`npm install tedious@20`). Both need Node 22, which Tina4 already requires.
- An app route on a reserved system path (health, readiness) now stops the start. Move the route.
- An invalid health or readiness path setting is no longer repaired quietly. Set a plain absolute path.
- Health and readiness probes skip every app middleware, CORS, rate limiting and sessions. Move any probe telemetry out of middleware.
- Readiness is new, and an opened database gates it. Point your orchestrator's readiness probe at `/ready`, or unregister the `database` check if the database is optional.
- A `no-store` response no longer gets the automatic ETag.
- The Docker images now carry a `HEALTHCHECK`. A plain `docker run` doesn't restart on unhealthy; an orchestrator decides what to do with it.

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.170 (2026-12-05) - A token that always expires, and one rule for every credential

Every framework moves to 3.13.170. This release settles how tokens, sessions, sign-in and the rate limiter behave, and makes the four frameworks agree. Read the behaviour changes at the end first: an invalid rate-limit setting now stops the start.

**A token always expires.** A lifetime of 0 passed to `get_token`/`getToken` now means the default lifetime, and so does a negative one, which also logs a warning. The default is `TINA4_TOKEN_EXPIRES_IN`, then the older `TINA4_TOKEN_LIMIT`, then 60 minutes; when both are set, `TINA4_TOKEN_EXPIRES_IN` wins. A setting that isn't a positive whole number gives 60 minutes with one warning. Every helper follows the rule, including `refresh_token`/`refreshToken` and Frond form tokens, and all four frameworks read both settings (ADR-0117; python#390, php#447, ruby#219, nodejs#261).

**A credential that fails is a 401.** A Bearer token that fails verification ends the request with 401, even when a session token or a live SSO session would have let it in. One exception keeps old forms working: a failed token in the body `formToken` field is skipped, and the session authenticates the request. `FreshToken` now hands back the token that was sent, with the expiry it arrived with, instead of re-signing it (ADR-0116).

**The API key opens secured routes, and attaches no user.** `Authorization: Bearer <TINA4_API_KEY>` passes the gate of every secured route in all four frameworks (Node.js and PHP answered 401). No user is attached, so a `role()`/`can()` route answers 403 to it, and the key is read from the Bearer header only. With `TINA4_CSRF` on, a write authenticated by the key isn't asked for a form token; a wrong key earns nothing (ADR-0115; python#387, php#444, ruby#215, nodejs#257).

**A guard outlives the public marker.** A route with a `role()`/`can()` guard that is also marked public (`@noauth()`, `->noAuth()`, `.no_auth`, `.noAuth()`) keeps its guard in either order: no token is a 401 and the wrong role is a 403. The route list and Swagger report it as needing a token. The `Bearer` scheme is read in any case, and a Bearer value with spaces around it no longer exempts a write from the form-token check.

**Sessions:**
- `TINA4_SESSION_TTL=0` means the session never expires, and its cookie lasts for the browser session. A negative, decimal or text value uses 3600 with one warning (ADR-0027).
- The cookie is re-sent on every response for a stored session, so it no longer lapses one TTL after the first visit. The expired cookie goes out only when the app calls `destroy()` (ADR-0087).
- A failed store read keeps the cookie's id, but nothing is written under it and no cookie is sent for the rest of that request (ADR-0021).
- Behind a TLS-terminating proxy, list it in `TINA4_TRUSTED_PROXIES` (or set `TINA4_SESSION_SECURE=true`). Only a listed proxy's forwarded headers count for the cookie's `Secure` flag, HSTS, the CORS same-origin check and the client address the rate limiter sees.
- Sign-in examples now call `regenerate()` on the session before storing the user, so the id the browser had before signing in doesn't open the signed-in session. Do the same in your own sign-in routes.
- A MongoDB session store with credentials logs in through the official driver only (pymongo, ext-mongodb with `mongodb/mongodb`, the `mongo` gem, the `mongodb` package). Without credentials the built-in client still needs nothing, and it now fails loudly on a refused command (ADR-0118).

**The rate limiter says what it does.** In Python, PHP and Ruby, setting `TINA4_RATE_LIMIT` switches the limiter on; Node.js keeps it on by default at 100 requests a minute. `false`, `0`, `no` or `off` switch it off. The policy is read once at startup, health and readiness probes are never counted, and the global limiter runs before routing and the auth gate, so failed sign-ins count. PHP keeps its counts in the shared cache or a locked file, so they outlive the request; Python, Ruby and Node.js still count per process (python#389, php#448, ruby#217, nodejs#259).

**SSO:**
- Introspection mode (the default) checks the ID token's `iss`, `aud`/`azp`, `exp`, `iat`, `sub` and `nonce`, as `jwks` mode does, and `iat` is required in both.
- `TINA4_SSO_CLOCK_SKEW` is at most 300 and `TINA4_SSO_JWKS_MAX_AGE` at most 86400, in plain digits; anything else fails configuration with an error naming the setting.
- An unreachable provider no longer stops the app: it logs one warning and serves, ordinary routes never contact the provider, and the SSO routes answer `503 SSO_PROVIDER_UNAVAILABLE`, trying again at most once a minute. A wrong discovery document still stops the start.
- `POST /auth/logout` is public and always ends the local session (ADR-0114; python#388, php#445, ruby#216, nodejs#258, python#394, php#452, ruby#223, nodejs#265).

**Requests and responses:**
- `request.path` is the path the router matches, decoded once with `%2F` and `%25` kept; the raw path (`raw_path`, `rawPath`) is the path as sent.
- When the auth gate refuses a request, the route's own after-hooks don't run, and the app-wide ones do.
- A status set with `status()` is kept by a body helper called without one.
- An `Api` client built without a base URL sends its Authorization header to the URL each call names.
- A cached response never outlives its own `max-age` (python#392, php#449, ruby#220, nodejs#262).

**Windows.** Port takeover matches the exact port, and the boot port probe binds the server's own host without listening, so a stale server is seen and a free port isn't refused. The full suite of every framework now runs on Windows against the shared lab services (python#395, php#450, ruby#221, nodejs#263).

**Behaviour that changed.** Check these before you upgrade:
- A `TINA4_RATE_LIMIT` or `TINA4_RATE_WINDOW` that isn't a positive whole number stops the start (PHP under PHP-FPM, Apache or `php -S` answers 500).
- If your app ever minted tokens with a lifetime of 0, those tokens never expire: rotate `TINA4_SECRET`.
- Behind a TLS proxy, set `TINA4_TRUSTED_PROXIES` or `TINA4_SESSION_SECURE=true`, or the session cookie loses its `Secure` flag.
- A MongoDB session store with credentials needs the official driver installed.
- Ruby: the API key no longer sets `request.user`; check `env["tina4.auth_api_key"]` instead.
- `TINA4_SESSION_TTL=0` means the session never expires, with a cookie that lasts for the browser session.

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.169 (2026-12-02) - A server that keeps serving, and a database URL that means what it says

This is a security release with three advisories fixed, and every framework moves to 3.13.169. Read the breaking changes first: two of them can stop an app that used to start.

**Breaking: a file that won't load stops the start.** Outside `TINA4_DEBUG`, a file in `src/` that fails to load now stops startup, and the error names the file. Under PHP-FPM, Apache or `php -S`, every request answers 500 instead. An import-time guard in that file used to be skipped quietly while `/health` answered 200, so the app served without it. Debug and dev reload still log the failure and carry on, so a typo never kills the dev server. `TINA4_STRICT_DISCOVER=false` restores the old behaviour (ADR-0112; python#349, php#404, ruby#207, nodejs#244).

**Breaking: a database URL's query string reaches the driver.** `?sslmode=require` used to be dropped in Python, PHP and Node.js, and the connection went over plain text. The query is now parsed once and handed to the driver, and an option the driver can't honour fails at connect instead of being ignored. That includes `?encrypt=true` on pymssql, pdo_dblib or Ruby, and `?sslmode=prefer` on Node.js. Node.js and Ruby no longer glue the query onto an MSSQL database name, and wherever a URL is shown, the value of a secret option such as `sslpassword` is masked (ADR-0113; python#346, php#403, ruby#201, nodejs#249, python#357, php#409, ruby#212, nodejs#251).

**Node.js: a WebSocket connection is released when the client leaves.** All three WebSocket paths kept a connection open, and counted, after the client closed its side without a close frame. Repeating that needed no login, and the server ran out of sockets. A half-closed connection is now released at once (GHSA-fmhv-22fq-j3p4, high; nodejs#246).

**PHP: the standalone WebSocket server reads an upgrade within a time limit.** `Tina4\WebSocket::start()` read a new connection's upgrade request in the loop that serves everyone else, with no limit of its own. One client that connected and sent nothing held every other client for about a minute, again and again. Each upgrade is now read as it arrives, within 10 seconds and 16 KiB. The built-in `tina4 serve` server wasn't affected (GHSA-4gr9-chq4-jjmm, high; php#407).

**Node.js: an error after a response has started no longer stops the server.** A route that threw after `res.stream()` had sent its first chunk made the error page call `writeHead()` a second time. Nothing caught that, and the whole process exited. The error is now logged and the response ended, and the server keeps serving. PHP no longer appends an error page to a body the handler had already flushed (GHSA-438h-c748-8274, medium; nodejs#250, php#408).

**Concurrent requests keep their own transactions.** With one shared connection, a request's write could commit or roll back another request's open transaction. Node.js and Ruby now lend the connection to one request at a time, and in PHP a forked process never touches a connection it inherited. Python and Ruby leave an inherited connection alone after a fork too, so gunicorn `--preload` and Puma's `preload_app!` are safe. Node.js and Ruby now default to a pool of 10, as ADR-0074 decided and Python already did. A busy pool waits up to `TINA4_DB_POOL_TIMEOUT` (30 seconds) before it fails, and PHP keeps one connection per process (ADR-0074; nodejs#231 via nodejs#247, php#399, ruby#203, ruby#210, python#347, python#355).

**A reconnect replays the session.** After a dropped PostgreSQL connection, the connect hooks run again on the new session, so a `SET` or `set_config` survives (`addConnectHook`, `add_connect_hook`). A statement inside a transaction started with a raw `BEGIN` is never re-run alone, which committed half a transaction in PHP, Ruby and Node.js. `TINA4_DB_RECONNECT_RETRY=false` turns the retry off for apps that keep per-request session state (ADR-0110; python#349, php#404, ruby#207, nodejs#244).

**Sign in with Microsoft Entra ID.** `TINA4_SSO_VERIFY=jwks` checks the ID token's signature against the provider's published keys (its JSON Web Key Set, or JWKS) in all four frameworks:
- Only RS256 and ES256 are accepted.
- `iss`, `aud`, `azp`, `exp`, `nbf` and the nonce are checked strictly, within `TINA4_SSO_CLOCK_SKEW` (default 60 seconds).
- The keys are cached and fetched again after `TINA4_SSO_JWKS_MAX_AGE` (default an hour).

Entra ID has no introspection endpoint, so this is what makes it work (ADR-0114; nodejs#230 via nodejs#242, python#348, php#401, ruby#205).

**WebSocket limits in all four.** `TINA4_WS_MAX_FRAME_SIZE` (1 MiB) refuses an oversized frame on its header, and `TINA4_WS_MAX_CONNECTIONS` (10000) answers 503 to the next upgrade once a server holds that many. Ruby and Node.js gain the frame limit, PHP, Ruby and Node.js gain the connection limit, and Python applies it on its built-in server too (ruby#200, nodejs#239, python#352, python#353, php#405, ruby#208).

**Smaller fixes:**
- **Route arguments:** a path segment named `request`, `req`, `response` or `res` no longer replaces the handler's own argument (php#398, ruby#202, python#345, nodejs#240).
- **Binary data:** Node.js `res.stream()` sends binary chunks byte for byte. A buffered `Api` body that isn't valid UTF-8 comes back as bytes (Python) or a `Buffer` (Node.js) instead of garbled text (ADR-0109; nodejs#240, python#345).
- **Python middleware:** a blocking hook runs in a worker thread and stalls only its own request, and an `async def` hook now actually runs (python#349).
- **Node.js database:** migrations on PostgreSQL use PostgreSQL's table definition through the bundled adapter (nodejs#249), and AutoCRUD POST works on MySQL and SQL Server (nodejs#252).
- **Generators:** `generate route reports/sales` works, other generators refuse a nested name before writing anything, and a generate that fails part-way removes what it wrote (nodejs#248, python#350, php#402, ruby#206).
- **npx:** `npx tina4nodejs` runs again through npm's bin link (nodejs#237, thanks to M1gael).
- **Docker images:** PHP runs on `php:8.6.0-nts-alpine3.23` (the non-thread-safe build, with mbstring), Ruby on `ruby:4.0.10-alpine3.23`, and Node.js is pinned to `node:24-alpine3.23` (php#400, ruby#204, nodejs#245).

**Behaviour that changed.** Check these before you upgrade:
- A `src/` file that fails to load stops a production start (`TINA4_STRICT_DISCOVER=false` to opt out).
- A database URL option the driver can't honour fails at connect.
- Node.js and Ruby open up to 10 connections by default; set `TINA4_DB_POOL=0` for one.
- In Python, a lone handler argument named `request` now gets the request, and an `async def` middleware hook that returns `False` now denies the request.
- Python and Node.js `Api` bodies that aren't valid UTF-8 are bytes, not text.
- An app that sends WebSocket frames over 1 MiB must raise `TINA4_WS_MAX_FRAME_SIZE`.

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.168 (2026-12-01) - PHP only: one request can't stop `tina4 serve`

**PHP only.** This is a security release with two advisories fixed. Both faults sit in the socket server behind `tina4 serve` and the official `tina4stack/tina4-php` Docker image, so rebuild any image based on it. PHP-FPM, Apache and `php -S` weren't affected. Python, Ruby and Node.js stay at v3.13.167.

**A bad request no longer stops the server.** The socket server parses each request in its own process before it hands it off. If parsing threw, the exception unwound out of the accept loop and ended the server for every client. Each connection now has its own safety net: the failure is logged without the request body, that connection gets a 500 and is closed, and the server keeps serving. In a forked request child, only that child ends (GHSA-q36h-qvr9-vgj4, high; php#392).

**Too many fields follows php.ini, as under PHP-FPM.** A query string or form body with more fields than `max_input_vars` keeps the first `max_input_vars` fields, logs PHP's "Input variables exceeded" warning through `Tina4\Log`, and the request runs. To accept more fields, raise `max_input_vars` in php.ini (php#395).

**A NUL byte parses as `%00`.** A raw NUL byte in a query string or form body now parses like `%00` on every PHP version. PHP 8.6 makes `parse_str()` throw on one, and PHP 8.2 to 8.5 silently dropped everything after it. The dev-admin file endpoints refuse a path holding a NUL byte. Before, PHP 8.2 to 8.5 trimmed a trailing NUL and the endpoint acted on the file it named (php#392).

**One WebSocket frame can't hang the server.** `WebSocket::decodeFrame()` read a frame's 64-bit length as signed and had no size limit. A frame that declares a length RFC 6455 forbids, or one past `TINA4_WS_MAX_FRAME_SIZE`, is refused before the server waits for its payload, and that connection is closed with a warning in the log. The default is 1 MiB, the same setting and default as Python (GHSA-xwww-f5w8-v9g9, high; php#397).

**PHP 8.5 and 8.6.** No deprecated calls are left on the framework's own paths. Response headers are read with `http_get_last_response_headers()` on PHP 8.4 and later, `curl_close()` is gone, and the AMQP frame-end check no longer calls `ord()` on an empty string. CI runs the suite on PHP 8.2, 8.5 and 8.6, the last in both its non-thread-safe and thread-safe builds, and a deprecation on any of them fails the build. From PHP 8.6 the official `php:8.6-cli` image is the thread-safe build. `tina4 serve` forks a process per request and doesn't need it, and the non-thread-safe build is `php:8.6-nts` (php#392).

**The `Api` and `AI` clients refuse a malformed chunk size.** A chunked response whose chunk size isn't 1 to 15 hex digits is refused with `ApiStreamError` or `AIHTTPError`, instead of being read as the end of the body or failing with a `TypeError` (php#392).

**The demo app in the Docker image works again.** `/` and the shop pages answered 500, `/admin` answered 500 instead of redirecting to `/login`, and an unknown product answered 500 instead of 404. The image's CI gate now checks those pages answer, not just `/health` (php#393).

**Behaviour that changed.** An app that sends WebSocket frames over 1 MiB must raise `TINA4_WS_MAX_FRAME_SIZE`.

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.167 (2026-11-30) - Each request keeps its own state, and an escaped path meets the same gate

This is a security release. Seven advisories are fixed, and every fix is in each framework that had the fault. Upgrade all four.

**PHP: the built-in server builds each request from that request's own bytes.** Under `tina4 serve` and `Tina4\Server`, `Request` was built before `$_SERVER` was refreshed. So a request with no query string took the previous request's `$request->queryString` and `$request->url`, and those could carry another user's token. The response cache keys on that URL, so the stale value could also be cached. WebSocket upgrades and messages never refreshed the superglobals, which meant a socket handler reading `$_COOKIE` or `$_SERVER` saw the last HTTP request's values. For JSON and form bodies, `$request->rawBody` was always empty, so a webhook signature couldn't be checked. PHP-FPM, Apache and `php -S` weren't affected (GHSA-cg87-jj4v-7xj7, high; php#382).

**PHP: cookie names are matched literally.** The built-in server percent-decoded cookie names and let the last pair win. A cookie the browser knows as `%5F%5FHost-session` reached the app as `$_COOKIE['__Host-session']`, which defeats the `__Host-` and `__Secure-` guarantees. Names are never decoded now, the first of two cookies with the same name wins, `$_COOKIE` and `$request->cookies` share one parser, and the session lookup no longer falls back to `$_COOKIE`. `Response` no longer encodes cookie names either (GHSA-6j8p-j4p3-f8wh, medium; php#382).

**PHP: a middleware that can't be found answers 500.** A route or global middleware that couldn't be found or called was skipped, and the request went through unguarded. It now fails closed. Before you upgrade, check your log for `Middleware not found` warnings: a misspelt middleware name will now stop every request on that route (GHSA-fm6f-3pqq-h36h, medium; php#382).

**One route-matching rule in all four frameworks.** A route matches the path with every escape decoded except `%2F` and `%25`, and each parameter is decoded exactly once. Every gate that classifies a request uses that same decoded path:

- `/f/a%2Fb` no longer reaches a two-segment route, `/admin%0A` no longer matches `/admin`, and `+` stays `+`.
- PHP refuses `%00`. Every `/__dev` gate reads the path through `DevAdmin::gatePath()`, so an escaped spelling such as `/__d%65v` is refused exactly like `/__dev` (php#382, php#389).
- Python matches on the raw path (ASGI `raw_path`, exposed as `request.raw_path`). Parameters that arrived still encoded on the built-in dev server are decoded now (python#339).
- Ruby and Node.js decode the same way whichever server runs the app. A route with a non-ASCII or space segment is reachable (`/caf%C3%A9` reaches `/café`; Ruby's built-in server answered it with a 500), and a malformed escape in a parameter no longer answers 500. Node.js's `/__dev` gate and Ruby's `/__dev_reload` gate test the decoded path (ruby#197, nodejs#219).
- Ruby and Node.js look up static files by their decoded name, with the traversal and dotfile checks on the decoded form. In Node.js, `%2e`, `%2F`, `%5C` and `sw%61gger` are refused exactly like their literal forms, and a file named `my file.pdf` is served at `/my%20file.pdf` instead of answering 404 (ruby#197, nodejs#221).

(GHSA-7vj6-vpp6-r82q, low, for PHP and Python.)

**The `Api` client stays on the request you asked for.**

- **Headers.** A header value holding CR, LF or NUL, or a header name or method that isn't a token under RFC 9110, is refused in PHP and Ruby. In Ruby a CR or LF in a header name injected extra request headers, because Net::HTTP only checks values. A refused request returns the normal error result, sends nothing and never echoes the value (GHSA-wjrr-pmm8-x4h8, medium; php#383, ruby#194). Node.js always refused these, and now returns its normal error result instead of a rejected promise (nodejs#218).
- **Redirects.** No framework follows a redirect from https to http now, and PHP, Ruby and Node.js won't follow a 307 or 308 that would carry a request body to another origin: the 3xx is returned to the caller. In PHP, every 301, 302 or 303 on a method other than GET or HEAD becomes a GET with no body, as it already did in Ruby and Node.js. Node.js's `download()` writes only a 2xx body (GHSA-9pmj-4fhx-wh27, low; python#339, php#383, ruby#194, nodejs#218).
- **Errors.** In PHP a connection error names only `scheme://host[:port]`, never the URL's password or query string (GHSA-v3mv-7jrj-6v3r, low; php#383).

**Cross-Site Request Forgery (CSRF) form tokens fail closed on the session.** A form token bound to a session is refused when the request's session can't be found or is a different one. An unbound token is refused on any request that has a session. Both used to pass. In PHP, `form_token()` bound the token to PHP's native session, which doesn't exist under `Tina4\Server`, so most tokens were unbound. It binds to the request's Tina4 session now, and `ResponseCache` no longer stores a page that starts a new session. Forms rendered with `form_token()` during a request work as before. **Upgrade:** in PHP, a form rendered before the upgrade is refused once, until the page is reloaded. Code that posts a hand-made form token must render the form in the request instead (in Ruby, the token can carry the session's id) (python#340, php#384, ruby#196, nodejs#220).

**`/health` reports `version` only in debug.** The health endpoint (`/health`, `/__health`, `TINA4_HEALTH_PATH`) answers `{"status", "uptime", "framework"}` in production and adds `version` only with `TINA4_DEBUG=true`, as Python already did. If you need the version, read it from the framework: `\Tina4\App::$VERSION`, `Tina4::VERSION`, or `TINA4_VERSION` from `@tina4/core`. In Ruby and Node.js, `GET /__frond/live/{name}` answers an unknown name with a plain-text 404 instead of echoing the name back as HTML (ADR-0078; python#342, php#386, ruby#198, nodejs#223).

**PHP: `Tina4\App` keeps the app's own error handler.** If the application installed an error handler before `Tina4\App` started, Tina4 used to replace it. Now that handler sees each error first, and a warning it handles (by returning `true`) no longer becomes a 500 (php#387).

**The `Api` client respects the Content-Type you set.** An explicit content type wins. If there isn't one, a Content-Type configured on the client applies, and only then `application/json`. The default used to overwrite a configured header. In PHP, a header configured in another case, such as `content-type` or `authorization`, replaces the framework's own instead of going out as a second line. In Node.js, the headers handed to a custom `transport` hold one key per header name (python#341, php#385, ruby#195, nodejs#222).

**PHP: graceful shutdown waits for requests in flight.** In fork-per-request mode, the Linux and macOS default, SIGTERM used to exit at once and leave each request running in an orphaned child, and Ctrl+C killed them mid-response. The server now waits for its request children for up to `TINA4_SHUTDOWN_TIMEOUT` (30 seconds by default), kills any still running, and exits 0. Pool mode (`TINA4_SERVE_WORKERS` above 1) drains the same way. A worker finishes the request it's serving, a connection that arrives during the drain is refused instead of accepted and reset, and a worker still running at the deadline is killed (ADR-0017; php#388, php#390).

**Node.js: an idle keep-alive connection closes after `TINA4_REQUEST_TIMEOUT`.** node:http's own five-second default closed it whatever the setting said. It now follows the setting, as in Python, PHP and Ruby, and `0` leaves idle connections open (ADR-0068; nodejs#224).

**Behaviour that changed.** Check these before you upgrade:

- PHP under PHP-FPM decodes route parameters once, as `tina4 serve` already did. Under `tina4 serve`, `$request->path` is the raw path, as under PHP-FPM.
- Under Ruby's built-in server, `request.path` and `PATH_INFO` are the raw path, as they already were under Puma.
- In PHP, the protected `Api::attempt()` takes `?string $contentType = null`. A subclass that overrides it with a `string` default must update its signature.

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.166 (2026-11-26) - A route's role check covers every method, and a URL never prints its password

**A modifier on `any()` reaches every method (PHP, Node.js).** `any()` registers one route per HTTP method, but the call handed back a reference to a single route: GET in PHP, HEAD in Node.js. So `Router::any('/admin', $h)->role('admin')` refused a user token on GET and answered 200 on POST, PUT, PATCH and DELETE, and in Node.js an "admin only" `any()` route answered GET to anonymous callers and every method to any valid token. The modifier now applies to every route the call registered. In PHP that is `role()`, `can()`, `secure()`, `noAuth()`, `noCsrf()`, `cache()`, `noCache()` and `swagger()`. In Node.js it is `secure()`, `role()`, `can()`, `noAuth()`, `noCsrf()`, `cache()` and `middleware()`, through `RouteGroup.any`, static `Router.any`, top-level `any()` and `Router.add("ANY")`. `any()->noAuth()` and `any()->noCsrf()` now open all five methods, as written (in Node.js, CSRF still applies to the write methods). In Node.js a plain OPTIONS request to a secured `any()` route answers 401 or 403 (a CORS preflight still answers 204), and `any().middleware()` runs for every method. An app that relied on a modifier reaching only one method must check its `any()` routes (GHSA-v2m3-jwg5-vv65 for PHP, reported with a patch by Michael Smit, and GHSA-f82h-25x5-fq7g for Node.js, reported with a patch by Michael Smit, both high; php#379, nodejs#215).

**A bare `any()` route keeps writes secure by default (Python, Ruby).** `Router.any`, `@any_method` and the group `any()` registered one ANY route that was public for every method, so an anonymous POST, PUT, PATCH or DELETE reached it where `Router.post` on the same path answers 401. Reads stay public. Writes need a token unless the route says `.no_auth()` (`@noauth()` in Python). An app that relied on anonymous writes to a bare `any()` route must add it (python#333, ruby#191; ADR-0019).

**A database URL never prints its password.** A password containing `/ ? # @ %` or a space, a URL with one slash or no colon after the scheme, a URL with no host, or a non-numeric port printed the password, or part of it, in startup logs, connection errors and exception messages. One rule now finds the password (the userinfo ends at the last `@`), and one parser per framework replaces the ad hoc parsing at every call site. A malformed URL is refused with a message that does not repeat it, and the parser's own error, which quotes the input, is no longer kept as the cause. Database adapters, caches, queues, sessions, Graph, the websocket backplanes, MQTT and AMQP all use them. Some details differ by framework:

- All four: an unencoded `@` in a path or query is refused (encode it as `%40`).
- Python: a URL written as `scheme:/` or `scheme//` is refused. AMQP credentials are percent-decoded, a RabbitMQ `TINA4_QUEUE_URL` needs its `amqp://` scheme (a bare `host:port` was accepted before), and userinfo in a Kafka URL is dropped, because Kafka credentials come from the SASL settings.
- PHP: AMQP splits at the first `@`, and the MySQL and MSSQL errors and the connect-timeout message no longer print the raw host string or the ODBC connection string. A dumped or JSON-serialised `GraphUrl` hides its password.
- Ruby: drivers are handed the userinfo percent-encoded, a driver message that quotes part of the URL is scrubbed, and the dev MCP `env_list` is covered. A value without `scheme://`, or a sqlite URL with a user and password, is refused. A PostgreSQL password containing `/`, `@`, `%` or a space can connect now; it could not before, even percent-encoded.
- Node.js: a URL written as `scheme:/` or `scheme//` is refused. mssql and firebird no longer split at the first `@`, and the Mongo driver, DocStore, MQTT, RabbitMQ, the boot log and dev-admin are covered. Dev-admin used to return the raw URL; it now treats the redacted form as "unchanged" on save. A logged or JSON-stringified `GraphUrl` hides its password.

(GHSA-h2mr-m3v3-cq8c, low, in all four frameworks, reported by Michael Smit; python#334, php#380, ruby#192, nodejs#216.)

**sqlite3 2.10.2 (Ruby).** sqlite3-ruby 2.10.1 and earlier truncated a SQL string or bound value of 4 GiB or more (CVE-2026-128084). The lockfile moves to 2.10.2, and `tina4ruby init` writes `gem "sqlite3", ">= 2.10.2"` (ruby#189).

**A failing seed file fails loud.** `seed_dir` and `seedDir` used to swallow a failing file and carry on, and in PHP they reported seeds they never ran. Each now stops at the failing file, logs it, and raises `SeedError` (`Tina4\SeedError` in PHP, `Tina4::SeedError` in Ruby) naming the file, the files that ran before it and the cause. Each calls the shape `generate seeder` writes: a Python module's `run(db)`, the closure a PHP seed file returns, a Node.js module's named `run()` export. They return the files they ran, in order, and skip files that start with `_`. The `seed` command of each framework runs through it and exits 1 on a failure. PHP used to die with exit 255, and in Ruby the command never ran a seed file at all, because it died with `NoMethodError`. Node.js picks up `.js` seeds as well, and Ruby's dev-admin run-seeds uses the same runner (python#331, php#375, php#376, ruby#186, ruby#188, nodejs#214; ADR-0108).

**Windows.** Several faults that only Windows showed are fixed in the frameworks that had them:

- **Graceful shutdown.** The built-in server drains and exits on Ctrl+C, Ctrl+Break and a service stop. Python had no handler, so the process was killed mid-request, and `stop()` now drains instead of terminating. PHP has no `pcntl` on Windows and now uses a console control handler. Node.js had no `SIGBREAK` listener, so Ctrl+Break and the `CTRL_BREAK_EVENT` a console or service manager sends now drain the server and exit 0 (python#332, php#374, nodejs#213).
- **Python.** CLI and log output is UTF-8 on a pipe or redirect (the locale codepage raised `UnicodeEncodeError` on the CLI's status marks). A `tina4.cmd` client receives its arguments intact (cmd.exe expanded `%VAR%`, dropped `^` and ran the part after `|`), and dev-admin finds `npm`, `composer`, `bundle` and `gem`. Startup migrations take a real file lock (`msvcrt`), so concurrent workers no longer each apply every migration. Every JSON and text file the framework reads or writes is UTF-8 on every platform. The Python test suite passes on Windows (python#332).
- **Ruby.** `Auth.setup` can write the RSA key pair, the generated development `TINA4_SECRET` reaches `.env.local`, and dev-admin can edit `.env` and show a project file. Ruby on Windows rejects `File::NONBLOCK`, which each of those opens passed. `tina4ruby doctor`, `setup` and `deploy` pass their arguments intact to a `tina4.cmd` client (ruby#187, ruby#190).

**Python: dev-admin reports the server's own peak memory.** Without psutil it read `ru_maxrss`, which Linux starts at the parent's size at fork, so a server started by a large process reported that process's size as its peak. It now reads `VmHWM` (python#334).

The accompanying CLI 3.8.116 gives each skills download its own limit (it fails after 30 seconds with no data) and downloads six files at a time. The whole install used to stop 60 seconds after it started, so `tina4 update` and `tina4 skills` failed on a slow connection. `tina4 init ruby` writes `gem "sqlite3", ">= 2.10.2"`.

## v3.13.165 (2026-11-22) - Tina4 on Windows, and a slow host keeps its port

**`tina4nodejs serve` starts on a slow host.** The 3.13.164 notes named this as a known issue. Before binding, Node checked the port by starting a short-lived `node` process with a one-second limit, and it treated any failure as "in use". Where starting `node` takes longer than that (arm64 under emulation, a small board, a CPU-throttled container), the check timed out, and outside dev mode the server refused to start on a free port. Only a real "address in use" counts as held now. When the check cannot tell, the server binds and reports whatever error the bind gives. Python, PHP and Ruby check with an in-process bind, so they never had this fault (nodejs#209).

**Windows: fixes in all four frameworks.** A full run of the Node test suite on Windows found framework bugs that Linux CI could not see, and each fix went into every framework that shared the bug:

- **Broken-import markers.** When a route file fails to import, the framework writes a marker under `data/.broken/` so `/health` can report it. On Windows the marker's name kept the drive letter's colon, `C:`. NTFS treats that colon as the start of an alternate data stream, so the marker never appeared in the directory and the failure never reached `/health`. All four frameworks drop the colon now (python#328, php#372, ruby#183, nodejs#211).
- **Database session handlers.** A handler that opened its own connection had no way to release it: PHP's `close()` did nothing, and Ruby and Node had no `close()`. The connection, and SQLite's `-wal` and `-shm` files with it, stayed open until the process ended. `close()` now releases a connection the handler opened itself and never closes one you passed in. It is safe to call twice, and the next use reopens the connection (php#372, ruby#183, nodejs#211).
- **Project index paths.** The project index used `\` in its keys on Windows. Python and Node now always use `/`, as PHP does (python#328, nodejs#211).
- **Node: loading from file paths.** Node loaded templates, routes, models and seed files through a `file://` URL it built by hand. That broke on a Windows drive letter, and on any platform when a path held `#`, `?` or `%`. Seed files failed without an error, so seeds never ran. Node now converts paths to URLs with the standard library (nodejs#211).
- **Node: `npm`, `npx` and `tina4.cmd`.** On Windows these are batch files, and since Node's 2024 security change (CVE-2024-27980) a batch file will not start without a shell. So `tina4nodejs lint`, delegated CLI commands, dev-admin install and generate, and the MCP syntax check all failed. The syntax check went further: it read the failure as "tsc is missing" and skipped without saying so. Batch files now run through `cmd.exe` with every argument quoted and escaped. An argument such as `a&calc` arrives as text and never runs as a command (nodejs#211).
- **Node: cluster scheduling.** Production cluster mode sets round-robin scheduling before it starts its workers. On Windows, Node's default leaves the choice to the operating system, which can send every request to one worker. Setting `NODE_CLUSTER_SCHED_POLICY` still overrides it (nodejs#211).

**Migration commands that do what they say.** `tina4python migrate:create add things` now writes `<timestamp>_add_things.sql`. Before, it wrote `<timestamp>_add things.sql`, with the description as typed, spaces included. `create_migration()`, the MCP tool and the other three frameworks already turned the description into a safe filename, and the CLI now does the same. A description with no letter or digit is refused (python#329). After `tina4ruby generate migration`, the suggested next steps say `migrate:status` and `migrate:rollback`. They said `migrate status` and `migrate rollback`, which quietly ran a plain `migrate` instead (ruby#184).

**AI skills report when they are out of date.** The four tina4-developer skills changed in 3.13.164, but their version field still said 3.13.147, so an older install compared itself with the server and decided it was current. The field now says 3.13.165, and an install from 3.13.164 or earlier reports that it needs an update.

**The Node test suite runs on Windows.** Tests that assumed Linux paths, process groups or shell scripts now use portable equivalents. On Windows, the suite went from 104 failing files to 24, and each of those 24 needs a service, such as a database or a message broker, that wasn't running on the test machine. `npm ci` now works on Windows too (nodejs#210, nodejs#211).

Every fix is held down by a real, no-mock test, each one seen to fail without the fix.

## v3.13.164 (2026-11-17) - A template global reaches every page, and a free port stays quiet

**A global you register reaches the page `render` produces.** Register a template global, filter or test on the class - `Frond.add_global` in Python, `\Tina4\Frond::addGlobal` in PHP, `Tina4.template_global` in Ruby, `Frond.addGlobal` in Node - and it now reaches every page the response renders, whether you register it before the first render or after. Before, the response engine took a copy once, so a later registration never arrived, and in Ruby and Node even the auto-wired `t()` rendered empty. `t()` also takes a params map now, `{{ t('welcome', {'name': n}) }}`, where Python and Ruby raised on it. A registration on one engine instance still stays on that engine (python#324, python#326, php#368, php#370, ruby#179, ruby#181, nodejs#204, nodejs#207; ADR-0106, ADR-0107).

**`serve` says a port is in use only when something holds it.** With debug off, or with takeover opted out, every start printed "Port N is in use; takeover is disabled outside dev mode" for a port nothing held, so a production operator was told a free port was taken. The check now tries the bind first: a free port says nothing, and a held port is still refused with the same message (python#318, php#362, ruby#173, nodejs#198).

**The PHP worker pool keeps its size.** `runWorkerPool()` replaced a worker for every child it reaped, including orphans re-parented to it - PID 1 in a container is everyone's parent - so a pool of 8 grew to 15 in a day. Only the pool's own workers are replaced now; other children are still reaped (php#360, closes php#358). A SIGTERM that lands while the accept loop builds its read set also exits 0 now, not 255 (php#364).

**The dev dashboard reports the memory the process is using.** Each framework had its own way of getting it wrong: Python showed its peak as current, PHP showed its allocator heap (about 30 MB low), Node showed the V8 heap without Buffers, and Ruby sent no figure at all, so its dashboard said "Memory: ?". All four report current resident memory now, and PHP's `memory_source` says where its figure came from (python#320, php#363, ruby#175, nodejs#197).

**An unreachable database says so.** A configured database that refused the connection was reported as "no database configured" (Python, Node) or "ORM not available" (Node), and Ruby logged "Database connected" after a failed connect. Each now says the configured database could not be reached, and Python and Node give the error (python#319, nodejs#199, ruby#172, ruby#174).

**Security (Python).** The optional extras no longer admit releases with published advisories (`cryptography>=50.0.0`, `mysql-connector-python>=9.1.0`, `pymongo>=4.18.3`; the locked versions were never affected), and dnspython moves to 2.9.2 for GHSA-vvf4-9x63-8xvv. A new dependency-audit workflow checks every `uv.lock` pin against the advisory database; it found the dnspython advisory on its first run (python#314, python#317).

**AI skills.** The skills were audited against the code, and more than 70 contradictions were fixed. Every app-building skill now forbids patching the framework to get past a bug; the agent reports it instead. `tina4-maintainer` loads a short floor and pulls in its references on demand. `tina4-test-plan` joins the installers, and both install scripts now target Hermes Agent and DeepSeek Deep Code as well as Claude, Codex and Cursor. Each repo's `llms.txt` follows the llmstxt.org specification, with a CI check that keeps it that way.

**Known issue (Node.js).** On a host where starting `node` takes more than a second - arm64 under emulation, a small board, a CPU-throttled container - `tina4nodejs serve` can report a free port as in use and refuse to start outside dev mode. The check that decides this spawns a short-lived `node` process and treats a timeout as "in use". The 3.13.163 release has the same fault. The fix, which treats only a real "address in use" as held, ships in the next release.

Every fix is held down by a real, no-mock test.

## v3.13.163 (2026-11-13) - The consumer reads past a tombstone, and an async test answers for itself

**A Kafka tombstone no longer stops the consumer short.** 3.13.162 stopped a tombstone crashing the Python and Ruby consumers, but it still answered one with "nothing", and that cost every framework the records behind it. A single-pass drain read the tombstone as an empty queue and went home, and the built-in clients in PHP, Node and Python never got past it at all - every pop re-read the same offset, with no error to say why. The consumer now steps over a tombstone and keeps reading, still bounded by its one-second deadline, and it stops rather than spins if the offset won't move. Acknowledging the next real record commits past the tombstones it skipped, so a restart walks straight past them too (python#309, php#357, ruby#169, nodejs#194).

**An async test is judged by what it returns.** The inline test runner used to judge the coroutine or Promise an `async` test handed back, not the value inside it, so `expect_true` always passed and a failing async test showed green. Python now awaits the test and gives each one a timeout (python#307), and Node adds `runAllAsync()`, which the `tina4nodejs test` command uses (nodejs#191).

**An async MCP resource or tool returns its value.** A Model Context Protocol (MCP) resource with an `async` handler read back as `{}` in Node and as the text of a coroutine object in Python, where tools had the same fault. Both now await the handler, and one that raises becomes a JSON-RPC error (nodejs#193, python#311).

**Three smaller Python fixes.** A Cross-Origin Resource Sharing (CORS) policy set only in `.env` is now applied instead of quietly ignored (python#305), the dev dashboard reports memory in megabytes rather than a figure 1,024 times too small (python#306), and the route example in the AI context files passes a dict to `response()` instead of a set that raised `TypeError` (python#302).

Every fix is held down by a real, no-mock test, the Kafka ones against a live broker producing real tombstones.

## v3.13.162 (2026-11-10) - A Kafka delete marker no longer takes the consumer down

**A tombstone no longer kills the consumer.** A tombstone is a Kafka record with no value - the marker Debezium writes after a row is deleted, and the one a compacted topic uses to forget a key. When the Python consumer met one on the confluent-kafka client, it tried to decode a value that wasn't there, and the `AttributeError` escaped `consume()` and took the consumer thread with it. The tombstone sat at the committed offset, so every restart walked straight back into it and died again (#303). Ruby's rdkafka consumer fell over the same record with a `TypeError` that slipped past its rescue (#167). Both now step around the empty record, and a long-running worker carries on to the records behind it.

**What 3.13.162 doesn't fix yet.** A tombstone still stops a consumer short in all four frameworks. A single-pass drain (`consume` with a poll interval of 0) reads it as an empty queue and goes home, and the built-in Kafka clients in PHP, Node and Python (the one used when confluent-kafka isn't installed) stall on it for good: every pop re-reads the same offset, nothing behind it is delivered, and no error says why. PHP and Node never crashed on a tombstone, so their 3.13.162 is a version bump that keeps the four on one line. The fix that reads past a tombstone in all four is lined up for the next release.

Both crash fixes are held down by a real, no-mock test against a live broker producing real tombstones.

## v3.13.161 (2026-11-09) - The test client reads your .env, and a header answers to any case

**A test that never boots the app still finds your secret.** `TestClient` sends a request through the real front controller, but it never ran the one line that loads `.env`, so a test that skipped booting the app met an unset `TINA4_SECRET` and a token-signing route fell over - with the error pointing at `.env`, which was fine all along. The client now loads `.env` the way the app does, first-wins: a value you set in the real environment still wins, and `.env.local` then `.env` fill in the rest (#296).

**A redirect header answers whether you ask in capitals or not.** The single-value `headers` view keeps its names in lower case, so a lookup by the header's usual name came back empty, even though the case-insensitive list accessor beside it found the very same header. HTTP header names don't care about case, and now neither does the lookup: ask by any spelling and the header replies, while the view keeps its lower-case keys and its last-value shape for every reader that already leaned on it (#300).

Both fixes land in Python, PHP, Ruby and Node, each held down by a real, no-mock test proven by mutation.

## v3.13.160 (2026-11-07) - The error page shows up even when you're turned away

**A browser turned away at the door gets the page, not the raw JSON.** Post a form to a protected route after your session has quietly expired, and the gate used to answer a bare `401 {"error": "Unauthorized"}`, whatever the browser asked for - a wall of JSON where the sign-in page belongs. The gate now reads what the caller will take: a browser gets `errors/401.twig`, the page it was always meant to see, and an Application Programming Interface (API) client gets the `{error, code, message, status, request_id}` envelope every other framework error already speaks. A role-guarded route that refuses an authenticated user answers its `errors/403.twig` the same way (#342).

**A middleware that throws owns up on the page, not in a JSON blob.** When a `before` or `after` hook raised, the worker caught it, logged it and handed back a bare `500 {"error": "Internal Server Error"}` - again, to whoever happened to be asking. It now renders `errors/500.twig` for a browser and the envelope for an API client, and the exception itself still never leaves the log for the body to carry.

Every framework answer - 401, 403, 404, 405 and 500 - now negotiates on the same `Accept`, so the four frameworks reply alike to the same request. Every change is held down by a real, no-mock test proven by mutation.

## v3.13.159 (2026-11-06) - The handler you wrote is the handler that runs, and a half-finished migration waits its turn

**Doing the work the generator asked for no longer turns the suite red.** `generate route` - and service, queue, websocket, listener - wrote a test that asserted the scaffolded handler still threw `RuntimeException`. Fill the handler in correctly and that test failed: the one test that punished you for finishing. The generated test now asserts the route is wired and callable, and it stays green whether the stub still throws or you have implemented it (#270).

**An unfinished migration waits instead of recording itself as done.** `migrate:create` leaves a `tina4:edit` placeholder where your SQL goes. If the app started before you filled it in, `tina4php migrate` applied the empty file, recorded it as passed, and then ignored the real SQL you wrote next - the column never appeared and nothing said why. The runner now keeps a migration pending while it still carries a `tina4:edit` marker and has no statement to run; a scaffolded `CREATE TABLE`, which is real SQL from the start, still applies (#288). And `migrate:create create_open_tickets_view` scaffolds a `CREATE VIEW` to fill in, not a runnable `CREATE TABLE` that built the wrong object behind your back (#297).

Every change is held down by a real, no-mock test proven by mutation.

## v3.13.158 (2026-11-05) - The bearer token stays home, the dev socket asks who is really calling, and the logs keep their secrets

**The front-end helper no longer hands your token to another site.** `frond.js` used to attach the signed-in `Authorization: Bearer` to every request it made, read a replacement token back from any reply, and copy the token into a form's hidden `formToken` field - so a page that called out to another origin, on purpose or not, handed that origin the user's identity token, and a cooperating site could even swap the token out from under the app. Now the managed token rides along only when the request is going to the page's own origin, a `FreshToken` is accepted only from the page's own origin, and `form.collect()` sends the `formToken` field exactly as the server rendered it. A call that really does mean to authenticate elsewhere passes its own `Authorization` header (GHSA-q2gc-fpw5-3v3c).

**The dev-reload socket checks the caller, not just the name it claims.** With debug on and the server bound past loopback, a machine on the network could open the `/__dev_reload` WebSocket by sending `Host: localhost` and then watch the path of every file you edited, even though that same machine was refused at every `/__dev` HTTP endpoint. The socket now applies the same raw-peer check the HTTP gate does, so a remote caller is turned away before the upgrade; the `TINA4_DEV_ALLOWED_PEERS` opt-in still lets a listed address in. Reported and fixed across all four frameworks.

**The request log keeps query-string secrets out.** The built-in request logger wrote the full URL, so an OAuth (Open Authorization) code, a password-reset token or an API key passed as a query parameter landed in the log. It now records the path alone (Python and Node; PHP and Ruby already did).

**A credential never rides a stack trace or a mistyped URL into a log.** PHP marks every database, MQTT, Messenger and Graph credential `#[\SensitiveParameter]`, so a failed connection's stack trace shows `Object(SensitiveParameterValue)` where the password used to sit; Ruby stops a scheme-less `TINA4_DATABASE_URL` (a one-character typo that drops the `:`) from logging its password in clear. Ruby's dev file-save also follows a dangling symlink to where a write would really land before it checks the project boundary, so a planted link can no longer write outside the project.

**A raw TCP service you can actually write to.** Feature 142 adds a user-facing TCP listener that runs in-process, in the same loop the HTTP server already turns, with `on_connect` / `on_data` / `on_close` callbacks and a small registry so the server can push back to a connected device - the shape a GPS or GPRS tracker gateway needs (ADR-0102). A slow reader that cannot keep up is dropped once its unsent write backlog passes `TINA4_TCP_MAX_BACKLOG` bytes (default 1 MiB, `0` for unbounded), so one stuck client never holds the loop.

**Kafka remembers where it was.** The Kafka queue backend commits consumer-group offsets durably, one per record, and now consumes records that another service produced without a Tina4 envelope, so a consumer advances and survives a restart instead of replaying the topic from the beginning (ADR-0105).

**Frond reads dates both ways, and refuses to guess at a missing end.** The `date` filter accepts a strftime format or Twig/PHP `date()` letters and gives the same English output everywhere (ADR-0103); an unclosed `{% block %}` now fails loudly, naming the block, rather than quietly serving an empty page (ADR-0104); and `form.collect()` sends every selected option of a `<select multiple>`.

**The query builder skips and takes.** `skip()`, `offset()` and `take()` chain on the query builder across all four frameworks.

**Security scanning watches the shipped code.** CodeQL static analysis runs on Python, Ruby and Node (JavaScript and TypeScript); PHP, which CodeQL does not analyse, keeps its own syntax and style gates.

Every change is held down by a real, no-mock test proven by mutation. The framework still has no required runtime dependencies, and the full advisory detail for each fix is on the project's security page.

## v3.13.157 (2026-11-02) - A guard so the four stay in lockstep

**Frond's malformed-`{% endblock %}` contract gets a parity regression guard.** PHP's token-bounded template parser is already immune to the hang fixed earlier in Python, and a new test locks that contract in. The version bump keeps all four frameworks on one number.

## v3.13.156 (2026-11-01) - Kafka reads where you tell it, and produces what the other side expects

**A new Kafka consumer group can start at the end, not the beginning.** The consumer's `auto.offset.reset` was wired to `earliest` with no way out, so the first time a group ran it replayed every retained message - one report hit roughly 230,000 of them hammering downstream on a cold start. Set `TINA4_KAFKA_AUTO_OFFSET_RESET=latest` (or the bare `KAFKA_AUTO_OFFSET_RESET`) to skip the backlog and read only what arrives next; it still defaults to `earliest`, so nothing changes unless you ask (#263).

**Kafka can produce a bare message for a non-Tina4 reader.** `$queue->push($payload, raw: true)` (and `produce(..., raw: true)`) now writes the value exactly as given - no `{payload, priority, attempts}` envelope and no injected id - so a service that reads the topic expecting its own top-level schema gets that, not a wrapped job. It is Kafka-only: the file, RabbitMQ and MongoDB backends refuse it by name, because their envelope is the bookkeeping that pop, retries and dead-lettering depend on. The default stays enveloped, and the consume side already unwraps either shape (#264).

This release also carries the Python-only `migrate:create` hint and `.py`-migration-discovery fix (#268) as a shared version bump. #263 and #264 landed across all four frameworks with real, no-mock tests proven by mutation. The framework still has no required runtime dependencies.

## v3.13.155 (2026-10-29) - Version parity with the Python fixes

No PHP framework changes this release. 3.13.155 carries three fixes in the Python scaffolding generator and development server - a secure generated test secret, generated handlers that no longer run the synchronous ORM on the event loop, and a dev server that survives a high port. PHP already handled each of those cases, so this bump keeps the one shared version across all four frameworks. The framework still has no required runtime dependencies.

## v3.13.154 (2026-10-23) - TURN credentials close their doors, and the policy you set is the policy you get

**The TURN relay stops answering strangers.** `GET /api/rtc/config`, which mints short-lived TURN credentials, and the `/ws/rtc/{room}` signalling socket now want a valid token by default (ADR-0101). They used to answer anyone, with no switch to shut them, so the relay sat open to the world. Set `TINA4_RTC_REQUIRE_AUTH=false` for anonymous calling if your app leaned on the open routes - this one is a breaking change.

**A nonce stops silencing the inline content you allowed.** When an app opened inline scripts or styles through `TINA4_CSP`, the per-response nonce still joined the same directive - and a browser ignores `'unsafe-inline'` the moment a nonce lands beside it, so that content had been quietly blocked since 3.13.143. The app's own choice wins now; the strict default policy keeps its nonce (ADR-0100).

**A bare global in a template calls itself.** A zero-argument callable referenced as `{{ g }}`, or tested with `{% if g %}`, is now invoked and its return value used, matching Node - it fires exactly once, and a non-callable global or one that takes parameters is untouched (ADR-0085).

Every change landed across all four frameworks with real, no-mock tests. The framework still has no required runtime dependencies.

## v3.13.153 (2026-10-21) - The AI skills come home

**The dropped skills come back.** Earlier releases shipped a bundle missing some of the AI skills; this one restores tina4-seo and tina4-a11y (#117), and tina4-design's stop-and-wait approval gates (#128). No framework code changed - the release re-tags the restored skills so the install bundle and its CDN mirrors carry them again. The bundle generator now refuses to ship a smaller skill set than the one already published, so a skill cannot silently fall out of the bundle again.

The framework still has no required runtime dependencies.

## v3.13.152 (2026-10-20) - The client reads --help, and Postgres gets back up after a failover

**Postgres recovers even when the first reconnect fails.** A dropped connection whose very next reconnect also failed - a failover caught before the new primary answers - used to wedge the adapter, every statement failing until a restart. It retries past that now and reconnects, at parity across PHP, Ruby and Node too (#242, #244).

**Every command reads `--help`.** `--help` or `-h` on any command prints its usage and changes nothing. The handlers never looked for it before and ran for real: `generate model --help` wrote a model called `--help`, `lint --help` installed ruff, and `migrate --help` created `app.db`.

**An unknown option gets a did-you-mean, not a shrug.** `--feilds` is refused with a nudge toward `--fields` instead of being dropped, a value option given no value is refused instead of crashing, and `--name=value` works beside `--name value`. `generate` refuses a name that starts with `-`, `ai --all` installs every context file as its help promises, and `generate crud --skip-model` finally does what `generate model` always suggested. (`test` still hands its arguments straight to pytest.)

The framework still has no required runtime dependencies.

## v3.13.151 (2026-10-15) - Isolation headers and a hardened S3 client

**A Cross-Origin-Opener-Policy header, on by default.** The security-header set gains `Cross-Origin-Opener-Policy`, default `same-origin-allow-popups` (`TINA4_COOP`). It keeps OAuth and payment popups working out of the box, and paired with a COEP header it hands a browser app the isolated context that unlocks `SharedArrayBuffer` and WebAssembly threads.

**The S3 storage client fails loud and retries.** The zero-dependency SigV4 client (no aws/aws-sdk-php) refuses a missing credential with a clear error instead of signing an anonymous request, retries a 429, a 5xx or a dropped connection with capped backoff and honours `Retry-After`, and keeps the endpoint's path prefix so a sub-pathed endpoint still addresses the right bucket (#229).

**MongoDB keeps bound values out of the SQL text.** The Mongo provider binds its values positionally rather than resolving them into the query text, closing a SQL-text-injection path.

**CodeQL core findings cleared.** CRUD attributes are de-raw'd, the 302 redirect is guarded, uploaded files are created owner-only, and the CI workflows run least-privilege with SHA-pinned actions.

The README's built-in feature count is corrected to 140, and the release flow itself is now written down at [general/releasing](/general/releasing.md). Every change landed across all four frameworks with real, no-mock tests. The framework still has no required runtime dependencies.

## v3.13.150 (2026-10-11) - Lazy AutoCrud and a grown-up dev dashboard

**AutoCrud resolves its database lazily.** The constructor database is optional now, and the ORM is fetched only when a request actually queries. A generated CRUD route registers at discovery time with no database bound - matching Python and Ruby - instead of throwing "No database configured".

**The dev dashboard grows up.** The dashboard AI talks to the `tina4 ai serve` gateway on 11435 rather than a model directly, `/__dev/split` serves the shared split-preview asset, and the Code Landscape metrics bubbles spread across a project-sized world (zoom-out and Fit frame the layout).

The framework still has no required runtime dependencies.


## v3.13.149 (2026-10-10) - A CRUD screen out of the box, and the dev-server rough edges come off

**A CRUD screen out of the box.** `Crud::toCrud($request, ['model' => Order::class])` renders a full admin screen for a model from a single call - a listing, plus create, edit and delete forms, wired to the AutoCrud REST endpoints behind it - so a model earns a working back office without a hand-built page (ADR-0094).

**Startup migrations stop stepping on each other.** With several workers booting at once against a fresh database, the auto-migrate hook could apply the same migration more than once, and a data migration would insert its rows twice. `migrate()` now takes one run-wide lock before it reads the pending list and holds it for the whole run: the winner migrates while the rest wait, then re-read the applied set and find nothing pending (#277). PostgreSQL, MySQL and MSSQL hold a native advisory lock; SQLite and Firebird hold an operating-system file lock, which now lives in the system temp directory rather than littering the tracked migrations folder.

**The dev dashboard reaches a Docker box.** The development dashboard and toolbar answer loopback by default, but a browser hitting a published container port arrives from the container-network gateway, so the dashboard refused it (#279). Set `TINA4_DEV_ALLOWED_PEERS` to an IP or CIDR allow-list - matched against the raw socket peer, never a forwarded header - and that box is let in; the static toolbar assets always load, and a viewer the gate refuses gets no toolbar injected, the 500 overlay included.

**A configurable SMTP timeout, reported as a timeout.** The mail client's timeout is configurable now - a constructor argument, else `TINA4_MAIL_TIMEOUT`, else 30 seconds - and a server that accepts the connection then never answers is surfaced as a timeout instead of hanging the request (#278).

**`pgsql://` connects.** `Database::create()` accepts the `pgsql://` scheme as an alias of `postgres`, so a connection string copied from another tool connects instead of being refused (#280).

**A refused boot still answers cleanly.** When startup auto-migration is turned off or declines, the app answers a plain 500 without leaking a stack trace to the caller (#276).

Every fix landed across all four frameworks with real, no-mock tests proven by mutation. The framework still has no required runtime dependencies.

## v3.13.148 (2026-10-06) - An anonymous request stores no session

A request that never signs in used to be handed a session all the same - a cookie set, a record written, an entry for the store to reap - for state it would never read back. Now a session comes into being only when something is actually put in it: an anonymous visitor who touches no session data gets no cookie and no stored record, so the store stops filling with empty sessions and a cached or crawled page carries no `Set-Cookie`. Sign in, or write a single key, and the session springs up exactly as before. The framework still has no required runtime dependencies.

## v3.13.147 (2026-10-05) - The dev tools answer back instead of falling over

The built-in development Model Context Protocol (MCP) tools used to crash on a bad call. Hand `api_method` a missing or misspelt argument and it fell over with a raw error; ask `database_columns` about a table that isn't there and it handed back an empty list, as if the table were merely empty. Now each tool checks its arguments first and answers in plain words: a missing one reads "missing required argument 'name' (api_method takes class, name)", an unknown one reads the same way, and a table that doesn't exist says "table not found: orders" rather than nothing at all. `route_list` now shows the middleware on each route, so a guarded route reads differently from an open one, and `api_method` fills in its parameters and its return type. The fix landed across all four frameworks at once (tina4-php#271), each with real tests a mutation can still break. The framework still has no required runtime dependencies.

## v3.13.146 (2026-10-04) - The skills get a map

The Tina4 AI skills grew up this release. Each one opens with a contents list and a short legend that says plainly what you may never override, what is a default with a reason behind it, and what is left to your own judgement. The long single files are split by subject into nested references, so a reader fetches only the part they need, and the passages that used to repeat move into one shared home. A new tina4-cli skill covers the client, and the installer now works out for itself which files to fetch and at which version, rather than carrying a frozen list that drifts. The signing story is written down as it really is, the llms.txt pointer is fixed, and one rule sits above the rest: the Tina4 client is installed first, before any Tina4 work begins. It ships whole, across the four package registries and the tina4.com skills bundle.

## v3.13.145 (2026-10-03) - The client keeps its headers, and migrate stops pretending

A few sharp edges came off this release. The Api client will now keep the headers you configured attached to the origin they were set for, so a redirect off to another host no longer carries them along. On the command line, migrate used to shrug and exit clean when it could not reach the database, claiming success for work it never did; it now exits non-zero, so a broken deploy fails loudly instead of quietly. And serve prints its startup banner without marking the response headers as already sent, so the first real request can still set its own. The framework still has no required runtime dependencies.

## v3.13.144 (2026-10-02) - A HEAD request owns up to its length

A HEAD request asks for the headers a GET would send and nothing more, but the server used to answer one with Content-Length: 0, as if there were nothing behind it. Now a routed HEAD runs the very handler a GET would, measures the body it would have returned, and reports exactly that length while sending no body - which is what RFC 7230 asks of it. The readiness guard the test server waits on is unified across all four frameworks on the server's own startup banner, so a boot is trusted only once the right server has announced itself. The framework still has no required runtime dependencies.

## v3.13.143 (2026-10-01) - Inline content runs under the strict policy, and a save stops clobbering

The strict default Content-Security-Policy (CSP) and the framework's own inline content were at odds. The browser refuses any inline style or script unless it carries a nonce the policy header also names, so the dev toolbar and the error overlay went bare. Now a fresh nonce is minted for every response, written into both style-src and script-src, and handed to your templates as csp_nonce(), so the framework's own inline content runs under the strict policy with no 'unsafe-inline' anywhere (ADR-0088). The session grew more careful too: a save will now merge into the stored record rather than overwrite it, so a request that writes one key no longer wipes another's, and a session's deadline slides forward on activity rather than its last change (ADR-0087). The readiness probe the serve tests lean on now waits for the child to announce its own port before it believes /health, which cures a flake at its real cause. The framework still has no required runtime dependencies.

## v3.13.142 (2026-09-30) - A rotated session sticks, and the metrics ratchet lands

**A rotated session now sticks.** Calling `session_regenerate_id()` in the middle of a request
used to lose the new session: PHP had already flushed the old `Set-Cookie` header, so the
browser kept pointing at the retired id and the fresh session went nowhere. The router now
fixes it - `Router::finishNativeSession` re-emits the session cookie after a mid-request
regenerate, so the id that lands in the browser is the one you just rotated to. Rotate the
session right after a login or a privilege change and it sticks.

**The framework tidies itself.** Four heavy functions shed their complexity: `Docs::parseSource`
drops from 57 to 23, `ORM::eagerLoad` from 42 to 6, and `Frond::findMathOp` from 50 to 3,
with the Frond hot path now allocation-free; `Migration::splitStatements` is decomposed
alongside them. A second dedup round moves repeated blocks into shared homes.

**A gate that ratchets quality.** The env-contract set gains the canonical `TINA4_TEST_NATS_URL`
(ADR-0038), and `tina4 metrics --fail-on-regression` now stands watch on continuous
integration: a new complexity offender fails the build against a committed baseline, so the
cleanup above cannot quietly slide back (ADR-0002). The framework still has no required
runtime dependencies.

## v3.13.141 (2026-09-29) - A committed symlink now fails the build

Windows `composer install` fell over on the last release, and the package archive was to
blame: a container build had leaked its own PHP conf.d into the repo as 134 committed
symlinks, each an absolute link pointing off at `/etc/php/8.3/cli/conf.d/*.ini`. On Windows
the extractor takes one look at that absolute target, calls it a dangerous link path, and
quits, so the archive never unpacks and Composer never finishes. Nothing in the running app
ever read those links - they were pure container cruft - so this release deletes all three
`.confd_*` snapshots and ignores the directory pattern so a future build cannot stage them
again. A new guard, `scripts/check-no-symlinks.sh`, now stands watch on every push and pull
request: it asks git for anything committed as a symlink and fails loudly the moment one
appears, with a mutation-proof test that stages a real symlink in a throwaway repo and proves
the guard bites. The framework still has no required runtime dependencies.

## v3.13.140 (2026-09-28) - crud stops double-pluralising, and a doc-drift gate lands

**SQLite paths learn some manners.** The SQLite path trait now refuses a relative path that
tries to climb out of its own directory, so a stray `../` cannot wander outside the data
folder (ADR-0086), and the resolver that finds the database file moves into one shared trait
every engine leans on. The database adapters stop repeating themselves: MySQL, MSSQL and
Firebird share a single `parseConnection`, and the CrudSqlTrait folds its duplicated blocks
into two helpers, characterised by real tests before a line was touched.

**The scaffolder stops double-pluralising.** A crud route and template name now derive from the
singular base, so a `Category` resource is `categories`, never `categoriess`. The skill
checker resolves its own stale check and warns when an addGlobal closure hides from it, and
the web-push skill mirrors sync back to the canonical copy. On continuous integration a new
doc-drift gate reads every symbol CLAUDE.md documents and fails the moment the code no longer
has it, and the three PSR-7 MIT dependencies are reviewed so the release-package gate passes.
The framework still has no required runtime dependencies.

## v3.13.139 (2026-09-26) - SSRF guards, a protected release, and dev binds loopback

**Outbound requests are guarded against SSRF.** Requests from the Api client and Web Push
refuse private, loopback and link-local targets unless you explicitly allow them (ADR-0084).
Server-Side Request Forgery (SSRF) is tricking the server into calling an address it should
never reach, and this shuts that door. The development admin surface is hardened too: the
health endpoint no longer discloses the framework version outside debug, and development
binds loopback by default (ADR-0078).

**Tokens cannot be forged, and dead-letters report honestly.** Production refuses to boot with
a blank or short HMAC secret, so tokens cannot be forged (ADR-0079). Queue `reject()`
dead-letters immediately and `size("dead")` reports the dead-letter depth (ADR-0022,
ADR-0023). Session-table first use is concurrency-safe across every engine, and mail
encryption follows the configured TLS/STARTTLS contract (ADR-0071). Log output,
driver-install hints and WSDL and mail diagnostics redact credentials and URLs.

**Publishing is gated.** Releases now run behind a protected environment with release actions
pinned by commit SHA, and a medium-severity API token-leak path is closed. The framework
still has no required runtime dependencies.

## v3.13.138 (2026-09-24) - Safer requests, templates, and database operations

**Licensing from this release.** Tina4 is available under MPL-2.0, with separate commercial terms available from Code Infinity. Copyright Code Infinity. Previously published releases retain their original licences.

This release brings together the framework hardening work, database correctness fixes,
measured-time guidance for the AI skills, and verifiable release artifacts.

**Request and template boundaries.** Frond escapes output by default and preserves only
explicitly trusted output. Review templates that intentionally render HTML when upgrading;
never mark untrusted input as safe. Header validation, request-body limits, security headers,
CORS handling, model-field validation, and diagnostic redaction follow the shared contracts.
Explicit Content-Type headers survive response conversion and binary bodies preserve bytes.

**Credentials and development access.** API clients retain credentials only for their configured
origin, including uploads, downloads and streams. Use a separate client when authenticating to
another service. Forwarded host and protocol require a trusted proxy. Development reads and
writes enforce the raw-peer, Host and browser-origin boundary; remote non-MCP development
access requires the dedicated token. The documented MCP transport API-key fallback is unchanged.
File access checks resolved paths so symlinks cannot expose secrets or escape the project.

**Database and service correctness.** Statements that return rows retain those rows, filtered
counts and write results agree across adapters, SQL placeholders preserve literal text, and
ORM fields mapped to database columns read back correctly. Database operations and explicit
transactions reserve their connection; a fully occupied pool fails clearly instead of sharing
an in-use connection. Session transports reuse MongoDB connections and handle replica-set
replies. Mail transports verify certificates and require STARTTLS when configured. Optional
driver errors identify the needed install, and unconfirmed broker writes fail clearly.

**Skills and release evidence.** The maintainer skill estimates work from measured agent
durations. Release packages carry checksums, an SPDX software inventory, and build provenance;
release Actions are pinned to commits. The updated PowerShell skills installer is digitally
signed. The ISO programme remains in progress; this release makes no certification or
conformance claim.

The accompanying CLI 3.8.91 verifies update checksums before replacing an installed binary,
refuses missing checksum manifests, and corrects generated Node.js package imports. It also
includes the browser-opening and CI behavior fixes. Tina4 JS 1.7.2
ships the merged client hardening and verified browser bundle. Refresh the AI skills with
`curl -fsSL https://tina4.com/install-skills.sh | sh` or the documented PowerShell installer.

## v3.13.137 (2026-09-23) - Gemini joins the Ai client, Windows metrics, and live reload under tina4 serve

Google Gemini becomes a first-class Ai provider, and two fixes clear the way for the Windows
and dev-server experience.

**Gemini rides the OpenAI wire.** Set `TINA4_AI_PROVIDER=gemini` with a `TINA4_AI_KEY` and the
Ai client reaches Google Gemini through its OpenAI-compatible endpoint. Chat, streaming, tool
use, retries and embeddings all come back in the same normalised shape every other provider
returns, and nothing new is installed: Gemini is a thin alias over the OpenAI wire family, so
the whole provider is a base URL, an endpoint suffix, and a Bearer key.

**`tina4 metrics` finds the CLI on Windows.** The metrics engine shells out to locate the
`tina4` binary, and it silenced the lookup with a Unix `2>/dev/null` redirect. cmd.exe reads
that as a redirect to a `\dev\null` path and fails before the lookup ever runs, so
`tina4 metrics` reported the binary missing on a Windows box that had it installed. The
redirect is OS-correct now (`2>nul` on Windows), so the lookup runs and the binary is found.

**Live reload connects under `tina4 serve`.** The `--managed` flag hands file watching to the
Rust CLI, and it was quietly doing a second job: skipping the `/__dev_reload` WebSocket the
CLI's own reload broadcast reaches. So the dev toolbar and the dashboard dialled a socket
nothing served, and reconnected on every close. The socket is served now whenever live reload
is wanted; only the framework's own watcher stands down under `--managed`, so a change on disk
reaches the browser again.

## v3.13.136 (2026-09-09) - Build to the journeys, and a new design skill

The headline is not a method you call. It is how the AI skills plan and build a Tina4 app.
Complex apps rarely break inside a feature. They break in the seams between features: a goal
no feature owns, a step with no owner, a flow that crosses three components untraced. This
release teaches the skills to map those seams before they cut a feature, adds a skill that
designs your brand and UI, and tightens the zero-dependency promise underneath.

**The architect skill maps goals, journeys, and system flows before it scaffolds a file.**
The stack decisions say what you build on. They say nothing about what a person is trying to
achieve, how they move to achieve it, or how a request travels to make it happen. A new
Phase 2 fills that gap. It names the goals, draws one user journey per goal - numbered end to
end, with the exit at every step: abandon, refresh, no permission, error - and traces the
system flow for each load-bearing action, marking every boundary it crosses (a queue, a
WebSocket, an external call) as a seam that owns a test. Features are derived from journeys
now, never invented.

**A completeness net catches what complex builds forget.** The happy path is the easy fifth.
The net walks the rest for every journey and every feature: each empty and error screen, each
journey edge, authz on every route, the concurrency race, what the user sees when a dependency
is down. Each item becomes a feature, an ADR, or an explicit "not needed, because X". A silent
"we never thought about it" is the exact bug the net exists to catch.

**A visible marker for invisible work.** Mapping or tracing a journey or a flow is
load-bearing and easy to skip, so the skills mark it: the agent opens its reply with a map
marker (`🗺️`) and labels the artifacts it touched. The marker is a promise that the journeys
and flows are being mapped, not assumed. If a build is underway and you have not seen it, the
seams have not been walked.

**The developer skill builds to the journeys.** When `plan/` carries journeys and flows, the
developer skill treats them as the spec: build in journey order, trace every route and model
back to a journey step, walk the completeness net per feature, and prove the journey end to
end against real dependencies before a task is done. It also points you to the right sibling
skill - the new design skill for a brand and UI, tina4-js for a reactive frontend, back to the
architect for a new architectural decision.

**A new tina4-design skill.** Give it a logo or a blank page. It runs the whole chain: client
intake, market research, the design-system decisions, then a brand guidelines document and an
interactive UI component guide. It writes `DESIGN.md`, `brand-guidelines.html`, and
`ui-guide.html` into a `design/` folder, so you build the UI against real tokens instead of
hand-picked CSS. It works for any industry, any Tina4 backend, or no backend at all.

Refresh the skills with `curl -fsSL https://tina4.com/install-skills.sh | sh`.

Underneath the skills, one fix:

**The zero-dependency promise is a test now, not a claim.** A fresh
`composer require tina4stack/tina4php` pulls in no third-party runtime dependency. A new
guard test proves it, so a stray require can never quietly break the promise that core Tina4
stands alone.

## v3.13.135 (2026-09-08) - An honest version check, localhost on Windows, and a Web Push key fix

Three fixes you can see, plus a clean-up that puts all four frameworks back in the green.

**The version check no longer claims "up to date" for a check it never made.** The dev
toolbar asks Packagist for the latest version. On any failure - offline, a timeout, a
blocked route - it used to fall back to reporting the running version as the latest, and
the toolbar drew that as a green "You are up to date!". A developer several releases
behind, on a machine with no route out, was told the opposite of the truth. The check now
returns no version and a reason when it cannot reach the registry, and the toolbar says it
could not check. Set `TINA4_VERSION_CHECK_URL` to point it at a mirror.

**localhost reaches the dev server on Windows.** Windows resolves `localhost` to `::1`
(IPv6) first, so a dev server bound only to `127.0.0.1` refused the browser even though it
was serving - `ERR_CONNECTION_REFUSED` on a running app. The server now also listens on the
sibling loopback family on the main port, so `localhost` reaches it whether the OS picks
IPv4 or IPv6. This brings PHP in line with Python, Ruby, and Node, which already dual-stack.

**Web Push keys are always the right width.** OpenSSL returns raw P-256 key material with a
leading zero byte stripped, so roughly one VAPID key in 140 came out a byte short - a
malformed public key a push service rejects. Every P-256 coordinate, private scalar, and
ECDH secret is now padded to its fixed 32-byte width.

The release also clears the test and CI drift that had built up since 3.13.134, so a clean
run is green across Python, PHP, Ruby, and Node.

## v3.13.134 (2026-09-05) - Web Push and skills parity

Feature 140 Web Push is now available through the provider-neutral push API. The
runtime returns native result envelopes and fails closed when push is configured
without a usable provider. The developer skills for PHP, Python, Ruby, Node.js,
and tina4-js now include the Web Push API and configuration guidance.

## v3.13.133 (2026-09-05) - A maintainability pass: the biggest functions, decomposed

No behavior changes. This release breaks the framework's most complex functions into
small, single-purpose helpers, so the code is easier to read, test, and change - and
the numbers prove nothing moved.

- **Swagger generation, decomposed (Python, PHP, Node).** `Swagger.generate` was one
  giant function (cyclomatic complexity 64 in Python, 83 in PHP, 52 in Node). It is
  now a flat orchestrator over named helpers: build the info block, the paths, the
  component schemas, the per-route security. The emitted OpenAPI document is
  byte-for-byte identical, proven by hashing the full spec before and after across
  dozens of route shapes. Ruby's generator was already lean.
- **The dev-admin dispatcher, split (Ruby).** `handle_request` was a single
  138-branch method routing every dev-admin path. It is now a small dispatcher that
  hands each concern to its own method. Every route, response, and the localhost/auth
  gate are unchanged, verified line by line.

Nothing you call changes. Same routes, same JSON, same OpenAPI. The win is for the
people who read and maintain the code: the complexity that made these functions risky
to touch is gone.

## v3.13.132 (2026-09-04) - ORM reads carry the total, and Firebird holds its connection

The headline is pagination. Every ORM read that returns a page now hands back the
total count with it, so you can render "page 3 of 13" without a second query. The
release also fixes localhost on Windows, settles two Firebird lifecycle bugs, and
trims the dev-admin dashboard.

**ORM reads return a ModelCollection that carries the total (ADR-0064).** `where`,
`select`, `find` (filter form), `all`, and `with_trashed` used to return a bare list
and throw away a total the database had already counted. They now return a
ModelCollection. It IS the page of models - iterate it, index it, count it,
JSON-serialise it, every existing line still works - and it also carries the full
count for the filter, ignoring limit and offset.

```python
rows = User.where("active = ?", [1], limit=20)   # a page of 20 models
rows.get_total_records()   # 250 - the whole matching set, ignores limit/offset
rows.to_paginate()         # {records, total, page, per_page, total_pages, limit, offset}
```

The total is free: it reuses the count the query already ran, so no second query
fires. The accessor is a method, not a `.count` property, because the list type
already owns `count`. Python and Ruby name it `get_total_records()` / `to_paginate()`;
PHP and Node name it `getTotalRecords()` / `toPaginate()`. Same concept, the same
seven-key envelope, the same JSON in all four frameworks. Python's old
`where(..., with_count=True)` tuple is gone: fetch the page, then call
`get_total_records()`. PHP is the one framework whose return type changes, from a
bare `array` to a ModelCollection object; it stays `foreach`-able, `count()`-able,
and `json_encode`-able, and `->toArray()` returns the plain array for native
`array_map` / `array_filter`.

**localhost works on Windows again.** The dev server now binds dual-stack loopback.
Windows resolves `localhost` to IPv6 `::1` first, which used to miss a server bound
only on IPv4; the server now listens on both, so the browser connects either way.

**Firebird stops looking like a hang, and lets go cleanly (Python).** `execute()`
read the cursor row count after every statement, and the modern firebird-driver
keeps no row count for a `CREATE TABLE` or `DROP TABLE` and raised on the read - so
every Firebird migration failed and the run looked frozen. DDL now reports zero
rows. And a Firebird database dropped without `close()` no longer leaves the
driver's finalizer to warn at garbage collection: the adapter settles the
transaction and detaches first.

**A lighter dev-admin.** The in-dashboard agent chat surface is gone, out with the
CLI agent subsystem it talked to, and the dashboard stops reloading itself on every
edit. The editor, MCP tools, and metrics stay.

Under the hood the Valkey session handler subclasses Redis instead of copying it,
and shared fetch, execute, and Frond block loops move into one place - a few hundred
duplicated lines gone, behaviour unchanged. On the test side, the concurrent
`getNextId` check spawns fresh worker processes so it survives fork-hostile
extensions (PHP), and a new `lab-verify.sh` runs all four suites green in minutes
with every trap recorded in `LAB-VERIFY.md`.


## v3.13.131 (2026-09-03) - AI skills: plain English, ask-first, no-MCP grounding

The 3.13.130 discipline pass gets a follow-up for a global team. Most Tina4
engineers do not read English first, so the skills now write for them. Four
additive changes; the personality stays:

- **Plain English for a global team.** Short common words, short sentences, one
  idea each. No idioms, no slang, no metaphors. An acronym is spelled out the
  first time it appears.
- **Keep it short.** The answer or the code comes first, then the reply stops.
  Under about 150 words unless you asked for a document or a report.
- **Match the effort to the task.** A health route is a health route, not a
  health subsystem. A small task gets a small answer and a short thought.
- **Ask before you guess.** When the choice is really yours (which backend,
  which trade-off), the skill asks up to three short pick-one questions before
  it writes, instead of guessing.

The skills also gain a grounding path for tools without the coder server: start
at https://tina4.com/llms.txt, then ask https://rag.tina4.com/v1/ask, and use the
live `/__dev/mcp` tools once `tina4 serve` is running.

Refresh your skills with `curl -fsSL https://tina4.com/install-skills.sh | sh`.

## v3.13.130 (2026-09-02) - Sharper AI skills: objective, verified, terse

The Tina4 AI skills got a discipline pass. An eager model fills silence with
agreement and ceremony; the developer and maintainer skills now push back on it.

Three changes, all additive - the personality stays:

- **Objective on ideas.** The skill assesses a design on its merits and disagrees
  when it is weak, instead of handing back a reflexive "great idea" you cannot
  trust.
- **Claim only what you verified.** A blocker - "we can't deploy", "the server is
  broken", "you're on a weak model" - is checked before it is stated, or marked
  unverified. No guessed failure sends you chasing a non-problem.
- **Chat, do not narrate.** Lead with the result in a few lines. No echoing the
  request back, no filler reassurances, no stacked "I'll..." lines, no per-step
  "Now:" prefix, and internal bookkeeping stays silent.

Refresh your skills with `curl -fsSL https://tina4.com/install-skills.sh | sh`.

## v3.13.129 (2026-09-02) - generate model stops renaming your table in silence

`tina4 generate model Order` has a reserved word to handle: `order` breaks
`CREATE TABLE`, so every framework already pluralised the table to `orders`. The
catch was the silence. An agent that then wrote a route for `/order` or a raw
query against `order` failed downstream with no clue the table had been renamed
under it.

Now the scaffolder says so. It still pluralises the reserved name, the safe
choice, but it prints a one-line note that names the rename and points at the
escape hatch. `--table-name <name>` sets any table name you want. Force a reserved
name on purpose and it warns you, once, that Tina4 interpolates table names
unquoted, so the quoting in your raw SQL is yours to own.

What it will not do is quote the identifier for you. Quoting is a global storage
invariant, not a local fix. It flips per-engine case-folding, and quoting the
write while the schema lookup stays unquoted returns no primary key, so a keyed
update matches every row or none. That is data loss, not a syntax error, and it
breaks every existing unquoted schema on upgrade. So the reserved `--quote` path
the resolution envelope used to advertise is gone. The agent-facing `override`
hint now points at `--table-name`, the one escape hatch that is safe.

The rename was never the bug. The silence was. See ADR-0062 for the full reasoning.

## v3.13.128 (2026-08-29) - tina4 lint: one command, zero shipped linters

Every framework carried a different half-answer to linting. Python and Ruby
declared a linter in their dev manifest. PHP shipped a `composer lint` that
pointed at a tool it never installed, so it failed on a fresh checkout. Node had
no linter at all. And none of them had a `tina4 lint` command.

Now all four do, with one contract. `tina4 lint` lints the app's own source
(`src/` plus the entry file). It runs the project's linter -- ruff on Python,
phpcs on PHP, rubocop on Ruby, eslint on Node -- and installs it as a dev
dependency on demand the first time you run the command. Running the command is
the consent: the linter lands in dev dependencies, never in the app's runtime, so
a Tina4 app stays zero-dependency. `--no-install` skips that step (for CI or an
offline box) and falls back to a zero-dependency syntax baseline -- `compile()`,
`php -l`, `ruby -c`, `tsc --noEmit` -- that never executes your code. `--fix`
applies the linter's safe autofixes. Exit 0 is clean; non-zero means findings.

The framework itself now ships no linter. `ruff` left Python's dev group, `rubocop`
left Ruby's gemspec, and PHP's broken `composer lint` now points at `tina4 lint`.
Each framework lints its own code by dogfooding the command.

Real tests, no mocks: each baseline parses real files, and the install test runs a
real `uv add` / `composer require` / `bundle add` / `npm i` in a throwaway project,
reads the mutated manifest back, and confirms the linter -- not the baseline -- then
runs. On Node, eslint lints TypeScript through typescript-eslint, at parity with
ruff on Python.

This release also fixes a version drift. The PHP boot banner and Python's version
fallback each read a hardcoded constant that the 3.13.126 and 3.13.127 bumps never
updated, so a genuinely up-to-date install could report an older version. Both now
track the release, and a version-consistency test in every framework guards the
drift from returning.

## v3.13.127 (2026-08-29) - Booleans reach SQL Server and Firebird as 1/0

A bare `TRUE` or `FALSE` needs translating for an engine that stores a boolean as
an integer. Python did this on both SQL Server and Firebird. The others did not:
the SQL Server adapters in Node, PHP and Ruby translated `AUTOINCREMENT` and the
column types but skipped the boolean, and Ruby skipped it on Firebird too. So
`WHERE active = TRUE` reached SQL Server (and Firebird) untranslated.

Every adapter now wires the boolean translation into its apply-time path, in the
same order as the Python master: auto-increment, then boolean, then column types.
A bare `TRUE` becomes `1` and `FALSE` becomes `0`. A `TRUE` or `FALSE` inside a
string literal is data, so `label = 'TRUE'` survives untouched.

Ruby gained a `translate_sql` seam on its SQL Server and Firebird drivers, matching
Node's `translateSql` and Python's `_translate_sql`, so the translation is one
named method instead of three inline calls.

Real tests, no mocks: each adapter's translate path turns a bare `TRUE`/`FALSE`
into `1`/`0` and preserves a quoted `'TRUE'`. The Ruby driver refactor was
re-verified against live SQL Server and Firebird on the lab.

## v3.13.126 (2026-08-29) - Product tables get product names

The fake-data seeder gave every text column a person name. Seed a
`products` table and its `name` column filled with "John Smith", never
"Wireless Keyboard". The demo looked wrong the moment anyone opened it.

The seeder now reads the table. A `name` or `title` column on a
product-ish table (products, items, catalog, inventory, sku, listing,
stock, ware) seeds a product name built from an adjective and a noun,
like "Rugged Charger". Every other table still gets a person name, so
nothing else changes. A new `product()` generator backs it, deterministic
under a seed, so one seed produces the same catalogue every run.

The table threads through every seed path: the ORM seeder, the auto
field-map, the dev-admin seed endpoint, and the MCP seed tool all honour
it. With no table in context the seeder falls back to a person name, so
existing callers keep their behaviour.

Real tests, no mocks: each framework seeds a real SQLite Product model
and a real User model and reads the rows back. The product and person
word banks share no first word, so the first token of a value proves
which generator ran.

The generator is `FakeData.product()` in Python, `product()` on the
seeder in Node, `FakeData#product` in Ruby, and `FakeData::product()` in
PHP.

## v3.13.125 (2026-08-29) - Scaffolded migrations apply on every engine

`tina4 generate migration` (and `migrate:create`, and `generate model`)
wrote SQLite-only DDL: `TEXT`, `REAL`, and `CREATE TABLE IF NOT EXISTS`.
The database adapters translated only the `AUTOINCREMENT` keyword on the
way in, so those SQLite types passed straight through. Firebird has no
`TEXT` type (`-607`) and no `REAL`, and neither Firebird nor SQL Server
accepts `CREATE TABLE IF NOT EXISTS`, so a generated migration failed to
apply on those engines.

A new `SQLTranslator.ddl_types(sql, engine)` completes the apply-time
translation. On Firebird it maps `TEXT` to `BLOB SUB_TYPE TEXT` and
`REAL` to `DOUBLE PRECISION`, and strips `IF NOT EXISTS`; on SQL Server
it strips `IF NOT EXISTS` and maps `TIMESTAMP` to `DATETIME2`; on MySQL
it maps `TIMESTAMP` to `DATETIME`. It rewrites `CREATE TABLE` / `ALTER
TABLE` only, so a query or insert is never touched. Because every
statement routes through the adapter, the one fix covers migrations, the
ORM's create-table path, and hand-written DDL.

The generator now emits portable canonical types: `VARCHAR(255)` for
strings and `TIMESTAMP` for datetimes (including `created_at`), instead
of SQLite `TEXT`.

Verified end-to-end against a live Firebird 5: a generated migration
applies and a row round-trips (a text column through `BLOB SUB_TYPE
TEXT`, a float through `DOUBLE PRECISION`), in all four frameworks on the
lab.

## v3.13.124 (2026-08-29) - Database session backend works on Firebird

The database session backend now works on Firebird in all four
frameworks, and every framework's session-engine test exercises it so
the gap cannot reopen.

Python's `DatabaseSessionHandler` created its `tina4_session` table with
a single `data TEXT` statement for every engine. Firebird has no `TEXT`
type, so on Firebird the CREATE failed with `-607 "Specified domain or
source column TEXT does not exist"` and the database session backend
never worked there. Python now overrides only the Firebird statement
(payload column `VARCHAR(8191)`), matching PHP, Ruby and Node, which
already carried a per-engine Firebird branch. The four other engines
keep the portable statement that already worked, so nothing else
changes.

Verified end-to-end against a live Firebird 5.0.4: a nested session
payload written by one handler and read back by a fresh one round-trips
intact through the VARCHAR column, the row is confirmed out of band on
the engine itself, and the table is created with Firebird's UPPER-cased
`SESSION_ID` / `DATA` / `EXPIRES_AT` shape. The read path already worked
because each adapter folds Firebird's UPPER-cased identifiers back to
lower case.

The "session backend works on every engine it claims" test excluded
Firebird in Python, PHP and Node (Ruby already covered it) - which is
exactly how a Firebird-incompatible session DDL stayed hidden. Each now
includes Firebird when a live server is configured
(`TINA4_TEST_FIREBIRD_URL`), and PHP's runs in the CI Firebird job.

Parity: shipped in all four backends at the same tag. No API change.


## v3.13.123 (2026-08-28) - Queue scaffolding speaks the AI-fill envelope

`tina4 generate queue <topic>` now returns the same `generate_v1_1`
envelope the model and route generators do: `edit_hints[]` naming the
exact line to fill (the job handler) and `next[]` naming what to run
after (produce a job, start the worker). Before this, a scaffolded
queue consumer landed with no guidance - a logic-shaped generator that
dropped a file and went silent about what to edit next. The consumer
templates already baked the `tina4:edit` marker; it just was never
lifted into the envelope on two of the four frameworks. Now all four
are at parity, so an AI agent (or a person) scaffolds a consumer and
immediately knows what to fill and where. `service` and `seeder`
follow next.

Also in this release: the secure-route session handoff
(tina4-nodejs#57) is verified and parity-locked. A secure GET
authenticated by the returned session cookie hands the handler the
validated principal, the session, and the cookies - and each framework
now carries a real no-mock regression test (driving the real dispatcher
and reading the real log) so the behaviour cannot silently regress.

## v3.13.122 (2026-08-28) - The default CSP no longer fails silently

`SecurityHeadersMiddleware` ships `Content-Security-Policy: default-src
'self'` by default, and that default is right: it is secure-by-default
hardening every app gets for free. But when an app leaves `TINA4_CSP`
unset and then relies on something the policy blocks - styles injected
from JavaScript at runtime, a font or script from a CDN, a `data:` URI,
or a WebSocket/XHR to a different host (a separate API or a LiveKit
server) - the browser refuses it silently. The deploy goes green, the
health check passes, and the breakage only shows up in the browser
console long after.

This release keeps the secure default and fixes the silence. When the
default CSP is in force because `TINA4_CSP` is unset, the framework now
logs one warning at startup naming the header, what it can block, and
the `TINA4_CSP` escape hatch. It warns, it never fails: logging a
heads-up must never be the reason `tina4 serve` or a production boot
dies, and it never blocks a request. The warning fires once per
process, and only when `TINA4_CSP` is absent - setting it to any value
(an explicit policy, or even empty) is treated as opting in and stays
quiet. The CSP header itself is unchanged.

Parity across Python, PHP, Ruby, and Node.js, each with a real no-mock
test that drives the actual request path and reads the real log.
Reported as tina4-nodejs#61.

## v3.13.121 (2026-08-27) - Every migration surface speaks the envelope + a pre-tag release guard

Every way to create a migration now emits the same ADR-0063
`generate_v1_1` envelope - the one with `edit_hints[]`, `next[]`, and
the surfaced `test_paths[]`. Before this release, `tina4 generate
migration` emitted the envelope but the sibling surfaces did not: the
CLI `tina4 migrate:create`, the MCP `migration_create` tool, and (in
Ruby) the dev-admin scaffold endpoint each wrote a bare file with no
guidance. An AI agent that reached for the shorter command, or drove
the framework over MCP, got nothing to act on next.

Now they converge:

- **`tina4 migrate:create <desc>`** delegates to the same generator
  as `tina4 generate migration`. Same file, same markers, same
  envelope. Neither command is deprecated - `migrate:create` is the
  short form, `generate migration` composes with `--fields`.
- MCP `migration_create` returns `{created, resolution, ok}` and its filenames switched from sequential (`000001_x.sql`) to timestamp (`YYYYMMDDHHMMSS_x.sql`) so both surfaces sort together.

The edit-hint scanner also widened. It now matches four comment
styles - `//`, `#`, `--`, and Twig `{# ... #}` - so Twig and SQL
templates surface their `tina4:edit` markers in `edit_hints[]` too,
not just the code templates. `tina4 generate form`, `generate view`,
and `generate migration` now all report an `Edit these lines:` block.

### Pre-tag version-consistency precheck

A recurring release miss - a version bump that touches some
version-bearing files but not others - now fails on the release
worker's own machine instead of on the CI publish gate after the tag
is already public. Each backend ships a precheck script that takes
the intended version and asserts every version-bearing file agrees,
naming any file left behind. Run it before `git tag`; the recipe
lives in each repo's `RELEASING.md`.

Parity: shipped in all four backends at the same tag. The
tina4-developer skill references were updated to document every
migration surface.


## v3.13.120 (2026-08-27) - Scaffolding envelope v1.1: edit-hints, next-steps, and the new tina4-architect skill

Every `tina4 generate` verb now tells the caller not just WHERE files
went, but WHAT TO EDIT next and WHAT TO DO after. The resolution
envelope bumps additively to `generate_v1_1`, ratified by ADR-0063 in
`tina4-documentation/plan/v3/decisions/`.

Three additions:

- **`resolution.edit_hints[]`** - every generator template now carries
  `tina4:edit <label>` markers at the spots a first-time user will
  edit. The envelope surfaces each marker's file, line, and short
  actionable label. Example:

  ```
  Edit these lines:
    src/orm/Order.php:14   add fields here
    src/orm/Order.php:16   add relationships here
  ```

- **`resolution.next[]`** - a short list of actionable next steps the
  generator names for the verb it just ran. Example:

  ```
  Next:
    1. Edit src/orm/Order.php to add fields beyond the default 'name'
    2. Apply the migration:  tina4 migrate
    3. Try it:               tina4 serve  ->  curl http://localhost:7145/orders
    4. Add CRUD scaffolding: tina4 generate crud Order --skip-model
  ```

- **`resolution.test_paths[]` surfaced.** The envelope has carried this
  key since v1 but the human stderr block never printed it. Now the
  block includes a `tests` line alongside `class` / `table` / `routes`
  / `migration`.

`commands --json` advertises the new envelope:

```json
{
  "commands": [ /* ... */ ],
  "resolution_contract": {
    "version": "1.1",
    "envelope": "generate_v1_1"
  }
}
```

Every `v1` key is preserved. Existing `--json` consumers stay valid.
Callers that read `next[]` or `edit_hints[]` know they need envelope
`>= 1.1`.

All 15 verbs' templates carry markers. The PHP scanner is language-agnostic and matches PHP `//`, SQL `--`, and Twig `{# ... #}` comment styles, so `form`, `view`, and `migration` all populate `edit_hints[]` too.

Marker syntax is language-native: `# tina4:edit <label>` in
Python/Ruby, `// tina4:edit <label>` in PHP/Node. Comments have zero
runtime effect; users strip them freely when done. A project-wide
`grep -rn 'tina4:edit' src/` doubles as a "what still needs my
attention" tracker.

Test contract: 5 real-subprocess tests per language including a
mutation-gate on the marker parser (strip a marker in a copy of the
generated file; the resolution entry disappears; restore; the entry
returns). No mocks.

### New skill: tina4-architect

Fires at the start of a project - before any file is scaffolded - and
walks nine decisions: backend language, frontend approach, database,
auth, cache and queue, realtime, AI, deployment, and project layout.
Records the choices in a `TINA4.md` at project root and seeds a
`plan/` folder using a sub-project `MASTER.md` hierarchy:

- `plan/MASTER.md` is the top-level index. Every sub-project has its
  own `plan/MASTER.md` that links back.
- Each task lives in `plan/<task>/PLAN.md`. Behaviour lives in
  `plan/<task>/features/<feature>.md`. `PLAN.md` is pointers, not
  descriptions.
- ADRs live under `plan/decisions/` at each level.

Hands off to `tina4-developer-<language>` once `TINA4.md` is locked.
Never runs on an already-scaffolded project unless the user explicitly
asks to re-architect.

The installer now ships seven skills:

```bash
curl -fsSL https://tina4.com/install-skills.sh | TINA4_SKILLS_TARGET=all sh
```

Parity: shipped in all four backends at the same tag.


## v3.13.119 (2026-08-26) - ImportHelper non-throw + skill repair + Messenger negotiation

Three real fixes ship in this release.

**ImportHelper: autoload callback must not throw.** Regression from
3.13.117. The last-resort `spl_autoload_register` callback in
`Tina4\ImportHelper` threw `\Error` on any unknown Tina4 class name.
That broke `class_exists('X', true)` (which is supposed to return
`false` when the class cannot be loaded) and any snippet that expected
a "class not found" to be catchable would fatal instead. Three tests
went red on v3 after 3.13.118: `GraphTest::testGraphConnectTimeout`
(references optional `Tina4\Ultipa\Client`),
`SQLTranslatorTest::testPreRenameClassNameNoLongerExists`
(intentionally names an old class name to prove the rename), and
`LazyFeatureLoadingTest::testReferencingAnEagerFilesNameDoesNotFatal`
(a snippet uses the bare-name typo `Tina4\Constants` - the real class
lives at `Tina4\Bootstrap\Constants`).

Fix: replace the `throw new \Error(...)` at both throw sites in
`ImportHelper::handle()` with `error_log('[Tina4] ...')`. The hint is
still visible (greppable by `[Tina4]` in logs and PHPUnit output), and
the autoloader now behaves per PHP's own contract - silently return
when the class isn't ours. PHP's own "Class 'X' not found" fatal fires
cleanly afterwards IF the caller genuinely tried to `new X` or
`extends X`. New test file
`tests/ImportHelperDoesNotThrowFromAutoloadTest.php` pins the
invariant, mutation-proven.

**Skill repair across three trees (@MichaelC8E, tina4-php#205).**
Three defects fixed across `.claude/skills/`, `.agents/skills/`,
`.cursor/skills/`. The Codex and Cursor copies of `tina4-maintainer`
were UTF-8-with-BOM with both em dashes replaced by the cp1252
round-trip `c3 a2 e2 82 ac e2 80 9d` inside the `description`
frontmatter (byte-identical across ports, invisible to diff-based
checks). Codex and Cursor copies of `tina4-developer-php` were around
60 lines behind `.claude`, missing seven `references/` files. Two
shared files had gone stale against canonical in tina4-python.

**Messenger AUTH LOGIN and STARTTLS negotiation
(@cwvermaak-codeinfinity, tina4-php#204).** Three real Messenger bugs
found while migrating an application off a third-party relay onto a
local Postfix. AUTH LOGIN was ALWAYS sent because the guard tested
`!== null` against `private string` properties defaulting to `''` -
never null. A Messenger with no credentials sent two empty base64
strings and the far end rejected with `454 4.7.0 Temporary
authentication failure`. STARTTLS was gated on hardcoded `port === 587`
instead of the EHLO capability list, so encryption asked for on 25 or
2525 was silently not applied and credentials went out in clear.
`testConnection()` carried the same shape and reported false success.

Fix: parse the EHLO capabilities and drive STARTTLS + AUTH from the
server response, not the port or a nullable-string check. New test
file `tests/MessengerSmtpNegotiationTest.php` with a real fixture
`tests/fixtures/smtp_negotiation_server.php` (real socket, no mocks).


## v3.13.118 (2026-08-26) - Parity bump, tina4-python regression fix in same version

Version-parity bump. No PHP framework code changes; the version
aligns with tina4-python 3.13.118 which carries an urgent
regression fix (@MichaelC8E's tina4-python#124 fixed a pre-import
defect in `_import_helper.py`).

In flight for 3.13.119:

- @MichaelC8E's tina4-php#205 - skill repairs across three trees.
  Codex and Cursor copies of `tina4-maintainer` had UTF-8-with-BOM
  + cp1252 mojibake in the `description` frontmatter (byte-identical
  across copies, invisible to diff-based checks). Codex and Cursor
  copies of `tina4-developer-php` were around 60 lines behind
  `.claude`, missing seven `references/` files. Two shared files
  had gone stale against canonical in tina4-python.
- @cwvermaak-codeinfinity's tina4-php#204 - Messenger AUTH LOGIN
  and STARTTLS negotiation fixes. Three guards were testing
  `!== null` against `private string` properties defaulting to `''`,
  so AUTH LOGIN was ALWAYS sent (even with no credentials
  configured, breaking local MTAs with a confusing 454), and
  STARTTLS was gated on hardcoded `port === 587` instead of reading
  the EHLO capability list.

Both PRs are approved and queued behind the tina4stack Actions
runner backlog. They ship in 3.13.119 the moment CI clears.


## v3.13.117 (2026-08-25) - Agent-experience: import-hint + generate resolution

Two paired features that attack the same defect class: a framework
silently transforming input, then failing downstream with a message
that never names the transformation. Shipping across all four
backends in the same version. Contract lives in
[ADR-0062](https://github.com/tina4stack/tina4-documentation/blob/main/plan/v3/decisions/ADR-0062.md).

**Import-hint fallback.** `new Tina4\Route()` now raises
`Error: Class 'Tina4\Route' not found. Did you mean 'Tina4\Router'?`.
The new `Tina4\ImportHelper` registers a last-resort
`spl_autoload_register` callback that runs AFTER Composer's PSR-4
loader has failed. On call it walks the real `Tina4/` directory
(cached), computes the closest match with `levenshtein()`, throws
`\Error` with the suggestion. Installed eagerly from
`Tina4/Bootstrap/Constants.php` (already in Composer's `files`
autoload map, so no composer.json change). Never masks a real
`Class not found` where the class DOES exist but its body threw.

**Generate-command resolution transparency.** Every
`tina4php generate model|route|migration|middleware` invocation now
emits its resolution.

- `--json` prints a versioned `generate_v1` envelope on stdout,
  advertised in `commands --json` under `resolution_contract`.
- `--dry-run` composable with `--json`.
- Bare invocation prints a human-readable resolution block to
  stderr; files are written as before.
- PHP had no reserved-word table before this release. Introduced
  `SQL_RESERVED_TABLE_NAMES` mirroring the Python master, plus
  `pluralizeTable()` and `toTableNameWithTransform()`. `generate
  model Order` now surfaces the auto-pluralize decision and names
  the `--table X --quote` override flag reserved for the future
  quoted-identifier mode (tina4-python#123).


## v3.13.116 (2026-08-24) - Cooperative Service shutdown + test hardening

Two bundled fixes for PHP in this release.

**ServiceRunner::stop() calls the registered Service instance.** Before this,
`ServiceRunner::stop($name)` only posix_killed the pid, wrote a stop file,
and mutated `self::$status[$name]`. It never touched
`self::$services[$name]['instance']`, so a `Service` subclass whose `run()`
loops on `shouldStop()` never exited under cooperative shutdown - the outer
stop-file / status path only helps the plain-callable and forked-child
modes. Any long-lived class-based worker (queue consumer, cron loop,
health poller) that followed the documented `class EmailQueueWorker
extends Service` pattern wedged until SIGKILL / thread-join timeout.

Fix: at the top of `stop()`, look up the registered instance and if it is
a `Service`, call its `stop()` cooperatively - wrapped in try/catch so a
misbehaving user override cannot block the outer signal path. Existing
SIGTERM / stop-file / pid-file / status logic is unchanged for the
plain-callable and forked-child modes. The docblocks in `Service.php:16-27`
and `ServiceRunner.php:57-95` have promised this wiring since v3 arrived
 -  the code was missing.

Regression test `tests/ServiceRunnerStopClassInstanceTest.php` - real
`Service` subclass, real `registerService()`, real `ServiceRunner::stop()`.
Gate proven by mutation (positive test fails without the fix).

Parity with tina4-python #118, tina4-nodejs #58, and the tina4-ruby port
landing in the same version.

**Version-contract test hardening** (`tests/VersionContractTest.php`):

- Static `parseCommandsManifest()` helper locates the first `{` in the
  child's stdout before `json_decode`, and throws `RuntimeException` with
  a 400-char stdout slice on parse failure.
- `cliManifestVersion()` spawns child PHP with `-d display_errors=stderr
  -d error_reporting=E_ALL` so a broken `php.ini` (e.g. a missing
  `grpc.so`) can never route a startup warning to stdout ahead of the
  JSON payload.
- Reproduces the failure that hit the 3.13.115 release cut when
  `display_errors=stdout` printed a startup warning ahead of the JSON.


## v3.13.115 (2026-08-24) - Parity bump + fullstack layout skill

Parity version bump across all four backends and one Node-only bug fix.

**tina4-nodejs #56 - bundler-renamed handler args mapped to the wrong
object.** A route handler declared as `async (req2, res) =>` (or any bundler-
renamed / minified first parameter name) had its first argument silently
bound to the Response, so every POST body read as empty. The Node arg mapper
now falls back to positional binding for any name it does not resolve as a
route param, `req`/`request`, or `res`/`response`. This is a Node-only fix,
no PHP impact.

**Skill: full-stack project layout.** The bundled `tina4-developer-*` skills
gain a Project layout section that codifies the full-stack paradigm - never
pollute the root with source, split into `backend/` and `frontend/` with
per-side `plan/` folders, and ask the backend framework before scaffolding.
Applies to Python / PHP / Ruby / Node and the tina4-js skill.

No framework code changes in PHP for this release.


## v3.13.114 (2026-08-22) - AI tool loop closes

The tool loop that 3.13.113 half-shipped is now round-trip complete. `Ai.chat`
accepts a `tools` argument (a list of `{name, description, parameters}` where
`parameters` is a JSON-Schema object) and a `tool_choice` argument
(`'auto'`, `'none'`, `'required'`, or `{name: '...'}`). The client translates
both to each provider's outbound shape (OpenAI's `tools=[{type:'function',
function:{...}}]`, Anthropic's `tools=[{name, description, input_schema}]`
with its own `tool_choice.type` mapping of `auto`/`any`/`tool`).

Tool results come back the same way, provider-neutral. Both OpenAI-style
(`{role:'tool', tool_call_id, content}`) and Anthropic-style (a user turn
with `{type:'tool_result', tool_use_id, content}` content parts) validate,
and the client normalises to whichever the current provider wants. The
caller's agent loop stays one code path.

End to end: send `tools`, receive a `tool_call` event with the parsed args,
run the tool locally, append a tool_result message, call `Ai.chat` again,
receive `text_delta` and `done`. Proven live against the fixture server in
every framework, no raw SSE anywhere in the caller. Feature 141 / ADR-0061.


## v3.13.113 (2026-08-22) - AI streaming events, multimodal, Api.stream primitives

Streaming AI got typed. `Ai.chat(stream=true)` now yields a discriminated `AiEvent`
union instead of raw strings, so an agent loop can see `text_delta` for live tokens,
`tool_call` for aggregated tool invocations (client buffers argument fragments across
deltas and emits one aggregated event when the JSON parses), `done` for the terminal
finish reason and usage, and `error` for a mid-stream failure that replaces `done`.
Text still arrives per chunk for typewriter UX; tool calls arrive whole so the caller
can dispatch without a parser of its own.

Multimodal input landed. `message.content` accepts a string or a list of parts:
`{type: 'text', text}` and `{type: 'image', source}` where source is a `data:` URI or
an `https://` URL. Providers get their native shape internally (OpenAI `image_url`,
Anthropic content-block with `base64` or `url`). Malformed parts fail with
`AiConfigError` before any request is sent.

`Api.stream_bytes`, `Api.stream_lines`, and `Api.stream_sse` are new, layered
primitives. `Ai.chat` is implemented on top of `Api.stream_sse` per language, so one
SSE reader serves both consumers. Contract tests hit a real fixture server over
real sockets - no mocks.

**Breaking**: `Ai.chat(stream=true)` no longer yields strings. Migrate `for chunk in
stream:` to `for event in stream: if event.type == "text_delta": ...`. Non-streaming
`Ai.chat` and `Ai.complete`/`Ai.embed` are unchanged. ADR-0060.


## v3.13.112 (2026-08-22) - CSP-clean dev toolbar

The dev toolbar renders styled and functional under the framework's own default `default-src 'self'` CSP. Its CSS and JS move out of the injected HTML into two external routes, `/__dev/toolbar.css` and `/__dev/toolbar.js`, every event is wired with `addEventListener`, and the live reloader is gated on a `data-reload` attribute that the AI port sets to `0`. PHP first shipped this pattern in 3.13.105; this release locks it with a shared contract invariant, `devadmin-toolbar-csp-clean`, proven across Python, PHP, Ruby, and Node. Issue #115.

## v3.13.111 (2026-08-21) - Graph database layer

A `Tina4\Graph\GraphDatabase` layer shaped exactly like the relational `Database`. `GraphDatabase::create($url)` and `GraphDatabase::fromEnv()` pick the engine from the URL scheme, and one portable surface (`addNode`, `addEdge`, `getNode`, `updateNode`, `deleteNode`, `neighbors`, `traverse`) works identically on every engine, while `query` and `execute` pass native GQL, Cypher, or AQL straight through. Proven live against Ultipa (GQL), Neo4j and Memgraph (one Bolt/Cypher adapter), and ArangoDB (AQL). The engine driver is an optional Composer suggest (`tina4stack/ultipa`, `laudis/neo4j-php-client`, `triagens/arangodb`), so the core stays dependency-free. Configure with `TINA4_GRAPH_URL` and `TINA4_GRAPH_CONNECT_TIMEOUT`. Feature 139 / ADR-0059. See [Graph databases](/php/graph-databases).

## v3.13.110 (2026-08-21) - Skills pinned to the release

The Tina4 skills that teach an AI assistant the framework are pinned to the release tag, so an assistant fetches the skill version that matches the framework you run instead of drifting against `main`.

## v3.13.109 (2026-08-20) - Response-cache session isolation

The response cache never serves one session's authenticated response to another caller: it keys on the session, so a per-user response cannot leak across callers (#198).

## v3.13.108 (2026-08-20) - Alignment release

Keeps PHP in lockstep with the cross-framework release train. No PHP-specific framework change landed here; the response-cache isolation fix follows in 3.13.109.

## v3.13.107 (2026-08-20) - RBAC: role and permission guards

Authorization arrives as two chainable methods. `->role("admin")` and
`->can("posts.delete")` read the cryptographically verified `roles` and `permissions`
claims from the signed token, so there is no per-rule closure to hand-roll. Several
names in one guard are OR (`->role("admin", "editor")` admits either); chain two guards
for AND. Granted permissions may carry a wildcard on the dot boundary, so a token
holding `posts.*` (or a bare `*`) satisfies a required `posts.delete`, while the
required side stays concrete. A guarded route implies auth: no or invalid token returns
401, an authenticated caller missing the role or permission returns 403, and the handler
never runs on a miss. Roles and permissions are independent signed claims - the core
never expands a role into permissions, and a legacy singular `role` claim is coerced to
a list. Feature 138 / ADR-0058. See [Authentication](/php/08-authentication).

## v3.13.106 (2026-08-20) - Shared version bump

Tina4 keeps one version across all four frameworks. 3.13.106 carried a Python-only fix
(`@websocket` callable from the package name); the PHP runtime has no equivalent import
collision and is unchanged at this version.

## v3.13.105 (2026-08-19) - Cross-API invariants, honest logs, portable tests

A bug release with teeth. Five audit bugs closed in the queue and ORM cache
seams - the places where two spellings of the same intent quietly disagreed.
Route inspection stops booting the app. The startup log stops lying about
`@noauth`. Hot reload reaches the modules that captured the changed one.
Firebird's migration ledger tolerates any case the driver hands back. And every
framework developer skill gained a spine: it announces every step before taking
it, and it warns with 💩 when it is out of date.

### Queue and ORM audit bugs - five fixed

- **`Model.clear_cache()` invalidates the DB layer too.** When both
  `TINA4_AUTO_CACHING` and `TINA4_DB_CACHE` are enabled, a manual
  `clear_cache()` used to leave the DB-layer cache holding stale rows. It now
  cascades to `db.cache_clear()` on this model's bound connection.
- **`Queue.retry()` revives every dead letter.** The no-arg form used a
  generator inside `any(...)`, which short-circuits after the first success.
  Now it materialises the loop so all N dead letters revive, not just one.
- **`Job.retry()` removes the dead-letter file.** Iterating `dead_letters()`
  and calling `.retry()` on each used to leave the failed directory carrying
  every revived job. The next `dead_letters()` call re-reported them and
  consumers processed each job twice.
- **MongoDB `retry_job(id)` finds the dead letter.** The old filter looked
  for `{_id: job_id, topic: self._topic, status: "failed"}` - three reasons
  that combination could never match a real dead-letter doc (fresh `_id`,
  `.dead_letter` topic namespace, `dead` status). The new filter reads the
  dead-letter namespace by `data.id`, deletes the record, and upserts the
  original back to pending.
- **MongoDB `purge(status)` returns a count.** Used to return `None` and
  honour only the `pending` status. Now returns `deleted_count`, honours every
  status, and scopes the delete so `purge("pending")` no longer nukes
  completed or reserved docs under the same topic.

### Route inspection scans, never boots

`tina4 routes` walks canonical route files without executing `app.py` or
starting the server. The prior implementation booted the app on the same port
and terminated whichever process was holding it - a nasty surprise for anyone
running `tina4 routes` in a live shell. Closes tina4-python #104.

### Startup log tells the truth about @noauth / @secured

Python decorators apply bottom-up, so `@post()` logged the route as
`auth=required` a microsecond before the outer `@noauth()` flipped the flag.
`@noauth()` and `@secured()` now emit a corrective `Route auth updated:` line
whenever they change the auth default on a route another decorator already
logged. Closes tina4-python #103, where a public login endpoint appeared to
log its own security bug. Python-only - PHP, Ruby and Node do not log an auth
field at registration time.

### Hot reload reaches every module that imports the changed one

A route file that did `from src.orm.Todo import Todo` kept its stale `Todo`
reference after the model changed - the API then lied about the schema on the
next request. `_auto_discover` now cascades a re-import to every module that
captured a binding from the changed one, recursive with a visited set, bounded
to the discovery scope, fail-loud. Closes tina4-python #102.

### Firebird migration ledger is case-agnostic

`tina4_migration` reads and writes work regardless of the case the Firebird
driver returns for the `migration_name` column. Uses the atomic sequence
pattern the other engines already have.

### Test-harness fixes

- **SIGTERM port probe checks both interfaces.** The graceful-shutdown test
  probed only `0.0.0.0` with `SO_REUSEADDR`, which succeeds on macOS while
  the framework's default `127.0.0.1` listener holds the port - a silent
  false negative on every Mac dev machine. Now probes both interfaces and
  refuses to conclude the port is free until both agree.
- **MySQL connect-timeout assertion tolerates driver cleanup time.** The
  assertion compared the outer clock to the wrapper's rendered message.
  mysql-connector adds around 0.7 seconds of cleanup after aborting, so the
  two stopwatches legitimately differed. The assertion now parses the reported
  elapsed via regex and checks it against the configured bound, not against
  the outer clock.

### Skills grow a spine

- **Announce before you act.** Every framework developer skill now instructs
  itself to say what it is about to do - one line before each file write,
  migration, or dependency install - so the developer can stop the work
  before it spends their afternoon. Same rhythm across Python, PHP, Ruby and
  Node.
- **💩 stale-skill detection.** Every framework developer skill also checks
  whether a newer skill is available (compared against the latest published
  skill version at `https://tina4.com/skills/<name>/version`, never against
  the project's framework version) and prepends 💩 to every reply if it is
  behind. Your framework version stays your call; the skill just refuses to
  pretend its advice is current.

### Upgrade notes

- No API changes. All fixes preserve existing signatures.
- Consumers iterating `dead_letters()` and calling `job.retry()` on each - now
  safe. Previously it produced duplicates on the next `dead_letters()` call.
- `Model.clear_cache()` under `TINA4_DB_CACHE=true` now also flushes the
  DB-layer cache. This is the expected behaviour.
- Lab full-suite verified: 25,263 tests across all four frameworks, zero
  failures, zero skips.

## v3.13.104 (2026-08-17) - GIS and configuration-first SSO

- `Point` and model `pointFields` add PostGIS-first point storage, metre-based distance queries, GiST indexes, and GeoJSON output. Tina4 uses longitude-first coordinates and fails clearly on unsupported engines.
- `Sso` adds provider-neutral OpenID Connect discovery, Authorization Code with PKCE, introspection, Session handoff, refresh, logout, and automatic `/auth/*` routes.
- Existing secured routes accept the normalized SSO identity through `$request->user`; provider tokens remain reserved Session data.
- Swagger publishes the configured OpenID Connect discovery scheme.
- No runtime package dependency was added. Database and cryptography language extensions remain capabilities, not framework dependencies.

## v3.13.103 (2026-08-16) - Metrics you can trust, releases that cannot lie

Version 3.13.102 was a skills-only release, so framework runtime packages
correctly remained at 3.13.101. Version 3.13.103 is the next framework release
and carries the metrics and release-hardening changes below.

### What changed

- Dev-admin hands metrics work to the signed Tina4 client 3.8.76. Frameworks do
  not keep a second metrics analyser or silently fall back to one.
- `has_referencing_test` means that test source refers to the file. It does not
  claim that the test ran, passed, or covered the file.
- Frond expression parsing and evaluation are split into smaller internal steps,
  while public APIs and the shared 84-case expression corpus remain unchanged.
- Tina4 skills lead with `tina4 init` and `tina4 serve`, and keep scaffolding
  prominent in every language.
- Release workflows now reject a tag that differs from the source package
  version before publishing.

No runtime packages were added. Language extensions remain extensions, not
framework dependencies.

### PHP connection timeout diagnosis

PostgreSQL's explicit `timeout expired` result is now classified as the configured
connection timeout at the clock boundary. Immediate connection refusals remain
ordinary connection errors.

## v3.13.101 (2026-08-14) - One AI client, four languages

One class. Three methods. No provider SDK.
Tina4 applications can now call local models, OpenAI, and Anthropic through the
same small API: `AI::chat`, `AI::complete`, and `AI::embed`.

### What ships

- The native `tina4 metrics` CLI now owns every code-health calculation. Framework-level metrics commands and quick census implementations are gone.
- Dev-admin keeps its metrics tab through two thin native-JSON adapters: full analysis and file detail.

- `AI::chat` returns one `ChatResponse` with text, model, token usage, finish reason, and the raw provider response.
- `AI::complete` sends one user message and returns its text.
- `AI::embed` accepts one string or a list and preserves that input shape in its output.
- `stream: true` yields ordered text deltas from OpenAI-compatible and Anthropic streams.

### Failure is data

Hosted providers refuse to send a request without `TINA4_AI_KEY`. Connection and
total-request deadlines stay separate. Retries cover connection failures, HTTP 429,
and HTTP 5xx responses, but stop after the first streamed delta. Errors never include
the key, prompt, or provider response body.

### Breaking name change

PHP class names ignore case, so the old developer-tool installer could not remain
`Tina4\AI` beside the new application client. The installer is now `Tina4\AITools`.
Application code uses `Tina4\AI`. The transport uses PHP's built-in streams; your
dependency tree does not grow.

## v3.13.100 (2026-08-14) - Frond keeps the whole page

This fast-follow release fixes template inheritance and puts a ceiling on
<div v-pre>

Frond's caches. The template engine now rejects a second `{% extends %}` tag,
preserves nested root blocks, and evicts stale compiled state instead of
letting a long-running process grow without limit.

</div>

### Template inheritance

<div v-pre>

- A template may declare one parent. A second `{% extends %}` now raises a clear error instead of changing the parent without warning (`c7739aa0`)
- PHP's AST substitution already preserved nested root blocks. A shared regression now locks that correct behavior across all four frameworks (`955c66e0`)

</div>

### Bounded caches

- Template, fragment, and expression caches now have size bounds and TTL sweeps. Long-running workers release stale entries while rendered output stays unchanged (`236dbabc`)

### Frond extension scope

- Class calls to `addFilter`, `addGlobal`, and `addTest` remain process-global. Instance calls now affect that renderer only, so one request or test cannot seed every Frond instance created later (`f6fb7f23`)

### AI skill installer

- Skill downloads retry transient network and HTTP failures. A short GitHub raw-content outage no longer drops the whole install (`aaeba4fc`, `45730d7f`)

### Release consistency

- The runtime version and AI-facing guide now agree on `3.13.100`. The existing version guard caught the stale guide before release (`aaf5ffa9`)

### Upgrade notes

No valid template syntax changes. Code that relied on an instance extension
<div v-pre>

leaking globally must register on `Frond` itself. A template with two `{% extends %}` tags was
already contradictory; it now fails at the line that needs fixing. Cache
eviction may trigger a reparse, but it does not change the rendered bytes.

</div>

The Frond AOT compiler is not part of this release. Parser and compiler parity
for Ruby and Node.js remains planned for `3.13.101`.

## v3.13.99 (2026-08-13) - Stability, parity, and secure by default

The biggest step yet on the road to **3.14 stable**. This release closes out
Phases 1 through 5 of the v3 parity audit: roughly thirty breaking changes,
and every one of them is a security fix, a parity fix, or a correctness fix,
never a change made for its own sake. Two conformance grids, logging and
database adapters, are now fully proven against real services in all four
frameworks, and a small batch of genuinely new bugs gets fixed alongside
them, including one that broke first-time login under the built-in server.
Read "Possible breaking" before you upgrade: several of these changes correct
a footgun that was silently doing the wrong thing.

### Security

Security now defaults on instead of requiring opt-in.

- Security headers emit by default, including `Content-Security-Policy: default-src 'self'`, which blocks inline scripts and third-party CDNs. Relax the policy with `TINA4_CSP`; HSTS emits only on HTTPS, when `TINA4_HSTS` is set (`853c47c`)
- `TINA4_CSRF=true` now actually attaches the CSRF middleware, where it used to be inert. A blank `TINA4_SECRET` fails closed now instead of minting a forgeable public-default token (`001f966a`)
- The dev server binds `127.0.0.1` by default; set `TINA4_HOST=0.0.0.0` to expose it. A cross-origin `/__dev` mutation is refused, and `.env` is never served through the file endpoints (`698e6a6`)
- A symlink whose real path escapes the public directory is refused, and dotfiles (`.env`, `.git`) 404 instead of serving. The public-directory search order is now `public` before `src/public` (`c422f4b`)
<div v-pre>

- `{% include %}`, `{% extends %}`, and `{% import %}` in a Frond template are confined to the templates directory. A path that escapes it, with `..`, an absolute path, or a symlink, now raises (`42a0723`)
- `tina4 serve` on a busy port no longer kills whatever holds it. It reclaims only a port held by an identifiable Tina4 dev server, refuses a foreign holder, and honours `TINA4_NO_TAKEOVER` / `--no-kill` (`40cd4c0`)
- A hostile inbound `X-Request-ID` (CRLF, illegal characters, an over-long value) is sanitized to a fresh id instead of echoed back raw, closing a response-header and log-injection path (`1d9d607`)
- The dead `renderProductionError` function is removed; nothing called it. The dev error overlay now redacts `Authorization`, `Cookie`, and `Set-Cookie` headers plus secret-looking body fields, and caps the rendered stack at 50 frames (`df860de`)
- A repeated multipart file field now yields a list instead of silently dropping every upload but the last. The new safe-save helper rejects `..` and absolute filenames, and an over-limit upload now answers `413` mid-stream, per chunk, instead of after buffering the whole body (`a6bb4b3`)

</div>

### Data integrity

Footguns that used to fail silently now fail loud, or stop failing at all.

- An unparseable or unsupported MongoDB WHERE clause now raises instead of silently matching every document. A DELETE or UPDATE with no WHERE is rejected outright. Write an explicit WHERE, or call `truncate()` for the whole collection (`baf1af5`)
- `truncate()` on a Mongo collection was already correct in PHP; the other three frameworks now match it (`7ac2c0b`)
- MongoDB's next-id generator now raises on error instead of silently returning `1`, which used to produce duplicate ids (`833cceb`)
- Firebird write results are correct now: `$db->insert()->lastId` and `$db->update()` / `$db->delete()` `->affectedRows` return real values instead of a missing or zero value (`27dd66e`)
- MSSQL pagination converges on `OFFSET`/`FETCH` in all four frameworks; binary parameters travel as `0x` literals (`1deb9d6`)
- `App::background()` now returns a `Tina4\BackgroundTask` handle instead of `$this` (it used to be fluent). Split a chained `->background(a)->background(b)` into two separate calls (`9f62bde`)

### ORM and validation

Eight fixes bring the ORM's write path, validation, and generated schema into
agreement across all four frameworks.

- `datetime` name-inference is anchored now, so a column whose name only substring-matched (`runtime`, `downtime`, `updated_by`) is no longer typed as a datetime. Declare an explicit `\DateTime` property, or an `*_at` / `*_date` / `*_time` name, to keep it (`d97a405`)
- Ruby ORM `validate()` now enforces length/type/format on save, matching PHP; the two validators now speak one canonical message vocabulary, and PHP's own messages drop the colon (`"name: is required"` becomes `"name is required"`) (`cd9ab0d`)
- `create_table()` now injects the soft-delete column (`is_deleted INTEGER DEFAULT 0`) for a `softDelete = true` model that does not declare it itself (`3d10d5e`)
- A soft-deleted child is no longer returned through relationship traversal, lazy or eager (`94ccf77`)
- The imperative `hasMany` default row cap changes from a silent 100 to the whole result set. A caller relying on the old truncation now gets every row (`4e1d5df`)
- A REST list `?page` was already clamped to a minimum of 1 in PHP; an oversized `?limit` or `?per_page` is now capped at 100 across all four frameworks (`a8088ec`)
- AutoCrud returns `422` with field errors for an invalid create or update, where it used to return `500`. The write body is now allow-listed: `is_deleted` is never client-writable, and a client-supplied primary key is stripped on both create and update, closing a mass-assignment hole and an IDOR-shaped redirect (`51cd524`)
- `seed_table` now routes through the parameterized adapter insert instead of hand-written MySQL/SQLite backtick SQL. The generated SQL changes, and the dev-admin seed tool now works on PostgreSQL, MSSQL, and Firebird, where it used to be broken (`6208fbb`)

### Request model - the big one

`$request->params` is route-params-only now, in all four frameworks. Client
input lives only in `$request->query` and `$request->body`; `$request->params`
holds route params and nothing else, closing a param-pollution surface where
Ruby's equivalent used to merge query and body values in with the route
params. A handler or middleware reading the old merged `params` must read
`query` or `body` explicitly (`88edd95`).

### Migrations

- `rollback` is fail-safe now: a missing `.down.sql` file or a failed down script raises and leaves the `tina4_migration` ledger row in place, instead of deleting the tracking row and leaving the schema applied but untracked (`49b404a`)

### HTTP

- Your responses now gzip-compress when eligible (body over 1024 bytes, `Accept-Encoding: gzip`, a compressible content type); a cacheable 200 gets a strong ETag and a matching `If-None-Match` gets a 304. The static-file ETag format is unified to `W/"<size>-<mtime>"` on all four frameworks, so a cache revalidates once instead of on every deploy (`5f8e85e`)
- A `403` now negotiates HTML versus JSON the same way `404` and `500` already do, and the `404` now carries a `request_id` too (`ac26239`)
- The OpenAPI spec converges on one shape across languages: a secured operation documents a `401`, and `summary`/`tags` always populate. The Swagger UI CDN default moves to jsdelivr, off unpkg (`e28a08b`)
- Python, Ruby, and Node's route-group prefix join is normalized to match PHP's, so a route no longer mis-registers on a bare concatenation or an uncollapsed double slash (`7b8dc44`)

### Dev tooling

- `tina4php serve` no longer crashes the process when the AI port (`base + 1000`) is busy; it warns and skips, matching the other three frameworks. `new Server()`'s default port changes from 7146 to 7145, which affects only a direct no-argument construct, since every real caller passes an explicit port (`fdf27d3`)
- The CLI's `--version` and `commands --json` now report the real framework version instead of `0.0.0` in a git checkout; outbound HTTP requests from the framework client now carry `User-Agent: Tina4/<version>` unless the caller already supplies one (`6a6ddc2`)
- The session cookie now emits under a testing `Response`, closing a gap the built-in server also hit (see "Bug fixes" below) (`1881b0a`)
- The inline `@tests` descriptor builders are renamed: `Testing::assertEqual`/`assertRaises`/`assertTrue`/`assertFalse` become `Testing::expectEqual`, `expectRaises`, `expectTrue`, `expectFalse`. `Testing::discover()` now scans only an explicit tests directory and parses `@tests` arguments as literals, never `eval`, so a docblock outside that directory is no longer discovered or executed. `bin/tina4php test` now discovers and runs the inline surface with a real exit code (`e797e9b`)

### Proven in all four

Two conformance grids close out fully proven, tested against real services in
every framework, no mocks:

- **Logging.** A real per-language runner now exercises the shared logger contract end to end. Closing it surfaced and fixed real bugs, including PHP's context circular-detection, which is rebuilt to be reference-aware (`8b14f11`)
- **Database adapters** (ADR-0044). A real runner against SQLite, PostgreSQL, MySQL, MSSQL, and Firebird proved every adapter implements the same interface. PHP's `DatabaseAdapter` interface still required the removed `query`/`lastInsertId`/`error` methods and was missing `connect`/`getDatabaseType`/`autocommit` - both `CachedDatabase` and `Database` would have hard-fatalled at class load. `Database::executeMany()` now delegates once instead of looping through the facade (`1488143`)

### Bug fixes

- A route path containing a literal parenthesis, like `/products/(sale)`, now matches correctly everywhere. Python and Ruby were already correct; PHP and Node compiled the literal characters as regex syntax (`d12e5d8`)
- The built-in server's first-time session cookie is emitted correctly now. `emitSessionCookie()` branched on `headers_sent()`, which is never true under `Tina4\Server`'s raw socket, so a first-time login through `tina4 serve` silently produced no `Set-Cookie` header and session auth quietly failed. A new `Response::$rawSocket` flag (kept separate from the `testing` flag, which would also have broken SSE streaming) fixes it: `emitSessionCookie()` now checks `headers_sent() || isTesting() || isRawSocket()` (`d12e5d8`)

### Possible breaking

Read these before you upgrade. Every entry here is a security, parity, or
correctness fix, none is a change made for its own sake.

- **`$request->params` is route-params-only.** Read query-string values from `$request->query` and body values from `$request->body`. This is the single largest behaviour change in the release.
- **Security headers, including CSP, emit by default.** An app depending on inline scripts or a third-party CDN needs `TINA4_CSP` to relax the policy.
- **`TINA4_CSRF=true` now actually attaches the CSRF middleware.** If you set it and never noticed CSRF enforcement, it enforces now.
- **A blank `TINA4_SECRET` fails closed.** Set a real secret; the framework no longer falls back to a guessable public default.
- **The dev server binds `127.0.0.1` by default.** Set `TINA4_HOST=0.0.0.0` to expose it on your network.
- **An unparseable Mongo WHERE now raises instead of matching everything.** Add an explicit WHERE, or call `truncate()`.
- **`App::background()` returns a handle, not `$this`.** Split a chained call into two separate calls.
- **`datetime` name-inference is anchored.** A column that only substring-matched a datetime-ish name needs an explicit `\DateTime` property or a `*_at`/`*_date`/`*_time` name.
- **Validation messages changed wording**, including the dropped colon after a field name.
- **`create_table()` adds `is_deleted` for a soft-delete model automatically.** A model that already declares the column is unaffected.
- **The imperative `hasMany` no longer caps at 100 rows.** A caller relying on the old truncation now gets every row.
- **`?limit`/`?per_page` caps at 100.** A client can no longer request the whole table in one page.
- **AutoCrud returns `422`, not `500`, on invalid input**, and never accepts `is_deleted` or a client-supplied primary key in the write body.
- **The static-file `ETag` format changed**, so every cache revalidates once on upgrade.
- **`new Server()`'s default port changes from 7146 to 7145.** Only affects a direct no-argument construct.
- **The inline testing descriptors are renamed** `assert*` to `expect*`, and `Testing::discover()` no longer uses `eval` or scans outside the tests directory.

### Coming in 3.13.100

Frond's compiler, extensibility, auto-escaping, sandboxing, and caching work
(features 48 through 60) is deferred to the 3.13.100 fast-follow, alongside a
refreshed Carbonah benchmark harness and a configurable database column-name
casing option.

## v3.13.98 (2026-08-11) - Skills discipline

A maintenance release. No API changed, and no behaviour changed in your app.

The bundled AI coding skills - the ones that install with
`curl -fsSL https://tina4.com/install-skills.sh | sh` - moved onto one shared
plan discipline. A plan file has one format (Scope, Tests, Bugs, Commits), and a
checkbox is ticked only when the work is verified green at HEAD, never on a
claim. That keeps an agent's plan file honest, so it always reflects what
actually shipped.

The framework package also shed internal dead weight: duplicate design-system
source files that were never compiled or served at runtime. Nothing your code
imports or renders changed.

Nothing to upgrade. If you use the Tina4 AI skills, re-run the installer.

## v3.13.97 (2026-08-07) - Behaviour corrections

A small bug-fix release on the road to **3.14 stable**. No new methods, no
renames. Four behaviours come back into line with the Python reference.
`forceDelete()` removes the row instead of throwing. A destroyed session stays
destroyed. DocStore's `distinct()` counts two equal dates as one. And the queue
tests that guard all of this can no longer pass while the code is broken.

### ORM

- `forceDelete()` removes the row. It referenced an undefined `$whereParams`, so the `:id` never bound and the call threw a `TypeError` instead of deleting anything. It binds the id and deletes now (`91c33b5a`)

### Sessions

- `destroy()` no longer resurrects. A `set()` then `save()` after `destroy()` re-created the session under the id you just destroyed. `destroy()` clears the session id now, so a later `save()` writes nothing (`146b5088`)

### DocStore

- `distinct()` dedups by value. It compared non-ObjectId values by object identity, so two equal `DateTime` values came back as separate rows. It compares by value now, and equal dates collapse to one (`198b18bb`)

### Under the hood

- The broker queue already refused `clear()` and `purge()` by name. A real RabbitMQ test now locks that refusal so it cannot regress (`d2e66ebd`)
- The queue-invariant tests were hiding a ghost. A `$this->fail()` inside a `catch (\RuntimeException)` was swallowed, because PHPUnit's `AssertionFailedError` extends `\RuntimeException`, so a test stayed green even after the code stopped refusing. The asserts moved outside the catch, and a mutation run proves they fail when the guard is gone (`f1ff3331`)

### Possible breaking

- **`forceDelete()` now removes the row.** It threw a `TypeError` and deleted nothing before. Code that caught that error and assumed the row survived will find it gone. That was the bug.
- **A destroyed session no longer accepts a write.** A `set()` plus `save()` after `destroy()` used to re-create the session under the old id; it writes nothing now. Save before you destroy, or destroy last.

## v3.13.96 (2026-08-07) - One paginate envelope, one message shape

Another step toward **3.14 stable**, and the theme is still parity: the same
call means the same thing in Python, PHP, Ruby and Node. This release settles
two subsystems that had drifted into four shapes. Pagination returns one
envelope of seven keys with a true total. The Messenger IMAP path returns one
message shape, addresses mail by a real IMAP UID, and hands back attachments
you can write straight to disk. Some of these are behaviour changes, so read
"Possible breaking" at the end before you upgrade.

### Pagination

- `toPaginate()` takes no arguments and reads every field from the query that ran; pass one and it throws (`80257ecf`)
- The envelope is exactly seven snake_case keys: `records`, `total`, `page`, `per_page`, `total_pages`, `limit`, `offset` (`80257ecf`)
- `total` is a true `COUNT(*)` for the filter, never the page's row count (`80257ecf`)
- The AutoCrud REST list endpoint returns the same seven keys (`51b54018`)

```php
// Fetch the page you want, then describe it. No arguments.
$result = $db->fetch("SELECT * FROM orders", [], 20, 40);   // 20 per page, page 3
return $response->json($result->toPaginate());
// ["records" => [...], "total" => 250, "page" => 3, "per_page" => 20,
//  "total_pages" => 13, "limit" => 20, "offset" => 40]
```

### Messenger

- `send()` returns `{success, message, id}` on both paths, with `id` populated from a real `Message-ID` header (`48a7e6db`)
- `inbox()` and `search()` items are exactly `{uid, subject, from, to, date, snippet, seen}`: `to` was added, `msgno`, `flagged` and `size` were dropped, `date` is ISO-8601, and `snippet` is decoded plain text (`48a7e6db`)
- `read()` returns exactly the ten canonical keys `{uid, subject, from, to, cc, date, body_text, body_html, attachments, headers}`. The PHP-only extras `msgno`, `message_id`, `seen` and `flagged` are gone; read the Message-ID from `headers` (#70)
- IMAP authenticated to the SMTP account before and could return the wrong mailbox. Credentials are separate now: `TINA4_MAIL_IMAP_USERNAME` / `TINA4_MAIL_IMAP_PASSWORD` (falling back to the SMTP pair), plus `imapUsername` / `imapPassword` and an `imapEncryption` constructor parameter (`48a7e6db`)
- New methods: `markUnread()`, `sendTemplate()` (renders a Frond template) and `delete()` (`48a7e6db`)
- `read()` folds each attachment's decoded bytes into `attachments[i]["content"]`, so an attachment downloads straight from `read()` (`1abb1b43`)

### Swagger

- `servers[0].url` defaults to `/`, not `http://localhost:7145`, and `info.description` defaults to an empty string (`8adb0256`)
- `components.schemas` carries a `required` array derived from column nullability; `info.contact` emits `name` and `url`, not only `email` (`8adb0256`)
- Framework-internal routes are excluded by one shared list, so PHP no longer publishes ten of its own service routes (`8adb0256`)
- `operationId` keeps a path's leading underscores, so `/__health` and `/health` stay distinct (`8adb0256`)

### Migrations

- `code` is the canonical kind for a code migration, the same word in all four frameworks. An unknown kind throws and names the valid ones (`f0e76dda`)

### Server

- An oversized request body answers `413`, not `500` (`8a4c3793`)
- `TINA4_PORT` is the port variable and wins; bare `PORT` still works but is deprecated and goes in 3.14 (`5b73b40a`)

### Build and skills

- The framework SCSS compilers are gone; the `tina4` Rust CLI owns SCSS now (`be86c157`)
- tina4-css is pinned to one artefact and one URL (`21858bcb`)
- The skills point at the ADRs and make `tina4 metrics`, Carbonah and mcp.tina4.com the lean, green, grounded workflow (`a2827203`)

### Proven in all four

The Messenger, Swagger and pagination behaviours are locked by machine-checked
contract suites that run against real services in every framework: a live
GreenMail server for the mailbox, a real 250-row SQLite table for pagination.
No mocks.

### Possible breaking

Read these before you upgrade. Each affects an app that relied on the old shape:

- **`toPaginate()` takes no arguments.** The old `toPaginate(page, perPage)` form throws. Fetch the page, then call `toPaginate()`.
- **`total` is the true count.** It was the page's row count in some frameworks; it is now a `COUNT(*)` for the filter. Use `count($records)` for the page size.
- **The paginate envelope is seven keys.** A reader of the dropped alias keys must move to the seven canonical keys.
- **`inbox()` and `read()` changed keys.** `inbox()` dropped `msgno`, `flagged` and `size` and added `to`; `read()` returns exactly ten keys, dropping `msgno`, `message_id`, `seen` and `flagged`; dates are ISO-8601. Read the Message-ID from `headers`, and use `uid` (never the removed `msgno`) to address a message.
- **Swagger defaults moved.** `servers[0].url` is `/`, `info.description` is empty. `TINA4_SWAGGER_SERVERS` and `TINA4_SWAGGER_DESCRIPTION` still override.
- **An unknown migration kind throws** instead of being ignored.
- **The framework no longer compiles SCSS.** Use the `tina4` Rust CLI.


## v3.13.95 (2026-08-06) - Preparing for the 3.14 stable release

One of several releases still to come before **3.14 stable**. The theme is
parity: the same call now means the same thing in Python, PHP, Ruby and Node.
Method shapes and inputs are unchanged - this is bug fixes, optimizations, and
a much harder test suite behind them. See "Possible breaking" at the end for
the handful of behaviour corrections that could affect an app relying on the
old, wrong result.

### Queues

- Queue operations act on the backend you configured, not the local file store (`04da2b54`)
- The dev dashboard queue panel lists the store it counts (`ef8bfae8`)
- The AMQP vhost is read as the path segment (`769923e6`)

### Logging

- One logger format, file layout and input contract across all four (`6ba736ac`)
- Text is the default format; `production` no longer picks it for you (`544bb606`)
- The logger no longer needs `ext-mbstring`, and no longer masks the real error (`10355d5f`)
- No unguarded `mb_*` calls anywhere; string handling extracted to `Tina4\Str` (`d1ade9ab`, `9780525e`)
- An explicit argument beats the environment, which beats the default (`f6aab60a`)

### Databases

- Every connect is bounded by `TINA4_DATABASE_CONNECT_TIMEOUT`, default 10s; `0` waits forever (`5ee2d5f2`)
- `count()` returns the true total, not the last page's row count (`0514d131`)
- `toPaginate` reports the page it is on (`0d638532`)
- `update()` matches the primary key in data case-insensitively (`0e3ccb72`)
- Firebird: parameterised statements no longer hold the table for the process lifetime (`f956edcb`, `05da26c0`)
- Firebird: one abandoned adapter no longer kills every other connection (`cfd4a761`)
- Firebird: a column name is folded back only when Firebird folded it (`4fccb9aa`)
- Firebird: `tableExists` matches either spelling Firebird may have stored (`2c7fc50d`)

### Sessions

- `TINA4_SESSION_REDIS_PREFIX` and `_VALKEY_PREFIX` are honoured (`b532ce91`)
- `TINA4_SESSION_MONGO_COLLECTION` is honoured (`605a1fe3`)

### PHP production runtimes

- `tina4 deploy docker --runtime cli|fpm|swoole` writes a working image and its companion files for each
- The Swoole integration works: request-type detection matched a PSR-7 shape before the Swoole one (`77942157`)
- The development server serves each request in its own process on Linux and macOS (`b93f5f94`, `b55a8683`)

### Local by default, production by environment variable

The document store runs on a local SQLite file with no configuration and no
services, and becomes a real MongoDB collection when you set one environment
variable. The call sites are identical either way. The same shape holds across
the framework: SQLite is the default database, the queue is file-backed until
you point it at a broker, and the cache is in-memory until you give it a URL.

### Bulk insert

Pass a list of rows to `insert()` and the framework builds one prepared
statement and runs it inside a single transaction on a single connection,
instead of a round trip per row. Same call in all four languages.

```php
$db->insert("orders", [
    ["customer_id" => 1, "total" => 9.99],
    ["customer_id" => 2, "total" => 14.50],
    ["customer_id" => 3, "total" => 22.00],
]);
```

### Tooling

The `tina4` CLI reached 3.8.67 over this cycle:

- `tina4 init` now wires the project up rather than printing instructions for it
- `tina4 deploy docker` gained `--runtime cli|fpm|swoole` for PHP
- The skills installer worked on macOS but installed nothing on Debian/Ubuntu. Fixed
- Skills install for Codex as well as Claude
- `tina4 metrics` gained cross-file duplication detection, Rust support, and now refuses a file it cannot parse instead of scoring it
- `tina4 serve` no longer opens a duplicate browser tab

The documentation site you are reading runs on **tina4press**, our own
zero-Vue static site generator built on tina4-js. 271 pages, no framework
runtime on the page.

### Possible breaking

Method shapes and inputs did not change. These are behaviour corrections, so
they only affect an application that depended on the previous, incorrect
result:

- **`count()` in Ruby and Node** returned the number of rows the last page
  produced. It now returns the true total. Code that treated it as a page size
  will see a different number.
- **The AMQP vhost** was read as `"/"` plus the path segment, so
  `amqp://host/production` looked for `//production`. If you worked around this
  by naming your vhost with a leading slash, remove it.
- **Configuration precedence.** An explicit argument now beats the environment.
  If you both set `TINA4_LOG_DIR` and passed a directory to `configure()`, the
  code now wins. Setting only one is unaffected. Ruby deployments that read
  `tina4.log` from the project root should read `logs/tina4.log`.
- **The Mongo session database default in Node** is now `tina4`, matching the
  other three. Set it explicitly if you relied on the old default.
- **An unknown connection scheme, or an unknown `TINA4_SESSION_BACKEND`,**
  raises instead of silently falling back to SQLite or to file sessions.
- **A missing MongoDB driver** raises rather than falling through.

## v3.13.94 (2026-07-29) - A write with no filter is an error

`update()` and `delete()` with no WHERE clause used to be accepted. Two of the
four frameworks then wrote every row in the table. The other two changed nothing
and said they had succeeded. Neither answer is a write, and neither told you
which one you got.

An unfiltered write now refuses to run and names what is missing. `truncate()` is
the explicit spelling for the case where you really did mean every row.

**Breaking.** Read the migration note below before upgrading.

### The write path (BREAKING)

A write needs a target. `update(table, data)` with no filter now takes the primary
key out of `data` and uses it as the WHERE clause. With neither a filter nor the
complete primary key, it raises and names the columns it wanted. `delete(table)`
with no filter raises too. `truncate(table)` is the whole-table spelling, and it
always was.

A failed write raises rather than returning a falsy result the caller never
inspected.

Primary keys are read as a LIST, because a key can span several columns and every
one of them belongs in the WHERE. Match a composite key on its first column alone
and you hit every row that shares that value: the same data-loss shape the fix
exists to prevent. Two of the four SQLite drivers had a second bug underneath that
one. `PRAGMA table_info` returns `pk` as the 1-BASED POSITION within the key, not
a boolean, so a composite key reports `pk=1, pk=2`. Code that tested `pk == 1` saw
a key one column wide and truncated the rest.

**Migration.** Two changes to make, both mechanical:

1. An `update()` that relied on the primary key travelling inside `data` still
   works, and now works on composite keys. An `update()` with neither a filter nor
   a full primary key was already broken. Add the filter.
2. Replace a deliberate delete-everything with `truncate(table)`.

Nothing else in the write path moved. A filtered write behaves as it did before.

### The Frond sandbox revokes capability, it does not skip a step

`sandbox()` filtered the tag and filter lists but let a denied name fall through
to the default path, so a template could still reach an escape filter it was never
granted. A denied filter cannot confer safety now, and the tag gate collapsed to
one check at dispatch instead of several that could disagree.

The shared render corpus grew from 72 cases to 84, covering `|safe` and `|escape`.
It is one committed fixture with one answer key, byte-identical across all four
frameworks, so a divergence is a failing test rather than a discovery six months
later.

### Messenger: one name, one signature

The dev branch and the send branch had drifted into two shapes of the same method,
and capture keyed off debug mode rather than whether a transport was available.
One signature behind one name now, and capture follows availability.

### Base images that boot

No CI had ever built or run a base image. Two of the four had therefore never
served a request at all, and the two that did boot were each wrong in their own
way. `docker run` is a supported entry point, so all four are now gated in CI on
Docker Hub, on `/health`, and on the version they actually serve.

The `FROM` to `COPY` recipe for adding your own database driver is documented in
all four image headers, and in one case that documented line did not work until
this release. An install instruction nobody runs is a claim, not a feature.

### Frond, measured against the engines it replaces

The benchmark page carried seven categories and none of them timed a template.
That absence flattered us, because template rendering is the one axis where Frond
competes head-on with the engine it replaced. It is a headline category now, and
the numbers are not kind.

Every engine renders the same page: a 20-row product list with a loop, an index,
an even/odd class, an uppercase filter, two-decimal money, and a conditional
footer. Output is compared byte for byte and proven identical before any timing
counts, so nothing here is a strawman.

Frond loses in all four languages, on its own compiled path rather than the
interpreter fallback. The competition compiles a template to code the host runtime
optimises. Frond walks a tree and calls back into engine primitives per hole. What
Frond buys is the zero in the dependency column, and one template language that
renders the same across four runtimes.

The per-language multiples are in each framework's own note below. Publishing them
costs us the comparison and buys the reader a real number.

### Also in this release

MQTT test infrastructure locks its password file to `0600` and the broker's own
user, so a run cannot leave a world-readable credential behind.

### PHP specifics

`update()` with no filter appended no WHERE and overwrote every row. `delete()`
with no filter removed every row in silence. PHP was already ahead on two of the
five points, and those are locked in by tests now rather than left implicit: a
failed write raises `DatabaseException`, and `writeResult(withLastId: false)`
already kept `lastId` null on update and delete. `update()` also accepts an array
filter as well as a string, matching `delete()` and the other three.

`getColumns()` already read composite keys correctly, so PHP needed no driver fix.

PHP has no `ext-rdkafka` path, so the socket client is the only Kafka client PHP
has, and the queue backend did not work against a Kafka 4.x broker at all.

The base image never booted, and the three defects sat one per layer, each
reachable only after fixing the one above it. The vendored autoloader described a
different project and replaced the one composer had just generated. The demo seeded
its data before `App::start()` had discovered the models. Composer ran its
optimised dump against an empty directory. A fourth defect hid all of it:
`.dockerignore` was itself ignored, so an earlier fix shipped nowhere.

Running `index.php` directly now points at `tina4 serve` instead of failing without
explanation. The test suite no longer leaks the `php -S` fixture servers that made
a piped run hang long after PHPUnit had finished, and a failed PostgreSQL connect
says what libpq said instead of dereferencing a null handle.

**Frond:** 3.70x slower than Twig and 2.92x slower than Blade on identical output,
with `FrondCompiler` engaged. Production mode buys little.


## v3.13.92 (2026-07-27) - HS512 no longer rejects every token you mint

Set `TINA4_JWT_ALGORITHM=HS512` and your application locked everyone out. Not
some users. Every token, on every request, including the one `Auth::getToken()`
had minted a millisecond earlier.

Three reported issues sit behind this release, one shared contract, all four
frameworks. PHP carried the worst of it.

### HS384 and HS512 rejected every token (Fixed)

`Auth::validToken()` branched on `HS256`, branched on `RS256`, and fell through
to `null` for anything else. Two of the four documented values of
`TINA4_JWT_ALGORITHM` produced a total authentication outage, and the only
evidence was a 401 with nothing behind it.

Verification now looks the digest up instead of branching, so the whole HMAC
family verifies. This is the most serious item in the release: a variable the
framework told you to set could take your login page down.

### The header names the algorithm that signed (php#187)

`Auth::sign()` hardcoded `sha256`. A token advertising HS512 in its header
carried a 32-byte HMAC-SHA256 signature where the header promised 64. Any
verifier that reads the header and computes what it names got different bytes and
rejected the token.

The digest now comes from a lookup keyed by the configured algorithm, so the
`alg` in the header is always the one that produced the signature. HS256, HS384
and HS512 all sign and verify through `hash_hmac`, with nothing new installed.

The assertion that catches this measures the signature's byte length: 32, 48, 64.
Comparing one algorithm's token against another's proves nothing, because the
header is part of the signing input, so two tokens differ either way.

`RS256` is unchanged and still works here. PHP has ext-openssl and Node has
`node:crypto`, so RSA signing costs those two nothing. Python and Ruby would need
a third-party package, and the core takes no dependencies, so `RS256` is a
documented PHP and Node extra rather than part of the cross-framework contract.
The other two are not getting it.

### nbf is enforced, with 60 seconds of leeway (php#187)

A token stamped not-valid-until-noon was accepted at nine. `validToken()` checked
`exp` and walked straight past `nbf`.

It now refuses a post-dated token until its `nbf` arrives, and accepts one up to
`Auth::JWT_LEEWAY_SECONDS` early. RFC 7519 allows a small leeway, and without one
a token minted on a host a second ahead is rejected for nothing at all.

A token carrying no `nbf` is unconstrained, which is what keeps this
non-breaking for every token already in circulation. `getToken()` does not stamp
one, matching Python and Node. Ruby used to, and no longer does, so all four now
issue the same claims.

### The header cannot choose the verifier

`validToken()` now rejects a token whose header names any algorithm other than
the configured one, `alg: "none"` included, before it spends a single HMAC. The
header used to be ignored entirely during verification.

This closed no live hole. Every framework already verified with its own
configured algorithm and never read the header to pick one, so a forged header
changed the signing input and broke the signature anyway. What the check buys is
parity with Ruby, which always had it, an exit before the wasted work, and a test
that fails the day someone refactors `validToken()` into trusting `alg` from the
header. That mistake has its own CVE list. Now it has a test here.

### authenticateRequest forwards its algorithm

`Auth::authenticateRequest()` accepted a `$algorithm` argument and dropped it on
the floor, so a caller asking for a particular algorithm silently got the
environment's. It is forwarded now, and its default changed from `'HS256'` to
`null` so environment resolution applies. Passing `'HS256'` explicitly behaves
exactly as before.

### A misconfigured algorithm throws (Breaking)

`TINA4_JWT_ALGORITHM=HS-256` used to be swallowed. The typo went into the header,
`sign()` produced an HMAC-SHA256 signature anyway, and `validToken()` then failed
to recognise the algorithm and rejected every token. A one-character mistake in a
deployment variable read as a silent 401 forever.

`resolveAlgorithm()` now throws an `\InvalidArgumentException` naming the
variable and the values it accepts: `HS256`, `HS384`, `HS512`, `RS256`. A
deployment error announces itself instead of impersonating a bad password.

A malformed or forged token still returns `null`, exactly as before. Only the
configuration error escapes.

**Migration:** set `TINA4_JWT_ALGORITHM` to one of the four supported values, or
leave it unset for the HS256 default. A value that used to be swallowed now stops
the first token operation and tells you why.

### The tests that hold it

Thirty-five tests, a positive and a negative case per issue, real `Auth`, real
`hash_hmac`, real OpenSSL key pairs, no doubles anywhere. Each was reverted
against the old code and watched to fail: forcing every HMAC algorithm back to
`sha256` fails six digest assertions. Full suite on macOS with PHP 8.5.7 and
PHPUnit 11.5.55: 4,311 tests, 12,704 assertions, zero failures.

## v3.13.91 (2026-07-27) - The offenders list finally points at code worth fixing

`tina4 metrics` ranked `public/js/frond.js` as the worst code in the framework,
at cyclomatic complexity 191. Second place went to `register_dev_tools` at 139.
Neither number was real. The first belongs to a file wrapped in one anonymous
function. The second belongs to a registrar that declares twenty small handlers
inside itself.

Both scores were the same arithmetic mistake, and it had been in every framework
since the metrics module shipped.

### A function is no longer charged for the functions inside it

Complexity was measured across a function's whole span. A branch inside a nested
function landed on that function and on every function wrapping it. Count the
same branch twice, three times, four, once per level of nesting.

The deeper the nesting, the worse the lie:

```python
def outer(a):
    def inner1(x):
        if x: return 1
        if x > 2: return 2
        return 3
    def inner2(y):
        if y: return 1
        if y > 2: return 2
        return 3
    return inner1(a) + inner2(a)
```

`outer` branches on nothing. It scored 5. It now scores 1, and each inner keeps
its own 3. The branches moved to where they belong. None went missing.

Python and the Rust engine walk a real syntax tree, so they stop descending at a
nested function or class. PHP, Ruby and Node scan text, where that surgery would
be three risky rewrites. They apply an identity instead:

```
own(F) = raw(F) - sum over direct children C of (raw(C) - 1)
```

A raw score is 1 plus every decision in the span, so `raw - 1` is the total
decision count of a whole subtree. Subtract that for each direct child and what
remains is the function's own work. It needs only the line and LOC each extractor
already reports.

Closures, blocks, lambdas and arrow functions stay exactly where they are. None
of them appear in the function list, so nothing subtracts them, and their
decisions remain with the function that contains them.

**Breaking:** every complexity number drops, and so does every file total. A
`tina4 metrics --fail-on` gate that failed on an inflated score may now pass. Run
the gate once before you trust the old threshold, and lower it if the inflation
was holding your ceiling up.

### Ruby complexity was double what it should have been

In the tree-sitter Ruby grammar, `if`, `unless`, `while`, `when` and `rescue`
name two things: the construct, and the keyword token inside it. The engine
matched on the name alone, so it counted both.

`return 1 if y` scored 3. It has one branch.

Every Ruby number the engine produced came out at roughly double. The fix ignores
anonymous nodes, which is what a bare keyword token is. The engine and
`metrics.rb` now agree on the same file, method for method.

### LOC means one thing again

Every framework counted file LOC as code lines, skipping blanks and comments.
Every framework counted function LOC as a raw line span. One word, two units,
sitting side by side in the same payload.

The dashboard sized its bubbles in one unit and printed its function table in the
other. A function documented with care looked bigger than a function with no
comments at all.

Each language now has one definition of a code line, shared by both levels, so
they cannot drift apart again. `Swagger.generate` reports 167 lines in Python and
167 in the Rust engine, which is the first time two implementations have been
asked the same question and given the same answer.

Fixing it in PHP surfaced a third bug. A bare `}` is a token with no line number,
so the scan for a function's last line landed on the whitespace before it. Every
PHP function was one line short. That line is back.

Nothing but the dashboard reads function LOC. Violations and the maintainability
index both use file LOC, which was right all along, so no threshold moves.

### The dev dashboard reads the coupling it is given

The bubble chart now uses the numbers the engine resolves. Files that everything
depends on drift to the centre. A ring around each bubble runs blue for stable
and amber for unstable. Hovering prints the real figures behind them.

The chart draws none of this unless the coupling actually resolved. The older
metrics modules never mapped an import to a file, so they reported zero
dependents for everything and an instability of exactly 1.0. Drawing that would
paint every ring at maximum instability, which is a confident lie, so the chart
leaves those channels dark instead.

Thirty-three regression tests hold all of it in place across the four frameworks,
and seven more in the engine. Each was run against the old code first and watched
to fail. A test that has never failed has never proved anything.

## v3.13.90 (2026-07-27) - A scaffolded model and its migration finally agree

`tina4 generate crud Todo` wrote a model that declared a `name` column and a
migration that never created it. The first write died:

```
table todo has no column named name
```

This sits on the path https://tina4.com/llms.txt hands to AI assistants, so the
documented way to stand up a REST API returned a 500 on its first POST.

### One default, defined once (php#186, ruby#33, nodejs#38)

The default field set lived inside the model template. Other generators each
carried their own copy, and the migration builder had none, so it built the
table from an empty field list: `id` and `created_at`, nothing else. The default
now lives in a single constant that flows into the model, the migration, the
form, the view and the co-emitted test alike.

Ruby hid a second trap. An empty array is truthy in Ruby, so
`fields_override || parse_fields(...)` short-circuited to the empty array and
the fallback never fired. That check now tests for content, not truthiness.

Python shipped this fix in 3.13.89 and missed one generator: the form kept its
own inline copy of the default. The output matches while the default happens to
be `name`, and diverges the moment it changes, at which point the form renders
an input for a column the table does not have. Fixed, with a source invariant
that fails if any generator restates the literal again.

### A failed write no longer reports success

The generated create and update routes serialised their result without checking
it. `create()` and `save()` report failure by return value; they do not raise.
In Node a failed insert therefore returned HTTP 201 carrying unsaved data. In
Ruby it surfaced as a NoMethodError on `false` and buried the real cause. Both
now check the result and return 400 with a clear message. PHP already checked,
and a test pins that behaviour in place.

Every generator test in all four frameworks passed `--fields` explicitly, which
is why one bug survived in four languages. Each framework now exercises the
no-fields path and asserts that every field the model declares reaches the
migration, ending with a real write against a real database.

## v3.13.89 (2026-07-27) - A typo'd tag no longer renders what it was hiding

Two Frond bugs, both present identically in all four frameworks since v3, both
compatibility gaps against Twig and Jinja2. One of them was quietly showing
people content that was supposed to be gated.

### An unknown tag raises instead of leaking its body (Breaking, Security)

Look at this template and decide what a visitor sees:

```html
{% iff user.is_admin %}
    <a href="/admin">Admin console</a>
{% endiff %}
```

Everyone. `iff` is a typo, and Frond did not recognise it, so the tag rendered
nothing and its body rendered as ordinary content. The admin link went to every
visitor. Worse than a broken page: the template reads as guarded, so a reviewer
scrolling past sees a check that is not there.

<div v-pre>

The same shape hid behind any misspelling. `{% ifff %}`, `{% unles %}`,
`{% i %}`, a tag copied from another engine. Each one silently removed its own
condition.

</div>

An unrecognised tag now raises, naming it and listing what Frond does know:

```
Frond: unknown tag "iff" -- known tags are: autoescape, block, cache, extends,
for, from, if, import, include, live, macro, raw, set, spaceless
```

Frond has no plugin system for tags, so an unrecognised name is always a typo,
never an extension. Twig and Jinja2 both raise on one. Frond now does too.

Two things deliberately still render nothing. A stray terminator, an
<div v-pre>

`{% endif %}` with no `{% if %}`, and an empty `{%  %}`. Neither has a body, so
neither can expose anything, and both have always been silent.

</div>

**What to do:** run your templates once. A typo'd tag now fails on the page that
contains it, which is where you want to find it.

### set works as a block (Fixed)

```html
{% set badge %}
    <span class="badge">{{ order.status|upper }}</span>
{% endset %}

<td>{{ badge }}</td>
<td class="mobile-only">{{ badge }}</td>
```

That is core syntax in both Twig and Jinja2, and until now it did the wrong
thing in all four frameworks: the body printed inline where the block stood, and
<div v-pre>

the variable was never bound. `{% set g %}Hello{% endset %}[{{ g }}]` rendered
`Hello[]` instead of `[Hello]`.

</div>

It captures now. The captured value is marked safe, so markup you wrote in the
body renders as markup rather than as escaped angle brackets, matching both
reference engines. A value interpolated into the body is still escaped on the way
in, which is the right place for it: the escaping happens once, where the
untrusted value enters.

Blocks nest, and a loop inside the body renders into the capture rather than to
the page:

```html
{% set rows %}{% for i in items %}<li>{{ i }}</li>{% endfor %}{% endset %}
<ul>{{ rows }}</ul>
```

One rule decides which form you get: an `=` anywhere in the tag means
<div v-pre>

assignment. So `{% set label = "a = b" %}` stays an assignment and is never read
as a block. The inline form is untouched.

</div>

### The expression corpus grew to 82

Three entries cover the block form: a plain capture, a capture that must not be
double-escaped, and an inline `set` whose value contains an `=`. The unknown-tag
rule is locked by named tests in each framework rather than the corpus, because
the corpus compares rendered output and this one raises.

## v3.13.88 (2026-07-27) - json_encode gives you JSON again

3.13.87 HTML-escaped the `json_encode` filter in all four frameworks. That was
wrong, and this release reverts it.

Entity-encoded JSON is not JSON. `{&quot;a&quot;:1}` inside a `<script>` block
is a SyntaxError, and a script block is most of what the filter is for. One
change broke all four languages at once.

The same pass fixed a bug that had been there far longer: a value JSON cannot
represent used to escape as itself, or as nothing at all.

### json_encode emits JSON, not entities (Breaking, reverts 3.13.87)

<div v-pre>

`{{ product | json_encode }}` renders `{"id":1,"name":"Widget"}` again. Put it
straight into a script block:

</div>

```html
<script>
    const product = {{ product | json_encode }};
</script>
```

The output is still safe on the page. Frond escapes the four characters that can
break out of HTML, as JSON unicode escapes rather than entities. A `</script>`
inside a string arrives as `\u003c/script\u003e` and cannot close the block
early. A single quote becomes `\u0027`, so the value also drops into a
single-quoted attribute untouched:

```html
<div data-product='{{ product | json_encode }}'>
```

Use single quotes there. JSON carries its own double quotes, so a double-quoted
attribute needs `| e` on top. This is the model Jinja2 uses for `tojson`, and it
is why the result is marked safe.

`| raw` after `json_encode` is now a no-op. If you added one for 3.13.87 you can
delete it, and nothing breaks if you leave it.

### A value JSON cannot represent becomes null (Fixed)

Reported as tina4-php#184 by justin-k-bruce, who hit it in production: two
infinite sort keys in a 657-row grid blanked the whole screen.

JSON has no Infinity and no NaN. All four frameworks handled that differently
and all four were wrong. Python wrote a bare `Infinity`, which no parser reads.
PHP's `json_encode` returned false, which arrived as an empty string, so the
payload vanished with no error anywhere. Ruby fell back to Ruby inspect output.
Only Node.js already did the right thing.

Every framework now writes `null`, which is what `JSON.stringify` has always
produced and the only answer the grammar allows:

```html
{{ readings | json_encode }}
```

```html
{"low":1.5,"high":null}
```

The rule behind it is wider than one value type. This filter never returns an
empty string and never returns a token that would fail to parse. A payload
always arrives, in the worst case as `null`. An empty script assignment is at
least a loud error; a silently wrong one is not.

Two smaller differences went with it. Forward slashes stay unescaped, so `a/b`
no longer comes back as `a\/b` from PHP. Non-ASCII text stays raw, so `cafe`
with an accent is itself rather than a `\u00e9` escape from Python.

### to_json and tojson are the same filter

All three names now share one serializer. They cannot drift apart again.

The `to_json` indent argument is gone. PHP's pretty printer has a fixed
four-space indent and cannot honour an arbitrary width, so supporting the
argument in three frameworks and not the fourth broke byte parity on the one
filter whose entire job is a wire format.

### The expression corpus grew to 79

The cross-framework expression fixture added seven entries: the json_encode
escape shape, a non-finite value, a NaN nested in an object, the `to_json`
alias, a filter pipe feeding a `~` concatenation, that same expression inside a
ternary, and `number_format` with locale separators.

The last three close tina4-php#170 and tina4-php#171. Both were reported against
3.13.68 and both were already fixed by the 3.13.87 expression work; they are
locked in now so they cannot come back.

### What to change in your templates

Grep for `json_encode`. Three cases:

- Inside a `<script>` block: nothing to do. It works again.
- Inside a single-quoted attribute: nothing to do.
- Inside a double-quoted attribute: add `| e`.

## v3.13.87 (2026-07-27) - Frond expressions agree in all four frameworks

Frond has always been described as one template language with four
implementations. That was an assumption. Nobody had ever measured it.

So we measured it. Seventy-two expressions covering filters, operators,
ternaries, null coalescing, concatenation, comparisons, math precedence, missing
values, dotted paths, arrays, hashes, escaping and filter chains, rendered
through Python, PHP, Ruby and Node.js against one identical dataset. Eleven of
the seventy-two disagreed.

All eleven are fixed. Every framework now renders all seventy-two identically.

The corpus is no longer a one-off script. It ships as a test fixture in all four
repositories, byte for byte identical, with a single shared answer key. If one
framework drifts, its own suite turns red while the other three stay green, and
the failure names the expression. Changing the contract on purpose now means
changing the answer key in four repositories in the same change, which is the
point.

### Booleans print as true or false (Breaking)

PHP used to print `1` for true and an **empty string** for false. It now prints
`true` and `false`.

The empty string was the real problem. A template printing a false boolean
showed nothing at all, which reads as a missing value rather than a false one.
Nobody notices a blank where a `false` belongs.

The old behaviour was Twig faithful, and defensible in isolation. It stopped
being defensible once the four frameworks were compared side by side: Python
printed `True`, Ruby printed two different things depending on where the value
came from, and Node.js already printed `true`. Lowercase won because it is the
only form usable directly in HTML and JavaScript.

Two things to check in your templates. A test against the rendered `1` now sees
`true`. And a false value that used to render as nothing now renders the word
`false`, so any layout that leaned on the blank output needs a conditional.

<div v-pre>

### {% import "file" as alias %} now works (New)

</div>

The alias import form rendered as nothing at all. The tag parsed, the macros were
<div v-pre>

never registered, and `{{ forms.button("Save") }}` produced an empty string with
no error and no warning. Only `{% from "file" import name %}` worked.

</div>

Both forms now work and behave identically. A dotted callee such as
`forms.button` is recognised as a macro call, and the macro registry is checked
before the dotted-object path so an aliased macro resolves.

### The not operator in output

<div v-pre>

PHP has always handled `{{ not user.active }}` correctly.

</div>

The note records that Python, Ruby and Node.js dropped the standalone form
entirely, rendering it as an empty string, and now match PHP.

### json_encode is HTML escaped (Breaking)

<div v-pre>

`{{ data | json_encode }}` used to return raw JSON. It is now escaped like any
other value, which is what Python, Ruby and Node.js have always done.

</div>

Escaping is the secure default. Raw JSON dropped into an HTML attribute closes
the attribute early and hands an attacker somewhere to write markup.

The `<script>` case is served by asking for it:

```html
<script>
    const product = {{ product | json_encode | raw }};
</script>
```

Putting `raw` at the call site keeps the decision visible. A reader can see which
JSON is escaped and which is not without opening the filter.

Grep your templates for `json_encode }}` and append `| raw` wherever the output
lands inside a `<script>` block. Attribute uses need no change: escaped is what
they always should have been.

### The gate that keeps this true

Every one of these bugs survived because each implementation looked correct on
its own. Reading the code four times would not have found them. Rendering the
same expression through all four and diffing the bytes found eleven in an
afternoon.

That diff is now a test. `frond_expression_corpus.txt` and
`frond_expression_expected.txt` live in every framework's test directory as
identical bytes, and every suite renders the corpus and compares against the
shared answer key. Alongside it sit named regression tests for each bug above,
each carrying the negative case that was failing before the fix.

One more thing worth naming, because it is a pattern rather than an incident.
Every boolean bug was a falsy guard: `|| ""`, `a[k] || a[k.to_sym]`,
`true ? '1' : ''`. In a template engine, "absent" and "false" are different
things, and code that conflates them prints nothing where it should print
something.


## v3.13.86 (2026-07-25) - Writes return a DatabaseResult

`$db->insert()`, `$db->update()`, and `$db->delete()` now return a `DatabaseResult`
instead of a bare `bool`. The object is truthy on success, so `if ($db->insert(...))`
still reads the same. What is new is the metadata it carries: `->affectedRows` on
every write, and `->lastId` after an insert.

This lines PHP up with the Python master and with Ruby and Node, so a write returns
a result object in every Tina4 language.

**Breaking:** code that tested the return against a strict `true`
(`=== true`, `assertSame(true, ...)`, `assertIsBool(...)`) no longer matches, because
the return is now an object. Read `->affectedRows` or `->lastId`, or keep a plain
truthiness check. A failed write still raises a `DatabaseException` rather than
returning `false`, so wrap writes in `try/catch` and never test for a falsy return.

The ORM is unaffected: `save()` uses its own insert path and `getLastId()`.


## v3.13.85 (2026-07-24) - The dev-admin bundle ships once
PHP already shipped a single `tina4-dev-admin.min.js`; this release adds the PHP
half of a four-framework gate that keeps it that way.

Python, Ruby and Node.js each carried `tina4-dev-admin.js` AND
`tina4-dev-admin.min.js` as byte-for-byte identical copies, referenced by
nothing: 0.92MB of dead weight in every install. Those duplicates are gone.

Nothing about the dashboard changes in any framework.

### A gate, so the duplicate cannot come back

Nothing compared the two files, which is how 0.92MB per package went unnoticed.
All four frameworks now test the shipped assets directly: the `.min.js` is
present, the unminified duplicate is absent, exactly one `tina4-dev-admin*.js`
exists (so a differently-named copy cannot slip through), and the surviving file
is the real bundle rather than a stub.

The Ruby half of this was quietly broken in a way worth naming. Two specs read
the unminified file behind a `skip ... unless File.exist?` guard. Deleting the
file would have turned both into silent skips: a green suite with two dead
assertions, and no signal that the asset had vanished. They now read the shipped
bundle with no skip guard, so a missing asset fails loudly. A skip that hides a
missing file is not a passing test.


## v3.13.84 (2026-07-24) - Every generated Dockerfile actually starts
`tina4 deploy docker` wrote Dockerfiles that could not run. Building each one for real found that of the eight Dockerfile generators in the stack (four templates in the `tina4` CLI, plus one inside each framework's own CLI), exactly one was correct.

The Python image is the clearest case. Its `CMD` was:

```
CMD ["python", "-m", "tina4_python.cli", "serve", "--production"]
```

`tina4_python/cli.py` used to be a module, and `python -m` is valid for a module. The v3 restructure replaced it with the package `tina4_python/cli/`, which has no `__main__.py`, so `-m` cannot execute it. Containers died on startup with "'tina4_python.cli' is a package and cannot be directly executed". The code moved; the hard-coded string in a different repo did not, and nothing tested the generated file.

Every generator now names an entry point that exists, and asks for production mode:

| language | CMD |
|---|---|
| Python | `tina4python serve --production` |
| PHP | `php vendor/bin/tina4php serve --host 0.0.0.0 --port 7145 --production` |
| Ruby | `bundle exec tina4ruby serve --production` |
| Node.js | `npx tina4nodejs serve --production` |

All four were verified by scaffolding a project, running `tina4 deploy docker`, building the image, and starting a container.

### `serve` no longer kills PID 1 (all four frameworks)

Before starting, the CLI reclaims the port from a stale dev server by reading `lsof -ti` and signalling what it finds. It never validated that output. Where `lsof` exists but prints a different shape, a non-numeric field coerced to 0 or 1, and signalling PID 0 sends the signal to every process in the caller's own process group.

In a container the server is PID 1, so it killed itself. The Node image logged `Killed existing process on port 7148 (PID: 1 ...)` and exited 143. The PHP image logged the same attempt and survived by luck.

Port reclaiming is now skipped entirely inside a container, where there is no stale sibling to reclaim from. Outside one, only all-digit PIDs are accepted, and PID 0, PID 1 and the current process are never signalled. The message reports only what was really killed.

### A gate, so this cannot rot again

Nothing tested a generated artifact. The CLI's deploy tests covered argument parsing and nothing else, and the docs truth-check inspects prose, not template payloads.

The CLI now carries five contract tests over the Dockerfile templates that fail on exactly the mistakes above: no `python -m` on a package, no dev-only runner such as tsx in a production CMD, every CMD names a published entry point, every CMD requests production, and every template sets `TINA4_OVERRIDE_CLIENT`.

The port-reclaim rule is pinned down too, in all four frameworks. Deciding which
PIDs to signal now lives in one pure function per language (`selectable_pids`,
`tina4SelectablePids`, `selectablePids`), so the safety rule is testable without
touching a real process: 43 tests assert that a junk token, PID 0, PID 1, the
current process and the current process group are each refused, and that a
genuine stale sibling is still reclaimed. One of them feeds in the exact line
from the container log that started this.

### Also in the CLI (tina4 v3.8.58)

The four bundled Dockerfile templates carry the corrected commands, and the Ruby template gains its build toolchain. Each framework's own `docker` generator was corrected to match, so the two paths agree. The PHP generator now detects whether a project has `bin/tina4php` or `vendor/bin/tina4php` and writes whichever exists, because composer does not link a root package's own bin into `vendor/bin`.


## v3.13.83 (2026-07-24) - Swagger UI stops serving itself in production
**Security.** With swagger disabled, `/swagger/openapi.json` returned 404 and `/swagger` returned 200. The gate was real. The static files walked around it.

The framework ships the Swagger UI as files inside its own public directory. Static serving runs before route matching, and it resolves a directory to its index, so `/swagger` became `swagger/index.html` and never reached the gated route. A production server kept serving the whole UI on four paths:

```
/swagger                       200
/swagger/                      200
/swagger/index.html            200
/swagger/oauth2-redirect.html  200
```

The tell was the mismatch. The spec route obeyed `TINA4_SWAGGER_ENABLED`; the UI ignored it. Static serving now checks the swagger gate before it resolves an index, so all four paths return 404 when swagger is off and serve as before when it is on. Fixed in all four frameworks, each with a lock-in test that fails against the old code. (python#97)

### The banner advertises only what answers (python#99)

Every boot printed both dev links, whatever the environment:

```
Swagger:   http://localhost:7145/swagger
Dashboard: http://localhost:7145/__dev
```

In production both URLs 404. That misled two readers at once. An operator scanning a production log believed a dev surface was exposed. A developer clicking the link landed on a dead page.

The banner now prints a row only when that surface answers. Each framework builds those rows through one pure function of the port and two booleans, so the contract is unit tested instead of inferred from stdout: `banner_surface_lines` in Python, `App::bannerSurfaceLines` in PHP, `Tina4.banner_surface_lines` in Ruby, `bannerSurfaceLines` in Node.

PHP printed its banner from two places, the `App` class and the `bin/tina4php` CLI. Patching one left the other unchanged, which is why the first attempt at this fix changed a file without changing behaviour. Both now call the shared helper, so the two copies cannot drift apart.

### `$app->run()` under php-fpm serves the request (php#180)

The shipped `index.php` calls `$app->run()`, which binds a socket and takes the event loop. Under a web SAPI a server already sits in front of you, so every request looked for a free port, started a second server, and returned nothing. The nginx and php-fpm deployment documented in `nginx.conf.example` could not work at all.

`run()` now reads the SAPI first. Under `cli` it starts the standalone server exactly as before. Under `php-fpm`, `apache2handler`, or `php -S` it handles the current request and returns. The boot sequence still runs once. Every existing project is fixed without touching `index.php`.

### The Composer package sheds 3.4MB (php#181)

`composer require tina4stack/tina4php` also downloaded the test suite, the example app, the benchmark scripts, the Docker files, and a 937K `tina4-dev-admin.js` that was a byte for byte copy of the `.min.js` next to it, with no reference anywhere in the codebase. A `.gitattributes` with `export-ignore` now keeps development files out of the published archive, and the duplicate JS is gone. The archive drops from 8.8MB to 5.4MB. Nothing a running application loads was removed.

### The CLI runs no watcher in production (tina4 v3.8.57)

`tina4 serve --production` started the file watcher and the SCSS watcher anyway. Both burn CPU, both contend with the single server process, and neither has anything to do: production compiles SCSS once at boot and never re-imports code. `--production` now starts neither. The CLI stays to supervise the server process and shut its tree down cleanly on Ctrl-C.

### A stale CA no longer turns a missing certificate into six failures (python#98)

The MQTT TLS tests trusted whatever CA file happened to sit in the shared temp directory. Once that file went stale, the tests did not skip. They failed, six of them, in all four frameworks, pointing at TLS code that was correct. Each suite now verifies that the CA actually validates the broker certificate before it treats the TLS environment as present, and skips when it does not.


## v3.13.82 (2026-07-23) - MQTT 3.1.1: talk to any broker, no dependency

Tina4 now speaks MQTT. The new `Tina4\Mqtt` client publishes and subscribes to any MQTT 3.1.1 broker - Mosquitto, EMQX, HiveMQ, AWS IoT - and adds nothing to your dependency tree. It is built on PHP streams and `ext-openssl` alone, and it is the same client in all four frameworks.

```php
use Tina4\Mqtt;

$mqtt = new Mqtt();   // reads TINA4_MQTT_URL, default mqtt://127.0.0.1:1883
$mqtt->publish("fleet/meter-42/telemetry", '{"kwh":12.5}', qos: 1);

foreach ($mqtt->consume("fleet/+/telemetry", qos: 1) as $message) {
    if ($message->isDuplicate()) {
        continue;
    }
    store($message->topic, $message->payload);
}
```

- **QoS 0 and QoS 1, retained messages, and a Last Will.** `publish`, `subscribe`, and `consume` mirror the Queue you already know. `consume` acknowledges a message only after your handler has processed it, so a handler that fails leaves the message for redelivery - at-least-once, which is what QoS 1 is for.
- **QoS 2 is refused, loudly.** Asking for exactly-once raises an error that names the limit and the fix - a QoS 1 consumer keyed on device id and timestamp - rather than silently downgrading to at-least-once and double-processing forever.
- **TLS with a per-client trust store.** An `mqtts://` connection verifies the broker against the CA you supply and no other. A self-signed certificate is rejected unless you provide its CA, and a CA loaded for one client never leaks into the next.
- **Username and password auth**, over plain or TLS connections, from the URL or from explicit arguments.
- **No mocks.** Every test runs against a real Mosquitto broker - the anonymous, authenticated, and TLS listeners - so the wire protocol is verified for real, not simulated.

This release also:

- **Counts 98 built-in features.** MQTT is the newest. 97 features are identical across all four languages; Ruby adds ERB as a native second template engine for 98.
- **Breaking: `SqlTranslation` is renamed to `SQLTranslator`** so the class name matches across all four frameworks. Update `use Tina4\SqlTranslation` to `use Tina4\SQLTranslator`.
- **Fails the test run on a `setUpBeforeClass` service skip**, closing a hole where a class-wide "service unavailable" skip passed CI green.
- **Stops and deregisters a single background task.** `$app->stopBackground($callback)` ends just that task and removes it from the registry.
- **Locks in that the test client dispatches through the real front controller**, so a test sees the same routing, middleware, and 404 path a real request does.
- **Ships the compiled Tina4 CSS assets** and honours SCSS `!default` instead of leaking it into the output.
- **Reaches `doctor`, `setup`, and `deploy`** from `tina4php` by delegating to the shared Rust CLI.

## v3.13.81 (2026-07-21) - `tina4php test` fails the build when tests fail

The same hole Python had. `tina4php test` ran the suite through `passthru()` and never captured the exit code, so it always returned 0. A CI gate passed on a red suite. This release captures the runner's exit code and exits with it, so a failing suite fails the gate. A missing runner counts as a failure and exits non-zero too.

- **The exit code now propagates.** `tina4php test` exits with the runner's own code. A red suite stops the pipeline; a green suite exits 0.
- **The `--verbose` flag is gone.** PHPUnit 10 and up removed `--verbose`, so on the pinned PHPUnit 11 the runner exited 2. Once the exit code propagated, that would have turned a passing suite into a false failure. The command now runs with `--colors=always`, and the documented command matches.
- **Real lock-in tests pin both branches.** One covers the smoke-script path, one covers the phpunit path, each against a real temp project. No mocks. Nothing changes beyond the exit code and the flag.

This release re-aligns all four frameworks on one version. Python, Ruby, and Node skip 3.13.80, a PHP-only patch that shipped the `\Tina4\Test` base class; PHP moves from 3.13.80 to 3.13.81. Everyone is back on 3.13.81.

## v3.13.80 (2026-07-19) - The xUnit base class Tina4\Test finally ships

The `\Tina4\Test` base class has been documented since 3.13.0 for class-based test suites - chapter 18 shows `class MyTest extends \Tina4\Test`. It never actually shipped. This release ships it.

- **`Tina4/Test.php` was silently kept out of the package.** An unanchored `test.php` line in `.gitignore` matched `Tina4/Test.php` case-insensitively (macOS git), so the file was never committed and never reached Packagist - even though `\Tina4\TestClient` and the parity test that extends the base class were both present. Anyone who followed chapter 18 got "Class Tina4\Test not found". The file is now committed, guarded by an explicit un-ignore, and ships.
- **3.13.79 is what surfaced it.** The switch to test-directory discovery in 3.13.79 finally ran the test that extends `\Tina4\Test`, so CI failed loudly instead of the file staying invisible.
- **PHP only.** The Python, Ruby, and Node test base classes were already committed and shipping.

## v3.13.79 (2026-07-19) - The test suite runs every test file, a renamed session cookie is read back, and a stuck migration clears

The 3.13.78 session-cookie fix was PHP's, and its regression test never ran in CI. This release closes that hole, reads a renamed cookie back, and clears a stuck migration.

- **CI gap (#178): every test file runs now.** `phpunit.xml` hand-listed its test files, so 78 of 186 test classes never ran in CI - including the #174 session-cookie regression added in 3.13.78. The config now discovers `tests/` by directory, so every `tests/*Test.php` runs, and a guard test asserts the config collects them all. This is the same class of hole as a file registered by hand in 3.13.78.
- **`TINA4_SESSION_NAME` is now read back.** The write side honoured `TINA4_SESSION_NAME`, but the router read the incoming cookie under a hardcoded `tina4_session`, so a renamed cookie never resumed. Both sides now resolve the name through one method, `Session::cookieName()`; the default is byte-identical.
- **Migration (#176): a stuck row clears.** A bookkeeping row left at `passed = 0` - a prior failure, or one carried over from a v2 table - is treated as pending and re-applies cleanly on the next migrate. This was merged earlier; this release publishes it.
- **Test hygiene.** Four PHPUnit "risky" notices surfaced once directory discovery ran the dormant files, and they are cleared. They came from error and exception-handler bookkeeping in the test harness (an `ErrorTracker` static counter and `App` handlers restored at garbage-collection time); the fix is test-infra only and touches no framework runtime code, so production behaviour is identical.

The session-cookie `Secure` fix itself shipped for PHP in 3.13.78, the proven reference for the other three this release; 3.13.79 closes the CI hole that let its test go unrun and adds the cookie-name parity.

Reported by justin-k-bruce (php#178, php#179; #176).

## v3.13.77 (2026-07-16) - The native session cookie is no longer readable by JavaScript

- **Security: `PHPSESSID` now carries `HttpOnly` and `SameSite`.** The framework starts PHP's native session so `$_SESSION` persists, but it let PHP emit the cookie with the stock ini defaults: no `HttpOnly`, no `SameSite`. Any app keeping a login in `$_SESSION` had a session cookie readable by any XSS and sent on cross-site requests. Tina4's own `tina4_session` cookie was correctly attributed twenty-five lines further down the same method; that asymmetry was the bug. The cookie is now configured before it is emitted, reusing `TINA4_SESSION_SAMESITE` (default `Lax`) and the same SameSite=None implies Secure rule. Scope is unchanged: lifetime, path and domain still come from your ini.
- **`toDict()` is not deprecated.** The `@deprecated` tag said the default key casing changed from camel to snake in 3.11.22, but it sat on the method, so editors struck through every call and pointed nowhere: `toAssoc()`, `toObject()` and the response auto-serialization all delegate to `toDict()`. The tag is gone and the casing note is now plain documentation.

Both reported by justin-k-bruce. The cookie fix is pinned by a test that reads the real `Set-Cookie` off a live server.

## v3.13.76 (2026-07-16) - Migrations apply again on a database created before 3.13.55

If your database was created by Tina4 v3 3.13.54 or earlier, every new migration failed and none could ever be applied. This release fixes that. PHP already built its insert this way and was never affected; the behaviour is now pinned by tests here too.

- **The bookkeeping insert now writes the columns your table actually has.** The 3.13.55 rename added `migration_name` and left the old `migration_id` column in place, calling it harmless. It was harmless on reads and anything but harmless on writes: that column is `NOT NULL`, the insert never filled it, so recording a migration raised a not-null violation, the migration rolled back, and the database was stuck. The runner now builds its insert from the table's real columns and fills any legacy one it finds. No schema change, no `ALTER`, every engine.
- **Fresh databases are untouched.** A table with no legacy column still gets exactly the six canonical columns. That is the case CI and every new project exercised, which is why this only ever bit long-lived staging and production databases.

Thanks to justin-k-bruce, who reported it against 3.13.75 with a full compatibility matrix and a working patch. Real-database regression tests now cover a pending migration on a legacy table in all four frameworks.

## v3.13.75 (2026-07-14) - Static assets revalidate, so a deploy reaches users without a hard refresh

The built-in static file handler (everything under public/) now lets a browser cache an asset but forces it to revalidate on every use. A redeployed CSS or JS file reaches the browser on the next page load, with no manual hard refresh - and an unchanged file costs a cheap 304 Not Modified, not a full re-download.

- **Cache-Control and validators on every static response.** Each asset carries `Cache-Control: no-cache, must-revalidate`, an `ETag`, and a `Last-Modified`. Before, a static asset carried only its Content-Type and Content-Length.
- **Conditional requests get a 304.** The handler answers `If-None-Match` and `If-Modified-Since` with a `304 Not Modified` and no body, so a revalidation is a small round trip rather than a re-download. Real-file, real-request tests lock the behaviour in.

This lands identically across Python, PHP, Ruby, and Node.js. It closes the class of "I already reported this" where a browser kept serving a fixed-but-cached front-end asset.

## v3.13.74 (2026-07-13) - The dev dashboard connection tester works again

The dev dashboard "Test connection" panel now connects, lists the tables, and shows the server version. On PHP it was broken two ways: it built the database with `new DataBase(...)`, which resolved to a class that does not exist and threw before anything ran, and it counted tables with a method the adapters do not expose. This release builds the connection with `Database::create(url, username:, password:)` (the same call the rest of the dashboard uses) and counts tables with `getTables()`.

- **A real-SQLite test drives the endpoint end to end.** It opens a live database with two tables and asserts the panel returns success, the real table count, and the version. No mocks.
- **Firebird writes are guarded against a silent loss (#132).** A regression test confirms that an explicit-transaction DELETE or UPDATE - the path the ORM takes - is visible to a separate connection, run against a real Firebird server. The fix itself shipped earlier; this locks it in so a write can never again commit an empty transaction unnoticed.
- **A PHPDoc house style is written down (#128).** CONTRIBUTING.md now states the standard: every public method carries a one-line behaviour summary plus `@param`, `@return`, and `@throws`, describes the behaviour rather than the fix, keeps types in step with the signature, and leaves no orphaned docblocks. The generated AI-context files carry the same rule.

## v3.13.73 (2026-07-13) - A failed migration re-applies cleanly

This release makes a previously-failed migration run again on the next migrate, at full parity across the four frameworks.

- **A leftover `passed = 0` row no longer wedges the next run.** When a migration succeeds, the runner deletes any existing bookkeeping row for that migration name before it writes the fresh `passed = 1` row. A migration that failed earlier - whether you recorded it with `recordMigration($name, $batch, 0)` or carried it over from a v2 table - re-applies cleanly instead of colliding on the unique `migration_name`. The `tina4_migration` table holds at most one row per migration, and the latest run wins. The delete-then-insert path is identical on every engine, so there is no dialect-specific behaviour to reason about.
- **The v2 upgrade tells you what happens next.** When the v2 to v3 upgrade finds `passed = 0` rows, it logs that those migrations re-apply on the next migrate, instead of asking you to clear them by hand.

## v3.13.72 (2026-07-12) - Frond number_format, filter precedence, and a sandbox fix

This release sharpens the Frond template engine, locks in a database error contract, and brings the dev dashboard to parity across the four frameworks.

- **`number_format` reads all three arguments.** The filter now honours the full Twig signature, `number_format(decimals, decimalPoint, thousandsSep)`:

  ```twig
  {{ 1234.5 | number_format(2, ',', '.') }}   {# renders 1.234,50 #}
  ```

  The one-argument form is unchanged, so every existing template behaves as before. (#170)
- **The filter pipe binds tighter than concat.** `|` now groups before `~`:

  ```twig
  {{ amount|number_format(2) ~ ' EUR' }}   {# (amount|number_format(2)) ~ ' EUR' -> 1,234.50 EUR #}
  ```

  The rule holds at any nesting depth, including both branches of a ternary. (#171)
<div v-pre>

- **The sandbox allow-list covers every filter path (Security).** A filter applied inside a `~` concatenation or a ternary condition now respects the `{% sandbox %}` filter allow-list. A filter you did not allow-list no longer runs its code in sandbox mode. **Breaking:** in `{% sandbox %}` mode a blocked filter now skips and passes the value through unchanged, where PHP used to return an empty string. Both behaviours were secure; this only aligns PHP's output with Python, Ruby, and Node.
- **A malformed request path was already safe here.** The Node worker gained a guard this release for a path like `//` (or `///`, `/\`); PHP never crashed on it and returns a normal 404.
- **Database errors still fail loud (python#57).** `execute()` and `fetch()` raise on failure and record the message on `getError()` rather than returning `false` or an empty result. This shipped in 3.13.38; this release adds a real-PostgreSQL regression test across all four frameworks so it can never slip back to a silent failure.
- **Dev dashboard parity (`TINA4_DEBUG`).** The dev-admin dependency installer (`deps/install`), the grounding-token proxy, and the Migrate, Test, and Seed run-chips now match across all four frameworks. This is development-only; nothing changes in production.

</div>

## v3.13.71 (2026-07-11) - AI skills: sharper tina4_code guidance

A skills-and-docs release; no change to the PHP package. The bundled Tina4 AI skills now state WHY `tina4_code` is deprecated: in a boot-and-verify gate (scaffold the output, boot it, run it) `tina4_code` failed where a strong model grounded with `tina4_context` passed, so the tools point to grounding plus a strong model over the self-hosted coder. The recommendation is unchanged - ground with `tina4_context` and write the code yourself; only the rationale is sharper. Running `curl -fsSL https://tina4.com/install-skills.sh | sh` now installs these updated skills by default.

## v3.13.70 (2026-07-11) - Column defaults on INSERT, a Firebird charset override, and stacked Swagger metadata

### ORM honours column defaults on INSERT (#165)

An INSERT now omits any column you never set on the model, so the database applies that column's own DEFAULT. Previously `save()` serialised every declared column, sending an explicit NULL for the ones you left alone; a `NOT NULL DEFAULT <x>` column then failed the insert, because a DB default applies only when the column is omitted, not when NULL is passed. The rule is now precise: a column you never touch is omitted and the database fills it in; a column you explicitly set to null is written as NULL; a column with a non-null ORM default is still written. When every insertable column is unset, the row inserts with the engine's all-defaults form. UPDATE is unchanged. Shipped across all four frameworks, verified with real-SQLite positive and negative tests.

### Firebird connection charset override (#160)

The Firebird adapter no longer hardcodes the connection charset to UTF8. You can override it, in precedence order, with a `?charset=` query on the connection URL (`firebird://host:port/path?charset=NONE`), an explicit `charset:` option on `connect()`, or the `TINA4_DATABASE_CHARSET` environment variable. The default stays UTF8, so nothing changes unless you ask for it. This fixes double-encoded UTF-8 bytes read from a legacy NONE database. Shipped across all four frameworks.

### Stacked Swagger metadata all survives (#59)

Stacking summary, description, and tags on one route now keeps every value in the generated OpenAPI spec, whatever the order. This was a PHP-visible drift where all but the annotation nearest the route method were dropped; it is fixed here and in Node (Python and Ruby were already correct), and all four now carry a lock-in test so the behaviour cannot drift again.

## v3.13.69 (2026-07-10) - The Api client grows up, and a cross-origin redirect leak is closed

The built-in HTTP `Api` client gained four zero-dependency capabilities, shipped across all four frameworks.

- **Multipart upload.** `Api::upload()` POSTs a `multipart/form-data` body from a file on disk (`filePath`) OR from in-memory bytes (`fileBytes` plus `filename`), with optional extra text fields, so you never need a temp file. The part Content-Type is guessed from the filename. A missing file or no source returns a clean error array, never throws, and sends nothing over the wire.
- **Streaming download.** `Api::download()` writes a GET body straight to disk in 64KB chunks, so a multi-megabyte file never lands in memory whole. It returns the status, headers, and the on-disk `path` (there is no `body` key), and writes nothing on an error status.
- **Transport seam.** An injectable `transport` callable lets application developers unit-test code that calls an `Api` without a live server. Tina4's own suite never injects a canned fake (the no-mock rule stands); its transport-seam test drives real socket I/O.
- **Opt-in cookie jar.** Pass `cookies: true` for a per-client in-memory jar: the client parses `Set-Cookie` (leading `name=value`, last write wins) and replays the accumulated `Cookie` header on later requests.

### Security

- **Cross-origin redirect leak closed.** PHP's http stream wrapper auto-follows redirects and, before this release, forwarded the `Authorization` and `Cookie` headers to a cross-origin target (a different scheme, host, or port). That leaked a bearer token or session cookie to a host you did not authenticate to, verified against a real two-origin localhost server. The client now follows redirects with a manual loop and strips both headers on a cross-origin hop; same-origin redirects keep them. No new dependency (stream wrapper only; ext-curl is not required).

### Also shipping (previously held)

- **Firebird `pdo_firebird` fallback.** The Firebird adapter prefers `ext-interbase` and silently falls back to `pdo_firebird` when the native extension is absent or broken (for example the macOS clumplet case). Force a driver with `TINA4_FIREBIRD_DRIVER=pdo` app-wide, or a `?driver=pdo` query param on one connection.
- **REPL database env fix.** The interactive console now connects using the project database URL and credentials (it previously read a legacy `DATABASE_URL` and skipped the bind), matching the running application.
- **AI coder rule-path skill.** The AI coding-assistant scaffolder writes each tool's rule and context files to the correct path, across all four frameworks.

## v3.13.68 (2026-07-10) - Firebird counts again

`count()` and `recordExists()` return the right number on Firebird. Firebird folds an unquoted column alias to upper case, so `SELECT COUNT(*) as cnt` comes back under the key `CNT`. The ORM read a lower-case `cnt` that never existed and always returned 0, so every count looked empty and `recordExists()` always said no. Both now read the alias without caring about case. `insert()` also routes Firebird through `INSERT ... RETURNING` so a generated identity key lands back on the model, the same path Postgres already uses. Verified against a real Firebird 5.0.2 server. Reported in #132 (#133).

## v3.13.67 (2026-07-10) - The MCP table browser lists your tables again

**The `database_tables` dev-tool works again.** It called `getDatabase()`, a method the base `Database` does not carry, so every call fataled with "Call to undefined method" and returned an error instead of your table list. The tool now calls `getTables()`, the adapter contract that actually lists tables. Drive the dev MCP server from an AI client and "list the tables" answers correctly.

The bug hid in plain sight because the test only checked that the tool was registered, never that it ran. The new test invokes the real handler against a real SQLite database and asserts a table list comes back, so a silent fatal cannot ship again. All four frameworks gained the same behavioural test; Python, Ruby, and Node already called the right method. Reported by skorteva (#164).

## v3.13.66 (2026-07-10) - A self-describing CLI, and generators that ship their tests

The command line grew up. The `tina4` client no longer keeps its own copy of what
each framework can do. It asks the framework, then forwards the request. A command
you add to the framework shows up in the client automatically; one you remove simply
stops being offered. The whole class of client-versus-framework drift is gone.

### The self-describing CLI

- **`commands` / `commands --json`.** Every framework CLI now prints its own command
  table from a single source. The `tina4` client reads that manifest to render an
  accurate `tina4 --help`, caches it by a cheap fingerprint of the resolved CLI, and
  refreshes with `--refresh`. Dispatch never depends on the manifest, so a discovery
  miss shortens the help listing and never breaks a command.
- **Pass-through dispatch.** The client keeps its own conductor commands (serve, scss,
  setup, init, deploy, agent, doctor, install, update, build) and forwards everything
  else to the framework verbatim. It carries no per-command flag knowledge, so it can
  never fall out of parity.
- **`queue` is now a top-level command** in all four frameworks: `queue work`,
  `queue stats`, `queue retry`, `queue clear`, wired to the real queue. Run a worker
  straight from the CLI instead of only scaffolding one.
- **`build` builds the deployable Docker image** (`docker build`), replacing the old
  library-packaging behaviour. `build` produces the image; `deploy` ships it.
- **Ruby gains `migrate:create`**, matching the other three.

### Generators now ship a test with the code

Every code-producing `generate` subcommand writes a real, passing test next to the
code it scaffolds. `generate model Product` also gives you a `Product` test that talks
to a real database. The tests use real collaborators (real SQLite, a real test client,
a real queue), never mocks, and pass the moment they are generated.

Writing those tests exposed real bugs in the scaffolds that no string-matching test
would have caught: the generated `auth` current-user endpoint rejected valid tokens in
Python and PHP, and the generated migration created then immediately dropped its table
in Ruby and PHP. All four are fixed and locked in by the new tests.

### Databases

- **PHP silent PDO fallback.** SQLite and PostgreSQL adapters prefer the native
  extension and fall back to the matching PDO driver when it is missing. The developer
  gets a working database either way, with identical behaviour (native types, raw-byte
  BLOBs, last insert id, transactions, fail-loud errors).
- **ORM `where()` takes an order.** `Model.where(...)` now accepts `order_by` /
  `orderBy` (and Ruby also gains `limit`/`offset`), matching `find()`, `all()`, and the
  query builder.

### Fixes

- The Frond browser helper now applies a 30 second request timeout by default.
- SQLite datetime adapters no longer emit a deprecation warning on Python 3.12+.
- Node route handlers accept a `void` return in TypeScript without a type error.

### Breaking

- **Frond `request()` now times out after 30 seconds by default.** A request that
  used to hang forever now fails after 30 seconds and calls `onError`. Pass
  `timeout: 0` to restore the old unbounded behaviour, or a millisecond value to set
  your own.
- **`build` changed target.** It now builds a Docker image rather than packaging the
  framework as a library. Projects that relied on the old behaviour should call their
  packaging tool directly.
- **`generate` writes an extra test file per scaffold.** If you script generation and
  assert on the exact set of created files, expect one more file (the co-emitted test).

## v3.13.56 (2026-07-08) - Skills that own up when they drift

**Every AI skill now tells the assistant how to report itself when it is wrong.** A skill is documentation, and documentation drifts. When a skill still describes a method, default, or column the framework no longer has, an assistant writes confident code against an API that is gone. This release closes that loop.

Every skill, and every project context file the AI installer writes (CLAUDE.md, .cursorules, .github/copilot-instructions.md, .windsurfrules, CONVENTIONS.md, .clinerules, AGENTS.md), now carries one instruction: if Tina4 behaves differently from what the skill describes, that is a bug in the skill. Tell the developer, then report it at https://tina4.com/report-a-skill. The report lands as an issue on the documentation repository, gets fixed at the source, and ships to everyone.

**The skills themselves are corrected too.** The ORM soft-delete guidance now names the real `is_deleted` column (it wrongly said `deleted_at`), the tina4-js signal-persistence reference ships alongside the skill, and the per-framework skill copies are back in sync with the canonical set.

The web framework runtime does not change in this release. Update your installed skills with `curl -fsSL https://tina4.com/install-skills.sh | sh` (re-run to refresh in place).

## v3.13.55 (2026-07-07) - One migration tracking schema on every engine

**The `tina4_migration` bookkeeping table now has the same shape on every framework and every engine.** Before this release the four frameworks each named and typed the tracking table a little differently. A project that moved between them, or a tool that read the table directly, met a different schema each time.

The canonical table is six columns: an auto-increment `id`, a `migration_name` (unique, the migration file stem), a `description`, a `batch`, an `executed_at` timestamp, and a `passed` flag. The auto-increment and the column types follow the engine: `AUTOINCREMENT` on SQLite, `SERIAL` on PostgreSQL, `AUTO_INCREMENT` on MySQL, `IDENTITY(1,1)` on SQL Server, and a generator on Firebird.

**Existing installs upgrade in place, and no applied migration re-runs.** The runner detects the old name column (`migration_id` in Python, `migration` in PHP, `name` in Node; Ruby already used `migration_name`), adds `migration_name`, copies the values across, and backfills the new columns. The old column stays where it is, ignored. A migration already marked applied stays applied.

No new third-party dependencies. Shipped across all four frameworks.

## v3.13.54 (2026-07-07) - Migrations honour the SET TERM directive

**A Firebird trigger or stored procedure now survives the migration splitter.** Those bodies end their inner statements with a semicolon, the same character the runner uses to separate one statement from the next. Run under the default terminator, a trigger body split apart on its own punctuation and the migration failed.

A `SET TERM` line fixes it. Wrap the block in the universal isql idiom and the runner switches its active terminator, so the whole body travels as one statement:

```sql
SET TERM ^ ;
CREATE OR ALTER TRIGGER t_bi FOR t ACTIVE BEFORE INSERT AS
BEGIN
  IF (NEW.id IS NULL) THEN NEW.id = GEN_ID(GEN_T, 1);
END^
SET TERM ; ^
```

The runner consumes each `SET TERM` line instead of sending it to the engine, restores the previous terminator when the block ends, and handles a multi-character terminator such as `!!`. A migration with no `SET TERM` splits on the semicolon exactly as before. Shipped across all four frameworks.

**PHP and Ruby also repair the Firebird v2 to v3 upgrade.** Firebird returns column names in upper case, so the migration tracker read a null migration name and treated every applied migration as pending, re-running the lot. The tracking-table reads now normalise to one key shape. PHP additionally records a row on an upgraded table with its original 14-character id and detects the Firebird dialect through the Database facade.

Thanks to justin-k-bruce for the contribution.

## v3.13.53 (2026-07-06) - JSONField: JSON document columns

**Store a JSON document in a column.** A model field can now hold a whole object or array. The framework encodes it to JSON when it writes and decodes it back to a native array when it reads, so the attribute is always live data, never a raw string.

```php
class Event extends \Tina4\ORM {
    public ?array $payload = null;   // JSON document
```

The column type follows the engine. PostgreSQL gets native `JSONB`, MySQL native `JSON`, SQL Server `NVARCHAR(MAX)`, Firebird a text `BLOB`, and SQLite `TEXT` (queryable through JSON1). One field declaration, the right column on every database.

A value that cannot be encoded to JSON does not slip through. `save()` fails loud: it rolls back, returns `false`, and records the cause, so a half-written row never reaches the table. A mutable default is copied per instance, so two records never share and mutate the same object.

No new third-party dependencies.

## v3.13.52 (2026-07-04) - Frond live blocks, pgsql:// URL scheme, SCSS colour functions

<div v-pre>

**Frond live blocks.** A page can now carry a region that keeps itself current. Wrap the region in `{% live %}` and Frond paints it on the server with the first request, then refreshes it over the transport you name.

</div>

```twig
{% live "prices" poll 5 %}
  <ul>{% for row in rows %}<li>{{ row.name }}: {{ row.price }}</li>{% endfor %}</ul>
{% endlive %}
```

The block renders server-side on first paint, so a crawler and a client with no JavaScript both see real content. After that it refreshes on its own. `poll N` re-fetches every N seconds. `sse` streams updates over Server-Sent Events. `ws "/path"` rides a WebSocket route you already own. A data provider feeds every refresh: `@live_source` in Python, `Frond::liveSource` in PHP, `Frond.live_source` in Ruby, `Frond.liveSource` in Node. The provider re-runs with the live request, so a block that reads the signed-in user reads it again on every refresh, and an authenticated block cannot serve one user another user's data. For poll and SSE, Tina4 mounts one always-on endpoint, `GET /__frond/live/{name}`. For a WebSocket block, `push_live(name, data)` re-renders the block and broadcasts the fresh HTML to every client on that path. Nested live blocks are rejected, and a block's optional `src` attribute is same-origin only.

One client script drives it, `frond.js`, byte-identical across Python, PHP, Ruby, and Node. No build step. No framework on the page.

**pgsql:// is a Postgres URL scheme again (#58).** A connection string like `pgsql://user:pass@host/db` was rejected. v3 registered only `postgresql://` and `postgres://` and dropped the older spelling, but `pgsql` is the scheme PDO, Laravel, and Doctrine all use, so real config files carried it and Tina4 refused to start. `pgsql://` now resolves to the PostgreSQL driver in all four frameworks, next to the two existing spellings. Same driver, three accepted names.

**SCSS colour functions evaluate at compile time.** `rgba(#3498db, 0.5)` used to pass through to the stylesheet as literal text, and the browser dropped the whole rule because `rgba()` cannot take a hex string. The built-in SCSS compiler now evaluates the colour functions: `rgba(#hex, a)` and `rgb(#hex)` expand to real channel values, `mix(c1, c2, weight)` blends two colours, and `lighten()` and `darken()` shift a colour through HSL. The output is byte-identical across all four compilers, down to the same integer rounding, so a shared stylesheet renders the same colour whichever framework served it.

No new third-party dependencies.

## v3.13.51 (2026-07-03) - MCP Streamable HTTP transport, Firebird fixes

The built-in dev MCP server now speaks the current MCP Streamable HTTP transport, the one Claude Code and today's MCP clients expect. It still answers the older 2024-11-05 HTTP+SSE transport, so nothing that already worked stops working.

One endpoint carries the whole session. A client POSTs JSON-RPC to `/__dev/mcp` and reads the response inline. `initialize` mints a session and returns it in an `Mcp-Session-Id` header; the client sends that header back on every later call. A request with an unknown session gets a `404`, its cue to initialize again. A notification returns `202`. `GET` on the endpoint returns `405` with `Allow: POST, DELETE`, and `DELETE` ends the session. The server negotiates the protocol version: it echoes the version a client asks for when it can speak it, otherwise it picks the newest one it knows.

Tina4 writes the connection details to `.claude/settings.json` for you, now with `"type": "http"` and the bare `/__dev/mcp` URL. Prefer the command line? Run `claude mcp add --transport http tina4-dev http://localhost:7145/__dev/mcp`. The change lands uniformly across Python, PHP, Ruby, and Node. Python and Node keep a full persistent legacy SSE stream; PHP and Ruby serve the current transport plus a one-shot legacy handshake, with no long-lived connection required.

**Why the transport slipped past us.** Our MCP tests spoke our own JSON-RPC shape over the endpoints we built, never the wire a real client speaks. They stayed green while a real Claude Code client could not connect. Every framework now ships a no-mock transport test that drives the real session lifecycle, and each was verified end to end against a live server booted through the tina4 CLI.

**Firebird (PHP).** Three reported issues are fixed. The migration runner and the ORM now call `execute()` rather than the old `exec()` (#120). Parameterized DML no longer throws a type error when it fetches the last insert id (#121). NULL parameters bind correctly again, rewritten to a literal `NULL` because the ibase driver cannot bind a PHP null (#123). The `exec()` method stays as a deprecated alias for `execute()`.

**Migration recording on upgraded schemas (PHP).** The fail-loud `execute()` surfaced a quiet bug. On a database whose `tina4_migration` table had been upgraded in place from the old v2 layout, a new migration never recorded itself, so it re-ran on every boot. The old `exec()` had swallowed the constraint error. The runner now supplies the legacy `migration_id` column when it is present, so a migration records once and stays recorded.

No new third-party dependencies.

## v3.13.50 (2026-07-02) - Path route params match INTEGER primary keys on SQLite (Ruby fix)

A route path parameter like `{id}`, matched against a real HTTP request, must find an INTEGER primary-key row. On Ruby it did not. Rack delivers the request path as ASCII-8BIT, so an untyped `{id}` capture reached the SQL bind as a binary string, and the sqlite3 gem bound it as a BLOB. SQLite gives a BLOB no numeric affinity, so `WHERE id = ?` never matched an INTEGER column - `GET /api/users/{id}` returned 404 for a row that plainly existed (and `GET /api/users` listed it). The router now relabels path captures as UTF-8 so they bind as TEXT, which SQLite coerces to the column's integer affinity, and the row matches. Typed `{id:int}` params were never affected - they cast to an Integer. The SQLite driver is left alone on purpose: coercing every binary string there would corrupt genuine BLOB writes, so the encoding is fixed at the source (the router).

Python, PHP, and Node were confirmed unaffected - their string path params already bind as TEXT - and each gains a real regression test: real router extraction feeding a real SQLite integer-primary-key lookup, no mocks, so the contract cannot silently drift. No new third-party dependencies.

## v3.13.47 (2026-06-25) - Open-issue batch: migration comment splitting, global middleware, SCSS interpolation

Three reported issues, fixed and locked in with tests against the real thing.

**Migration statement splitter (#54).** A migration whose SQL carried a `;` inside a `-- ...` line comment could fragment into broken pieces in the frameworks that split before stripping comments. PHP's splitter was already a single-pass, quote- and comment-aware scanner and never fragmented, so it changed in one way only: it now strips `--` and `/* */` comments from the emitted SQL instead of carrying them through, byte-identical with Python, Ruby, and Node. Named regression tests cover a `;` inside a line comment, a `;` inside a block comment, a `;` and a `--` inside string literals, and an end-to-end migrate against a real temp SQLite database, with no mocks.

**Global middleware lock-in (#55).** Middleware registered globally with `Router::use(...)` / `Middleware::use(...)` already ran on every route in PHP. A lock-in test now guards the contract - `Router::use` registers into the one global registry the dispatcher reads, the before and after hooks fire, and a class registered twice is deduped - so the regression fixed in the Python master this release cannot creep in.

**SCSS `#{}` interpolation (#116).** The SCSS compiler did not support interpolation, so `calc(100% - #{$gap})` left the `#{...}` in the output and corrupted the CSS around it. The compiler now resolves `#{ ... }` before variable substitution and nesting: a `$variable` inside the braces resolves to its value and anything else inlines verbatim, so `calc(100% - #{$gap})` becomes `calc(100% - 20px)` and `.icon-#{$name}` becomes `.icon-home`. Shipped across all four frameworks for parity.

No new third-party dependencies. Full suite: 2,727 passing.

## v3.13.46 (2026-06-24) - MySQL/MSSQL batch atomicity tests

The MySQL and MSSQL batch-insert tests checked that all three rows landed, but not that a failed batch rolls back. They now cover the same atomic-rollback and single-row contract the SQLite and PostgreSQL tests already enforce: a batch with a bad row (a NULL into a NOT NULL column) raises and leaves the table unchanged, run against the real engines with no mocks. No framework code changed - Database::executeMany already wraps the batch in one transaction and the adapters re-raise on a bad row; this locks the behaviour in as a regression guard. No new third-party dependencies.

## v3.13.45 (2026-06-24) - SQLite commit resilience + real-service test hardening

A standalone write under autocommit lands through SQLite's own autocommit, so a later explicit `commit()` finds no open transaction to close. SQLite reports that as a harmless warning, and on some platform builds of libsqlite3 the warning surfaced as an exception the adapter did not catch - so a redundant commit raised instead of doing nothing. `commit()` and `rollback()` now absorb the no-transaction case on every build while still surfacing any other error loudly. The data was already committed either way; this only stops the no-op commit from throwing. Real-service test hardening rounds out the release. No new third-party dependencies.

## v3.13.44 (2026-06-24) - Real-service bug-fix sweep (no mocks)

Standing up live infrastructure - PostgreSQL, MongoDB, Redis, Valkey, Memcached, RabbitMQ, Kafka - and running the suites against the real services surfaced a batch of bugs that mock-based and skipped tests had hidden. This release fixes them across the family and makes the no-mock rule absolute: a test that touches a dependency exercises the real service, never a stand-in. **Migrations on PostgreSQL/MySQL/MSSQL:** the migration runner built its bookkeeping table (`tina4_migration`) with SQLite-only DDL (`id INTEGER PRIMARY KEY AUTOINCREMENT`) for every non-Firebird engine, so `migrate()` failed on PostgreSQL with a syntax error and never applied a single file. The tracking-table id is now engine-aware - `SERIAL` on PostgreSQL, `AUTO_INCREMENT` on MySQL, `IDENTITY` on MSSQL, `AUTOINCREMENT` on SQLite. The existing migration tests only covered SQLite, which is why this shipped; a gated live-PostgreSQL migration test now guards the engine-aware path. **RabbitMQ:** the AMQP handshake now completes against a standard broker - it negotiates `Connection.TuneOk` instead of sending `channel-max=0`, which RabbitMQ rejected. **ORM:** a UUID primary-key insert returns its id through `INSERT ... RETURNING` instead of null. **Tests:** the database-factory tests assert both the `Database` facade and its underlying adapter, since `create()` returns the facade in v3. No new third-party runtime dependencies. All four suites pass against live services.

**MySQL and MSSQL join the provisioned test services (#262).** Both engines now run live round-trip tests by default, gated on reachability the same way the other services are. The non-skippable real-service gate fails on a MySQL or MSSQL skip under `TINA4_REQUIRE_SERVICES`, so a missing engine in CI breaks the build instead of passing quiet. CI gained a MySQL 8 container and a SQL Server 2022 container. Running the suites against these two engines for the first time surfaced adapter bugs that no prior test could reach.

The MSSQL adapter gained a `pdo_dblib` (FreeTDS) backend, used when the Microsoft `ext-sqlsrv` extension is absent. This is the same FreeTDS stack that Python (pymssql) and Ruby (tiny_tds) already lean on, so PHP now reaches SQL Server on macOS and CI without the Microsoft driver installed. `ext-sqlsrv` stays the primary path when it is present. Two more adapter fixes landed alongside it. `getLastId()` on MySQL now captures the insert id at write time, so a later read returns the real auto-increment value. The MSSQL row-count probe stripped its trailing top-level `ORDER BY` - the same fix the Python master needed, because the master carried the bug too: a `COUNT(*)` wrapper put the `ORDER BY` in a derived-table subquery, which SQL Server rejects, and the probe reported zero. Boolean binding was already correct in PHP, since the adapter coerces a raw boolean to `1`/`0` at the parameter boundary.

The no-mock rule reached further this release (#250). The messenger SMTP and IMAP tests now talk to a real GreenMail mail server, the WebSocket backplane tests run against a real Redis backplane, and the HTTP-client tests hit a real loopback HTTP server. Every in-test double in those paths is gone. The dev mailbox gained a non-ASCII round-trip regression test for parity with the family: write a message with an accented name, read it back, confirm the bytes survive. PHP escapes non-ASCII to ASCII in its message JSON, so it never carried the decode bug that bit Ruby, but the test now guards the contract.

## v3.13.43 (2026-06-22) - Queue: MongoDB fail/retry/dead-letter route to the active backend

Part of a cross-framework queue-lifecycle unification: the active backend (whatever `TINA4_QUEUE_BACKEND` selects) now owns the whole job lifecycle. PHP completed MongoDB jobs correctly, but `fail()`/`retry()` and the inspection verbs (`failed()`/`deadLetters()`/`retryFailed()`) routed to the local file backend - so a MongoDB job that failed was not requeued or dead-lettered through MongoDB, and the dead-letter inspection read the wrong store. Now the full lifecycle routes to the active backend: `fail()` requeues under `maxRetries` (resetting `available_at` so it retries promptly) or dead-letters at the limit, and `failed()`/`deadLetters()`/`retryFailed()`/`retry()` read and act on the active store. RabbitMQ and Kafka delegate redelivery to the broker, so the routing is a safe no-op for them. A lock-in test injects a stub backend and asserts complete acks, fail-under-max requeues, fail-at-max dead-letters, and the inspection verbs route to the active backend. Full suite: 3,477 passing.

## v3.13.42 (2026-06-22) - Swagger configurability for external and public APIs

Closes four gaps that pushed teams to hand-roll their own OpenAPI spec instead of using the built-in generator. **Configurable security schemes:** the built-in `bearerAuth` scheme honours `TINA4_SWAGGER_BEARER_FORMAT` (default `JWT`; set `opaque` for `sk_live_`-style keys), and setting `TINA4_SWAGGER_API_KEY_NAME` emits an `apiKeyAuth` scheme (`TINA4_SWAGGER_API_KEY_IN` is `header`/`query`/`cookie`). Register any scheme - including an `oauth2` flow with scopes - programmatically with `Swagger::addSecurityScheme(name, definition)` (`Swagger::resetRegistry()` clears it). **Per-route security:** a route declares its own requirement through its Swagger metadata - `security` as a scheme name plus a `scopes` array, a `{name: [scopes]}` map, a list of maps for an OR requirement, or `'public'` to mark a write route open (emits `security: []`). A secured route with no explicit declaration falls back to `TINA4_SWAGGER_DEFAULT_SCHEME` (default `bearerAuth`). Scopes stay spec-valid: only `oauth2`/`openIdConnect` schemes carry them, every other type gets `[]`, so the output validates against 3.0 and 3.1. **Path filtering:** `TINA4_SWAGGER_INCLUDE` documents only routes whose path starts with one of its comma-separated prefixes; `TINA4_SWAGGER_EXCLUDE` drops matching prefixes; framework internals (`/swagger`, `/__dev`) are always excluded. **OpenAPI 3.1 opt-in:** `TINA4_SWAGGER_OPENAPI` (default `3.0.3`) emits `3.1.0` when set to `3.1`/`3.1.0`. **Reusable component schemas:** register a shared shape with `Swagger::addSchema(name, schema)` and reference it from a route's `requestSchema` / `responseSchemas` metadata, extending the ORM-model `$ref` mechanism to arbitrary schemas. Identical behaviour and tests across all four frameworks. Zero new third-party dependencies. Full suite: 3,465 passing.

## v3.13.41 (2026-06-22) - Queue reservation/visibility timeout (at-least-once delivery)

A targeted fix for silent job loss in multi-replica / rolling-deploy setups. When a consumer reserved a queue message and then died before acknowledging - a crash, an OOM kill, a Kubernetes pod eviction - the message was stranded forever: never re-delivered, never retried, never dead-lettered. The file backend deleted the job on pop (lost outright); the MongoDB backend flipped the document to `processing` without advancing `available_at` and never re-evaluated it. Now a popped job is held as a reservation with `available_at = now + visibility_timeout` (plus a `reserved_at` stamp). If the consumer does not acknowledge in time, the next dequeue reclaims the abandoned reservation: it increments `attempts` and re-enqueues the job, or dead-letters it once it has hit `maxRetries`. A dead consumer can no longer strand a job - standard at-least-once delivery, the contract SQS and RabbitMQ already provide. The window is configurable via `TINA4_QUEUE_VISIBILITY_TIMEOUT` (default 300 seconds; `<= 0` disables the reclaim) or the per-queue `visibilityTimeout` option; `acknowledge()`/`failJob()`/`retryJob()` clear the reservation. RabbitMQ and Kafka are unchanged - the broker already owns redelivery there. Regression tests lock the behaviour in across all four frameworks (file backend: reclaim after the timeout, no reclaim before it, dead-letter past maxRetries, complete/fail clear the reservation, env override, disable-at-zero; MongoDB: dequeue advances `available_at` and the reclaim requeues or dead-letters). Zero new third-party dependencies. Full suite: 3,449 passing.

## v3.13.40 (2026-06-22) - MCP security hardening + Swagger/OpenAPI overhaul

A coordinated cross-framework release with two themes: MCP transport security and a full Swagger/OpenAPI sweep. **MCP security:** the built-in dev MCP server now authorises every request on the raw socket peer rather than a configured host name, closing a remote-reach surface where a debug box bound to `0.0.0.0` exposed the file and database tools to unauthenticated callers. The gate is two layers - a host-independent capability check (`TINA4_MCP`, else `TINA4_DEBUG`) and a per-request authorisation: loopback always passes, while a remote caller needs `TINA4_MCP_REMOTE=true` AND a token matching `TINA4_MCP_TOKEN` (fallback `TINA4_API_KEY`), sent as `Authorization: Bearer`, `X-MCP-Token`, or `X-Api-Key`. Every MCP surface returns 404 to a disallowed caller, the SQL tool is read-only (SELECT/WITH, no stacked statements), and the file tools are sandboxed to the project root. **Swagger:** the production on/off switch is wired for real - set `TINA4_SWAGGER_ENABLED=false` to disable `/swagger` and `/swagger/openapi.json` in any environment, or `true` to expose them in production (it falls back to `TINA4_DEBUG` when unset). Secured routes now carry a `bearerAuth` security requirement, so the documentation no longer presents protected endpoints as public. ORM models become reusable `components.schemas` referenced by `$ref` across all four frameworks. The spec is valid where it was not: wildcard and splat routes emit proper `{name}` path parameters, `operationId` values are de-duplicated, and WebSocket routes no longer leak an invalid method. **Swagger configuration:** `TINA4_SWAGGER_SERVERS` (comma-separated) drives a multi-server block, `TINA4_SWAGGER_UI_CDN` points the UI assets at a self-hosted mirror for air-gapped use, and the generator adds typed-parameter formats, enums, top-level tags, and multipart request bodies. **SqliteDocStore (new):** a pymongo-style document store with a zero-config SQLite fallback. `getCollection(name)` returns a real Mongo collection when a Mongo URI is set (`TINA4_MONGO_URI`, then `TINA4_SESSION_MONGO_URI`, then the legacy `TINA4_SESSION_MONGO_URL`), otherwise a SQLite-backed collection over a local file (`TINA4_DOC_STORE_PATH`, default `data/tina4_docstore.db`) - the call sites are identical, only the backend differs. It pushes filters down to JSON1 `json_extract` (equality, `$in`, `$nin`, `$gt`/`$gte`/`$lt`/`$lte`, `$ne`, `$exists`, `$regex`, `$or`, `$and`, dotted nested keys), supports `$set`/`$unset`/`$inc`/replace/upsert with lazy `sort`/`limit`/`skip`/projection cursors, ships a zero-dependency 12-byte ObjectId, and round-trips datetimes and ObjectIds so values stay queryable. Develop against the local store and switch to MongoDB in production by setting one env var. **Developer experience:** the blank-`TINA4_SECRET` warning now explains why it fired - the run was not detected as development - and gives both fixes (set `TINA4_SECRET`, or set `TINA4_DEBUG=true` to auto-generate one into `.env.local`); the legacy-env strict check now hints the names may come from a `.env` baked into a Docker image and points at `tina4 env --migrate`. **Session Mongo env parity:** the session and DocStore Mongo URI is canonical as `TINA4_SESSION_MONGO_URI` across all four frameworks, with `TINA4_SESSION_MONGO_URL` kept as a back-compat legacy alias (Python and PHP historically read `_URL`). **Tests:** new DB contract tests (execute raises on a bad statement, read-after-write, generator monotonicity, transaction bracketing) and a queue isolation contract (a job in one topic never leaks into another, and a queue on a fresh storage path starts empty). **Breaking:** the Swagger and MCP production gates are now enforced - if you relied on `/swagger` being reachable in production, set `TINA4_SWAGGER_ENABLED=true`, and a remote MCP caller now needs `TINA4_MCP_REMOTE=true` and a token. Zero new third-party dependencies. Full suite: 3,434 passing.

## v3.13.39 (2026-06-21) - Auto-migration, unified critical log level, fail-loud ORM, per-route WebSocket auth

A cross-framework parity sweep that hardens the data layer and tightens a few safe-by-default behaviours. **Migrations:** pending migrations can now run on startup, gated by `TINA4_AUTO_MIGRATE` and off by default so existing apps are untouched. A footgun pass adds numeric-aware ordering (so `10_` sorts after `2_`, not after `1_`), `CREATE TABLE` idempotency, a URL-safe `//` delimiter, and smart/curly-quote normalization in migration SQL before it runs. **ORM:** `save()`, `create()`, `QueryBuilder`, and the Mongo path now fail loud instead of swallowing errors - `save()` validates first and returns `false` with the reason on `getError()`, `create()` returns `false` when the write fails, and the silent fallbacks are gone. **Logging:** `critical` is now a first-class top-level severity, a new `Log::isEnabled($level)` lets callers skip building an expensive log payload, and logs default to stdout-only in production and container environments to avoid file bloat. **WebSockets:** a route can require authentication on the upgrade itself, before the socket is established. **Security:** the `/__dev/mcp` endpoint enforces its localhost guard and honors `TINA4_MCP_REMOTE`, and the built-in `Api` client strips the `Authorization` header on a cross-origin redirect and gains opt-in retry with backoff. **Env:** defaults align to the canonical `TINA4_` manifest with a uniform `.env.example` - CORS credentials are opt-in and AI hosts default to localhost. **Tooling:** the `tina4 metrics` coverage detection now counts full-package-path imports and short (3-character) class names, the complexity counter no longer over-counts string literals, and Kafka TLS/SASL config reaches the producer and consumer. Breaking: `critical` is now a top-level severity and the previous toggle is removed - update any logging configuration that relied on it. Full suite: 3,355 tests, zero failures.

## v3.13.38 (2026-06-19) - Coordinated security & robustness release

A large bundled release closing a cross-framework hardening sweep. **WebSockets:** the Redis backplane is now wired for real - local-first delivery, then a published envelope on the shared `tina4:ws` channel, relayed with an origin guard (no own-echo, no cluster loop) - and, critically, the backplane class is now PSR-4 autoloadable (it had never loaded). Plus an origin allow-list (`TINA4_WS_ALLOWED_ORIGINS`), an idle reaper (`TINA4_WS_IDLE_TIMEOUT`), resilient broadcast, OP_CONTINUATION frame reassembly, and SSE hardening (generator error mid-stream). **Sessions:** the `DatabaseSessionHandler` SQL injection is fixed - the client-controlled session id is no longer interpolated into SQL; every query is parameterized. Plus a log-loud-and-degrade backend-failure policy (`TINA4_SESSION_STRICT` to re-raise). **GraphQL/WSDL:** a SOAP `<!DOCTYPE>` is rejected before parsing (SOAP 1.1 forbids DTDs - closes the XML entity-expansion / external-entity surface), a recursion-depth guard (`TINA4_GRAPHQL_MAX_DEPTH`, default 50) catches deep queries **and** circular fragments, and resolver/SOAP faults are masked in production with the real cause logged (full detail only under `TINA4_DEBUG`). **Tooling:** a new `tina4 metrics` command reports the top-N code-health offenders with `--top/--json/--fail-on/--path`, and the coverage test-detection is now precise (a real `use`/FQCN import or defined-class reference, not a name-substring scan). Zero new third-party dependencies. Full suite: 3,219 passing.

## v3.13.37 (2026-06-18) - Dev-admin editor: Ruby + more syntax highlighting

The dev-admin code editor now highlights `.rb`/`.rs`/`.go`/`.java`/`.scss` (the CodeMirror bundle was missing those grammars). Also aligned the file-read language map to the Python master (scss->css, add rust/go/java, txt/csv/log->text, xml->html, shell variants, gemspec/rake->ruby, svg) and added no-extension `Dockerfile` detection. Dev-mode tooling only. Full suite: 3,078 passing.

## v3.13.36 (2026-06-18) - Instant WebSocket dev-reload (parity)

Dev-reload is now a WebSocket push, matching Python. `tina4 serve` POSTs `/__dev/api/reload`; `DevAdmin` invalidates OPcache for the changed file and re-discovers routes in-process (`RouteDiscovery::rescan`, no respawn, same PID), then broadcasts `{type, file, mtime}` over `/__dev_reload`. The injected client is WebSocket-primary - instant reload, CSS hot-swap, and it only falls back to the `/__dev/api/mtime` poll when the socket drops. `Router` registers `(method, path)` with replace-in-place semantics so the re-loaded handler wins. Debug-mode only - production is untouched. Full suite: 3,078 passing.

## v3.13.35 (2026-06-17) - Live MCP endpoint for AI agents

The built-in MCP server is now actually reachable. Its 48 dev tools (live DB queries, sandboxed file I/O, route list, project overview, docs search) were fully built but never mounted. `DevAdmin::register()` now mounts `/__dev/mcp` (JSON-RPC) + `/__dev/mcp/sse` in debug mode, so an AI agent (Claude Desktop/Code) gets live access scoped to the running project. The SSE handshake was made SAPI-safe for the built-in server. 15 new tests; full suite 3,064 passing.

## v3.13.34 (2026-06-17) - Store images + dual-port test

Fixed blank product images in the example store: the storefront templates read `product.imageUrl` (camelCase) but `toDict()` emits snake_case `image_url`. Aligned the templates to `image_url` (matching the API and the Python store). Corrected stale env-var names in `example/.env.example` (notably `SECRET` -> `TINA4_SECRET`, which PHP rejects at boot). Added `DualPortReloadTest` locking in the AI dual-port dev mode (main port hot-reloads; port+1000 is the stable AI port). Full suite: 3,049 passing.

## v3.13.33 (2026-06-17) - Queues: priority pop + automatic dead-lettering (Warning: behavioural change)

**Behavioural change.** `$job->fail()` now re-enqueues (incrementing `attempts`) until `attempts >= maxRetries`, then dead-letters - a `consume` loop retries `maxRetries` times automatically. `pop`/`consume` are now priority-ordered (was FIFO); new additive `retryBackoff` config. Bug fix: `Job::$topic` is now **public** (was private -> fatal when read). Only the file backend changed. Queue chapter rewritten to match. Full suite: 3,046 passing.

## v3.13.32 (2026-06-17) - Caching: per-query bypass + X-Cache headers + string-middleware (chapter rewritten)

Added a per-query bypass - `$db->fetch(..., noCache: true)` (also `fetchOne`/`fetchAll`) skips lookup + store. `ResponseCache` now sets `X-Cache: HIT|MISS` + `X-Cache-TTL`, and the `"ResponseCache:300"` string-middleware form now works (parity with Python/Ruby) - this also fixed a dispatch bug where the response cache's store step never ran on the route path. The KV helpers live in `\Tina4\Middleware\`. The caching chapter was rewritten to match code (real `cacheStats()` shapes, all seven backends + file fallback, the three cache layers, accurate env/defaults), dropping earlier aspirational claims. Full suite: 3,035 passing.

## v3.13.31 (2026-06-17) - Version alignment (no functional change in PHP)

Cross-framework version alignment with the Ruby request/response parity release. PHP's request body, query, headers, cookies, file uploads (raw-bytes `content`), and response surface were already in parity - no behavioural change here. Full suite: 3,024 passing.

## v3.13.30 (2026-06-16) - Typed route params coerce + /__dev auth-bypass fixed (Warning: behavioural change)

**Behavioural change.** Typed path params now arrive coerced: `{id:int}` -> `int`, `{price:float}` -> `float` (other types and untyped params stay strings; matching unchanged). `compilePath()` computed the param-type map but `addRoute()` dropped it, so the existing cast in `matchInTable()` was dead code and `{id:int}` arrived as the string `"42"` - now wired through, bringing PHP in line with Python/Ruby/Node. Separately, a bug fix: the dev-admin auth bypass tested `$request->url` (always the full `scheme://host/path`) so it never matched - a write to `/__dev/...` (and the gallery prefixes) returned 401 instead of bypassing; it now tests `$request->path`. Full suite: 3,024 passing.

## v3.13.29 (2026-06-16) - Live API search finds magic methods + ranks qualified queries

Parity with the Python master fix for the `api_*` live-reflection tools (what AI assistants query for real signatures):

- **Magic methods are now indexed.** `Frond::addFilter` / `addGlobal` / `addTest` dispatch through `__call`/`__callStatic`, so the token parser never saw them. `Docs` now reads `@method` docblock tags (and `Frond` declares them, which also helps IDE autocomplete), so `api_method("Frond", "addTest")` returns `addTest(string $name, callable $fn)`.
- **Class-qualified ranking.** `api_search("Frond.addTest")` now ranks `Frond::addTest` first - the owning class, fqn segments, and an exact `Class.method` match are scored.
- **Natural-name lookups.** `api_class`/`api_method` resolve a bare class name (`Database`) and leading-backslash variants, not just the exact fqn.

The bundled AI skills now tell assistants to query `api_*` before guessing. Full suite: 3,014 passing.

## v3.13.26 (2026-06-16) - pooling fixes: standalone writes auto-commit + independent pooled PostgreSQL connections

**Behavioural default change.** A standalone write made **outside** an explicit transaction now auto-commits on its own connection before returning - the default `autoCommit` is flipped to *on* across all adapters. Previously autocommit was off by default, which broke connection pooling: a standalone write stayed uncommitted on one pooled connection while the next read round-robined to another and saw nothing. Explicit transactions (`startTransaction`/`commit`/`rollback`) stay atomic - MySQL/MSSQL suspend driver autocommit for the duration of the transaction, and Firebird's commit branch is gated on `transaction === null`. Set `TINA4_AUTOCOMMIT=false` for strict manual-commit mode (per-connection override: `Database::create($url, autoCommit: false)`).

**PostgreSQL pooling fix.** `pg_connect()` was reusing a single libpq connection for every adapter that shared a DSN, so a `pool` of N adapters all shared **one** connection - and closing one broke the rest. Pooled adapters now each open an independent connection (`PGSQL_CONNECT_FORCE_NEW`), matching Python, Node, and Ruby.

Verified live on PostgreSQL: standalone write visible from a separate connection, explicit rollback discards, explicit commit persists, and pooled standalone writes visible across every round-robin connection. Full suite: 3,011 passing.

## v3.13.24 (2026-06-15) - unified cache backends across response, KV, and persistent DB cache

The response/KV cache now supports **seven backends**, selected by `TINA4_CACHE_BACKEND`: `memory` (default), `file`, `redis`, `valkey`, `memcached`, `mongodb`, and `database`. `TINA4_CACHE_URL` carries the connection string for `redis`/`valkey`/`memcached`/`mongodb`, or a SQL URL for the `database` backend (which falls back to `TINA4_DATABASE_URL`). Credentials can be embedded in the URL (`redis://user:pass@host`, `redis://:pass@host`, `mongodb://user:pass@host`) or supplied via `TINA4_CACHE_USERNAME` / `TINA4_CACHE_PASSWORD` (mirroring `TINA4_DATABASE_USERNAME`/`_PASSWORD`); memcached is unauthenticated. The usual `TINA4_CACHE_TTL` (60), `TINA4_CACHE_MAX_ENTRIES` (1000), and `TINA4_CACHE_DIR` (`data/cache`) still apply.

**Graceful fallback:** if a configured backend's driver is missing or the service/credentials are unreachable or wrong, the cache logs a warning and falls back to the **file** backend - a real persistent cache, never a silent no-op.

The **persistent DB query cache** (`TINA4_DB_CACHE=true`) now routes through the same backend set via `TINA4_DB_CACHE_BACKEND` + `TINA4_DB_CACHE_URL`, so multiple instances share one cache with global write-invalidation. `cacheStats()` now reports a `backend` field alongside `mode`.

Full suite: 3,010 tests passing.

## v3.13.23 (2026-06-15) - request-scoped DB query cache, on by default

A new **request-scoped query cache** protects your database from rapid repeat reads. Within a single request, identical `SELECT`s and ORM reads are deduped automatically - the DB is hit once and subsequent identical reads are served from memory. The cache is **cleared at the start of every request** (so it never serves stale rows across requests) and **flushed on any write** (insert/update/delete/execute). For non-request contexts (scripts, workers) a short safety TTL applies.

It is **on by default** via `TINA4_AUTO_CACHING=true` (off-switch `TINA4_AUTO_CACHING=false`); the in-request TTL is `TINA4_AUTO_CACHING_TTL` (default 5 seconds). The existing `TINA4_DB_CACHE` (default `false`) remains the separate *persistent* cross-request cache (TTL `TINA4_DB_CACHE_TTL`, default 30s) and is not cleared per request. `cacheStats()` now reports a `mode` field: `"request"` (default), `"persistent"`, or `"off"`.

**Also fixed:** the `\Tina4\Middleware\cache_get/cache_set/cache_delete/cache_clear/cache_stats` helpers now autoload on a plain `require` - previously they fataled with "undefined function" until the `ResponseCache` class had been touched.

Full suite: 2,992 tests passing.

## v3.13.21 (2026-06-15) - docs: `render()` corrections + version re-sync

Documentation consistency pass - no behavior change. References to a `$response->template()` *method* (which never existed) are corrected to **`$response->render()`** - the real method; `template` is only the route-level binding, not a response method. Fixed across the AI guide, `llms.txt`, and the gallery page. Version re-synced to 3.13.21 with the other frameworks (this release also carries a Python-side JWT-secret security hardening).

Full suite: 2,433 tests passing.

## v3.13.19 (2026-06-15) - return domain objects, construct from JSON, and one database binder

Three ergonomic improvements surfaced by the live side-by-side review of the book's own examples across all four frameworks.

### `$response(...)` serializes domain objects

Return an ORM model, an array of models, or a query result straight from a route - Tina4 serializes it to JSON. No more hand-rolled `toDict()` / `toJson()`:

```php
Router::get('/api/users', function ($request, $response) {
    return $response((new User())->all());     // array of models -> JSON array
});
```

A single model becomes a JSON object; an array of models or a `DatabaseResult` becomes a JSON array. Plain arrays and strings behave exactly as before - purely additive. (`Response::json()` still pretty-prints.)

### Construct a model from JSON, or data-first

```php
new User('{"name": "Alice"}');     // JSON object string -> one record
new User(['name' => 'Alice']);     // array data-first (NEW - no need for the data: arg)
new User(data: ['name' => 'Alice']); // still works
new User($db, ['name' => 'Alice']);  // still works ($db first)
```

The first constructor argument is now type-detected (a `DatabaseAdapter`, an array, or a JSON string). Passing a **list** to a single-record constructor throws `InvalidArgumentException`. To build many records, map over the list.

### Warning: Breaking - one database binder: `bindDatabase`

The ORM-to-database binder is now **`bindDatabase`** (was `ORM::setGlobalDb`). The default is unchanged - models still auto-bind to `TINA4_DATABASE_URL` (via `Database::fromEnv()`), so apps relying on the `.env` default need **no change**.

```php
// Most apps: nothing to do - the .env default is auto-bound.

\Tina4\ORM::bindDatabase(Database::create('sqlite:///app.db'));   // override the default

// Register a NAMED connection and point a model at it:
\Tina4\ORM::bindDatabase(
    Database::create('postgres://.../analytics', username: 'u', password: 'p'),
    name: 'analytics'
);

class Visit extends \Tina4\ORM {
    public \Tina4\Database\DatabaseAdapter|string|null $_db = 'analytics';  // uses the analytics connection
}
```

`bindDatabase($db, name: '...')` registers a named connection; a model selects it with `$_db = '...'`. A missing named connection throws a clear error.

**Migration:** rename `\Tina4\ORM::setGlobalDb(...)` -> `\Tina4\ORM::bindDatabase(...)`. That is the only change.

Full suite: 2,433 tests passing. Shipped with parity across all four frameworks.

## v3.13.18 (2026-06-15) - ORM relationship + QueryBuilder fixes + boolean param binding

Found by the live side-by-side validation against PostgreSQL.

- **QueryBuilder `first()` / `count()` returned null/0** even with matching rows - `get()` returns a `DatabaseResult` but `first()`/`count()` read `$result['data']` (raw-array shape). All three now consume the result via a shared `extractRecords()`: `first()` returns the row, `count()` the integer, and `groupBy().get()` returns every group.
- **`belongsTo` returned null for a snake_case FK column** under autoMap - the lookup read `$this->{column}` but autoMap stores the value under the camelCase property. It now reverse-maps column -> property, so the documented `$foreignKeys=['author_id'=>'Author']` form resolves the parent (lazy `$post->author`, explicit, and eager `include:['author']`).
- **`fetch()` corrupted SQL that already ended in `LIMIT`** - it appended `LIMIT 100 OFFSET 0` unconditionally (`... LIMIT 1 LIMIT 100`), PG errored, the adapter swallowed it -> empty result. It now skips the append when a trailing `LIMIT` is present.
- **Bound PHP booleans are normalised** to the literal the column accepts - `'t'`/`'f'` on PostgreSQL's native `BOOLEAN`, `1`/`0` on the integer/BIT-backed engines (SQLite, MySQL, MSSQL, Firebird). Previously `fetch('... WHERE active = ?', [false])` bound `''` and PG rejected it.
- Doc: `DatabaseUrl` docstring corrected to `postgres://` / `postgresql://` (not `pgsql://`).

Python/Ruby/Node were already correct on the boolean binding (verified live). Full suite: 2,416 passing.

## v3.13.17 (2026-06-15) - PostgreSQL: native-type reads + `execute()` reports real failure

Two fixes found by the live side-by-side validation against PostgreSQL.

### Reads return native PHP types (not strings)

`ext-pgsql` returns every column as a string - `id` as `"1"`, a boolean as `"t"`, floats as `"12.50"`. A Tina4 app written on SQLite (native-ish types) silently changed behaviour when moved to PostgreSQL, and diverged from Python/Node which return native types. `PostgresAdapter` now coerces each column from its PG type: `int2`/`int4`/`int8` -> `int`, `bool` -> `bool`, `float4`/`float8`/`numeric` -> `float` (nulls preserved; `bytea` unchanged). So `$result[0]` is now `{"id":1,"active":true,...}` instead of all-strings. (`timestamp`/`date`/`json`/`uuid` stay strings - a minor diff vs Python's datetime objects.)

### `execute()` propagates failure

`Database::execute()` returned `true` unconditionally for a plain write/DDL, discarding the adapter's boolean result - so a failed INSERT/UPDATE/DELETE/DDL reported success. (Python/Ruby/Node were already correct: their adapters *raise* and the facade catches; PHP adapters *return false*, which the facade ignored.) It now returns `false` and populates `getError()` from the adapter when the statement fails. A write affecting 0 rows is still a success.

Full suite: 2,405 passing. Python/Node already had both behaviours (Ruby ships the native-reads half), so this is primarily a PHP release.

## v3.13.16 (2026-06-15) - `createTable()` works on PostgreSQL + `DatabaseResult` index access

Found by the live documentation-verification pass - running the book's own samples against a real PostgreSQL database. The documented code-first schema path, `ORM::createTable()`, was silently broken on PostgreSQL: it ignored the model entirely, emitted a hardcoded SQLite `INTEGER PRIMARY KEY AUTOINCREMENT`, PG rejected it, and it returned `true` while creating **no table**.

### `createTable()` is now engine-aware

It now derives the DDL from the model's typed properties:

- **datetime -> `TIMESTAMP`** on PostgreSQL/Firebird (no `DATETIME` there); `DATETIME` on SQLite/MySQL/MSSQL.
- **bool -> native `BOOLEAN`** (PostgreSQL/MySQL), `BIT` (MSSQL), `INTEGER` (SQLite/Firebird); boolean `DEFAULT`s engine-aware (`TRUE`/`FALSE` vs `1`/`0`).
- Auto-increment translated per engine (`SERIAL` on PostgreSQL) via `SqlTranslation`.
- **A failed `CREATE` now returns `false`** (with a post-create `tableExists` re-check + `Log::error`) instead of reporting success.

`DatabaseResult` already implements `ArrayAccess`, so `$result[0]` works (no change needed there).

Verified against PostgreSQL 16: a model with `id` (auto-increment) + string + bool + datetime creates, inserts, and round-trips natively (`SERIAL`, `boolean`, `timestamp`; `WHERE active = TRUE` matches). New `CreateTablePostgresTest` (PG-gated). Full suite: 2,400 passing. Shipped with parity across all four frameworks.

## v3.13.14 (2026-06-13) - Logs reach stdout in containers + per-request logging + schema-qualified tables (#48)

**Cross-framework release (all four).** Deployed Docker containers were getting no application logs. In production PHP set `Log::$stdout = false` (logs went only to `logs/tina4.log` inside the container), never read `TINA4_LOG_LEVEL`, and didn't flush stdout. `docker logs` reads PID 1 stdout - so it was empty. A follow-on report - the dev server going silent after startup - surfaced a second gap: requests were never logged.

### PHP also: #119 - legacy-env guard crash under the built-in server

`App::checkLegacyEnvVars()` wrote its migration message with `fwrite(STDERR, ...)`. `STDERR` is only auto-defined for the `cli` SAPI - under `cli-server` (the built-in dev server) a bare `STDERR` in `namespace Tina4` resolved to the undefined `Tina4\STDERR`, so a user with a stray legacy var (e.g. `SMTP_HOST`) in `.env` got `Uncaught Error: Undefined constant "Tina4\STDERR"` instead of the actionable "rename these vars" message. Now writes to the `php://stderr` stream (available in every SAPI). The same latent pattern in `MCP.php` was fixed alongside. New `cli-server` subprocess regression test reproduces it.

### Per-request logging - on by default in dev

Every request now logs one line through `Tina4\Log` (-> stdout), on by default in dev and opt-in for production via `TINA4_LOG_REQUESTS`:

```
2026-06-12T10:15:03.221Z [INFO   ] GET /api/users -> 200 (12.3ms)
```

`Router::dispatch()` emits it at the end of every request. Format is identical across all four frameworks: `METHOD /path -> STATUS (Nms)`. Default: on under `TINA4_DEBUG`, off in production; `TINA4_LOG_REQUESTS=true`/`false` overrides. The `RequestLogger` middleware's line now includes the status code for parity.

### What changed (stdout)

1. **stdout is ON by default** (was: only when `TINA4_DEBUG=true`). The default-case in `Log::configure()` now sets `$stdout = true`. `TINA4_LOG_OUTPUT=file` still opts out.
2. **`Log::configure()` now reads `TINA4_LOG_LEVEL`** from the environment (it previously ignored it). Default level is **INFO** (was effectively DEBUG).
3. **stdout is flushed** - `fflush()` after each `fwrite()` so logs appear immediately under the long-running built-in server instead of sitting in the stream buffer.
4. **Production stdout is clean JSON** - `writeStdout()` no longer prepends ANSI colour when not in human-readable mode, so aggregators can parse the line.

```php
// In a container (TINA4_DEBUG unset), default config:
\Tina4\Log::info("worker started");
// pre-v3.13.14: only in logs/tina4.log inside the container -> docker logs empty
// v3.13.14:    {"timestamp":"...","level":"INFO","message":"worker started"} on stdout
```

### Why it spanned all four

The bug was the same architectural decision in every framework - production logged to a file (or suppressed stdout) when a container's stdout *is* the log sink:

| Framework | Pre-v3.13.14 cause | Fix |
|---|---|---|
| Python | `not _is_production` gate suppressed stdout; default ERROR | stdout always on (flushed); default INFO |
| PHP | `$stdout = $development` (file-only in prod); no `TINA4_LOG_LEVEL` read | stdout default on + `fflush`; reads `TINA4_LOG_LEVEL`; default INFO |
| Ruby | stdout written but never flushed (block-buffered on non-TTY); default ALL | `$stdout.sync = true`; default INFO; accepts plain + bracket names |
| Node | `!isProduction()` gate suppressed console; default DEBUG | console always on; production emits JSON; default INFO |

The Rust `tina4` CLI was already correct (inherits child stdio).

### Schema-qualified tables (#48) + a PostgreSQL `fetch()` regression

Issue #48 - *"Database Table Does Not Exist"* on PostgreSQL. A model whose table lives in a non-default schema (`gift_cards.gift_card`, MSSQL `dbo.widget`, MySQL `otherdb.table`, SQLite ATTACH `extra.widget`) was invisible to the framework's introspection. `tableExists`, `getTables`, and `getColumns` hardcoded the default namespace (`public`) and matched the whole dotted string as one flat name - so plain reads worked, but `createTable`, migrations, and auto-CRUD were blind to the table and reported it missing.

All introspection is now schema-aware on every affected engine:

- **PostgreSQL** - `tableExists` uses `to_regclass()` (honours schema + `search_path`); `getColumns` filters by `table_schema`; `getTables` lists every non-system schema and returns non-`public` tables schema-qualified.
- **MySQL** - schema = database; a qualified name checks that catalog, a bare name defaults to `DATABASE()`.
- **MSSQL** - honours `dbo.table`; a bare name matches in any schema.
- **SQLite** - honours an ATTACH alias (`extra.widget`) for both `tableExists` and `getColumns`.
- **Firebird** - N/A (no schemas).

Verified against a live PostgreSQL 16 container: `tableExists('gift_cards.gift_card') -> true`, `getTables -> ['gift_cards.gift_card', 'gift_cards.transaction']`, `getColumns -> 12 columns` - identical results across all four frameworks.

> **A v3.13.12 regression surfaced while cross-checking #48.** `PostgresAdapter` referenced `stripTrailingSemicolons()` (added in v3.13.12) and the new `splitSchema()` but never mixed in `SqlNormalizerTrait` - so **every PostgreSQL `fetch()` / `fetchOne()` / `getColumns()` fatalled** with *"Call to undefined method"*. It shipped silently because PHP's PostgreSQL test suite skips without a live server. Fixed with a one-line trait mix-in and pinned by server-free reflection guards that assert all five SQL adapters expose the normalizer helpers - so this can never regress unnoticed again.

### Tests

- PHP: 2,394 passed (+63 new - stdout/level/file gating; request-log format + gate; #119 cli-server repro + the previously-unregistered LegacyEnvGuard suite now gated in CI; #48 schema-qualified introspection + PG `SqlNormalizerTrait` regression guards)
- Family: Python 2,829 | PHP 2,394 | Ruby 2,999 | Node 3,628 - **11,850 total, zero regressions.**

---

## v3.13.13 (2026-06-11) - PHP only: large-response truncation fix

**PHP-only release.** Python, Ruby, and Node stay at v3.13.12 - the bug is specific to PHP's built-in socket server, which is the only one of the four frameworks that hand-rolls a non-blocking socket write loop. Python (asyncio `StreamWriter.drain()`), Ruby (WEBrick), and Node (`node:http`) all delegate body writes to a server that handles a full send buffer correctly, so none of them can hit this.

### Responses larger than the OS send buffer are no longer truncated

`Tina4\Server` (the standalone HTTP server behind `tina4 serve`, including when run as an nginx upstream) wrote responses with a non-blocking `fwrite()` loop. On a non-blocking socket, `fwrite()` returns `0` when the OS send buffer is full - this is **EAGAIN ("try again")**, *not* a closed socket. The pre-v3.13.13 loop treated `0` as fatal and `break`ed mid-body:

```php
while ($written < $total) {
    $n = @fwrite($client, substr($httpResponse, $written));
    if ($n === false || $n === 0) {
        break;   // BUG: 0 is "buffer full", not "socket closed"
    }
    $written += $n;
    // ...only waited for drain AFTER a successful write
}
```

Symptom: a ~4 MB attachment download returned `200` with the correct `Content-Length` but only part of the body (the cutoff varied run-to-run - we saw 2.31 MB and 1.30 MB), nginx logged `upstream prematurely closed connection while reading upstream`, and the browser showed a failed download. Anything larger than the send buffer (~200 KB-1 MB depending on platform) was affected - the dev-admin JS bundle had hit a related case.

### The fix

Body writes now go through `Server::writeFully()`, which:

- On `fwrite() === 0`, **waits for the socket to become writable** (`stream_select` on the write set, 5 s no-progress timeout) and retries, instead of bailing.
- Only gives up on a real error (`false`) or a client that has genuinely stopped reading for 5 s.
- Writes in 512 KB chunks so it doesn't recopy the entire remaining tail on every iteration (O(n) instead of O(n^2) for large bodies).

```php
$n = @fwrite($client, substr($data, $written, 524288)); // 512KB
if ($n === false) break;                 // real error
if ($n === 0) {                          // buffer full - wait, don't quit
    $sw = [$client]; $sr = []; $se = [];
    if (@stream_select($sr, $sw, $se, 5) === 0) break; // 5s no progress -> gone
    continue;
}
$written += $n;
```

The error-response path (`sendHttpError`) routes through the same helper.

### Why PHP only - cross-framework verification

| Framework | Built-in server | Body write | Truncation risk |
|---|---|---|---|
| **PHP** | raw `stream_socket_server` | non-blocking `fwrite` loop | [ ] **was buggy** -> fixed |
| Python | asyncio `start_server` | `write()` + `await drain()` | [x] safe |
| Ruby | WEBrick | blocking `IO#write` | [x] safe |
| Node | native `node:http` | atomic `res.end(buffer)` | [x] safe |

### Tests

- New `tests/ServerLargeResponseTest.php`: pushes 4 MB through a deliberately stalled reader (via `pcntl_fork`) and asserts every byte arrives. Verified to **fail on the old loop** (truncated at the 8 KB socketpair buffer) and **pass on the fix** (full 4 MB).
- PHP: 2,331 passing.

> Housekeeping caught alongside this fix: the CI test invocation (`vendor/bin/phpunit`, xml-file-list mode) ran fewer tests than `composer test` (directory mode), so newly-added test files could silently skip CI. The v3.13.12 SQL-normalizer tests and this release's socket test are now registered in `phpunit.xml`; fully reconciling the two invocations is tracked separately.

---

## v3.13.12 (2026-06-11) - SQL safety + implicit ORM binding + `fetchAll` correctness

Three high-impact fixes that close out long-standing footguns. All three ship with full parity across all four frameworks.

### `fetchAll` actually fetches ALL rows now (no silent 100-row truncation)

Pre-v3.13.12 the convenience method defaulted to `$limit = 100` and silently truncated. The name says `fetchAll` - it should fetch them all:

```php
// 150 rows in the table
$db->fetchAll("SELECT * FROM rows");
// pre-v3.13.12: returns 100 rows, silently drops the other 50
// v3.13.12:    returns all 150 rows
```

The new default is `$limit = 0`, which all six adapters (SQLite, PostgreSQL, MySQL, MSSQL, Firebird, ODBC) now interpret as "no pagination injection" - your SQL runs verbatim. To opt back into a cap, pass an explicit `$limit`:

```php
$db->fetchAll("SELECT * FROM events", [], 500);   // capped at 500
$db->fetchAll("SELECT * FROM users");             // all rows
```

`$db->fetch()` (the paginated sibling that returns a `DatabaseResult` with count metadata) keeps its 100-row default - pagination is its job. Only the `fetchAll` convenience changed.

**Breaking change**: callers who relied on the silent 100-row cap now get every row. For very large tables, switch to `fetch()` (which paginates with metadata) or pass an explicit limit.

### Trailing `;` is now stripped from user SQL in `fetch()` / `fetchOne()`

The framework appends `LIMIT n OFFSET m` to the user-supplied query (and wraps it in `SELECT COUNT(*) FROM (...) AS subq` for the count probe). When the user's query already ended with a `;`, both rewrites broke:

```php
$db->fetch("SELECT * FROM users;");
// pre-v3.13.12: syntax error near "LIMIT" - the appended LIMIT followed a ;
// v3.13.12:    works - trailing ; is stripped before LIMIT is appended
```

The strip is conservative: only trailing whitespace + semicolons are removed (any number of them, including `;;`), nothing inside the statement is touched. Parameters and quoting are unchanged - the existing parameter-binding defense against injection still does all the heavy lifting.

The shared logic lives in a new `\Tina4\Database\SqlNormalizerTrait` and is `use`d by all five adapters: PostgreSQL, MySQL, SQLite, MSSQL, Firebird.

### Implicit ORM binding from `TINA4_DATABASE_URL`

PHP already auto-discovered `TINA4_DATABASE_URL` on adapter init - this release simply documents and pins it as parity behaviour. When the env var is present, the first ORM model call binds the default adapter; an explicit `\Tina4\Database\Adapter` instance still takes precedence and can be used to bind a second database.

### Cross-framework parity

| Fix | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| `fetch_all`/`fetchAll` returns ALL rows by default | [x] `limit=0` default | [x] `$limit = 0` default | [x] `limit: nil` default | [x] already correct (`limit?` undefined) |
| Strip trailing `;` from fetch SQL | [x] shared helper on `DatabaseAdapter` | [x] `SqlNormalizerTrait` on 5 adapters | [x] `Tina4::Database.strip_trailing_semicolons` | [x] exported `stripTrailingSemicolons` |
| Implicit ORM binding from env | [x] already worked | [x] already worked | [x] **fixed** (wired `auto_discover_db`) | [x] already worked |

### Tests

- Python: 2,811 passed (+24 new)
- PHP: 2,316 passed (+13 new)
- Ruby: 2,980 passed (+18 new)
- Node: 3,612 passed across 95 files (+16 new)

**11,719 tests across the family, +71 new for v3.13.12, zero regressions.**

---

## v3.13.11 (2026-06-11) - ORM correctness pass (parity bump)

**No PHP source changes.** This release is a parity-version bump alongside Python's ORM correctness pass. Each issue in the Python report was checked against PHP and found to be either already-correct or N/A for the PHP framework.

### Per-issue audit

- **#50.1 - Callable field defaults** -> **N/A**. PHP property defaults must be constant expressions in declarations (`public string $foo = 'bar';` is allowed; `public DateTime $foo = new DateTime();` is not). The Python/Ruby callable-default pattern doesn't apply.
- **#50.2 - `save()` correctly handles natural-key INSERTs** -> **already correct**. `Tina4\ORM::save()` (line 363) already routes through `recordExists($pkValue)` for natural-key models. The Python bug was specifically about that decision branch; PHP's branch was already right.
- **#49 - PostgreSQL error visibility follow-on** -> **N/A**. The cascade behaviour is psycopg2-specific (DB-API 2.0 implicit transactions). PHP's `pg_query` uses libpq in autocommit mode; every statement is its own transaction, so the cascade never happens.
- **BooleanField engine-aware DDL** -> **N/A**. PHP's `ORM::createTable()` is a minimal stub that creates a PK-only table - full schema is migration-driven, so the user controls the bool column type explicitly in their migration SQL.

### Tests

2,888 passed - unchanged from v3.13.9.

---

## v3.13.9 (2026-06-10)

Non-destructive AI installer - `AI::installSelected()` / `AI::installAll()` no longer clobber the user's `CLAUDE.md`. They write (or refresh) a marker-bracketed Tina4 skill block and leave the rest of the file alone.

### The bug

Pre-v3.13.9 the installer wrote a full developer guide to `CLAUDE.md` (and to `.cursorules` / `.github/copilot-instructions.md` / `.windsurfrules` / `CONVENTIONS.md` / `.clinerules` / `AGENTS.md` / `.antigravity/context.md`) on every run, clobbering whatever the user had put there. If a user kept project-specific notes in `CLAUDE.md`, re-running the installer wiped all of it.

### The fix

A marker-bracketed skill block - HTML comments for `.md` files, `#`-prefixed line comments for rule files:

```markdown
<!-- tina4-skills:start -->
## Tina4 Skills
- **tina4-maintainer** - Read `.claude/skills/tina4-maintainer/SKILL.md` for framework-level changes.
- **tina4-developer** - Read `.claude/skills/tina4-developer/SKILL.md` before building features.
- **tina4-js** - Read `.claude/skills/tina4-js/SKILL.md` for frontend work.
<!-- tina4-skills:end -->
```

Four behaviours:

1. **Fresh install** -> write the framework guide plus the skill block.
2. **Marker refresh** (idempotent) -> file exists with our markers -> replace only the bracketed block.
3. **One-time migration** -> file starts with the pre-v3.13.9 framework header -> replace the old dump with the new framework guide + skill block.
4. **Preserve user content** -> file exists with the user's own content (no markers, no old header) -> append the skill block to the end, leave everything else verbatim.

The actual skill content under `.claude/skills/tina4-*/SKILL.md` still gets cleanly overwritten - those are framework-owned packages, not user notes.

### Same algorithm in Python / Ruby / Node

Identical four-branch logic, identical marker syntax, identical canonical action verbs in the log output. Skill content stays consistent across the family.

### Tests

11 new tests in `tests/AIInstallerTest.php` (verified via reflection so private helpers stay private). All four branches plus marker detection, block replacement, idempotency, old-header detection, and rule-file vs markdown-file behaviour.

2,888 passed - no regressions.

### What you'll see when you re-install

```
[OK] Migrated (replaced old framework dump in) CLAUDE.md   <- first run after upgrade
[OK] Refreshed skill block in CLAUDE.md                     <- every subsequent run
[OK] Appended skill block to CLAUDE.md                      <- user-curated file
```

---

## v3.13.7 (2026-06-10)

Two changes from the 24rent app-platform team (PLATFORM-2159) - one observability hook, one production-safety fix. Both ship across **all four frameworks** with identical event payload shape.

### NEW: `tina4.request.error` event

When `Router::dispatch()` catches a `Throwable`, it now emits `tina4.request.error` **before** rendering the 500 page. Listeners receive an assoc array `['exception' => $e, 'request' => $request]` and can ship the failure to CloudWatch / Sentry / Slack - even though the framework caught it.

```php
use Tina4\Events;
use Tina4\Log;

Events::on('tina4.request.error', function ($payload) {
    /** @var \Throwable $e */
    $e = $payload['exception'];
    /** @var \Tina4\Request $request */
    $request = $payload['request'];

    Log::error(sprintf(
        'Route error: %s: %s',
        $e::class,
        $e->getMessage()
    ), [
        'method' => $request->method ?? null,
        'path'   => $request->path ?? null,
    ]);
    // ...or POST to your centralised logging pipeline
});
```

- **Fires for caught route throwables.** Does NOT fire for 404s - those aren't server errors.
- **Listener errors are swallowed + warning-logged** so a broken listener can't break the 500 render.
- **Listeners fire in priority order** (higher priority first, matching `Events::on($event, $cb, priority: N)`).
- **Identical event name + payload across Python / Ruby / Node** - only the per-language syntax differs.

The Router also now calls `Log::error` itself with the exception class, message, method, and path. Previously route exceptions were swallowed without any framework-side log; tail-the-log workflows now see them.

### FIX: Stack trace removed from production 500 body (CWE-209)

Before v3.13.7, an unhandled route exception in PHP would render `$e->getMessage() . "\n" . $e->getTraceAsString()` into the 500 response body - absolute file paths, full call chain - **regardless of `TINA4_DEBUG`**. That's [CWE-209 / OWASP A05](https://cwe.mitre.org/data/definitions/209.html): information disclosure.

<div v-pre>

The framework's own `Tina4/templates/errors/500.twig` now guards the trace block with `{% if error_message %}`. When `TINA4_DEBUG=false`, the Router passes an empty `error_message` and the trace block doesn't render. The trace stays in `Log::error` (server-side) and reaches observability via the new event.

</div>

When `TINA4_DEBUG=true`, the rich `ErrorOverlay` page is unchanged.

### Tests

Six new tests in `tests/RouterErrorEventTest.php`: event payload shape, behaviour with no listeners, listener priority order, no traceback markers in prod body, request_id still surfaces, listener-error safety.

- 2,877 tests passing, no regressions.

### Background

Reported by DevProx on the 24rent platform - they centralise observability by scraping structured JSON lines from stderr -> CloudWatch -> a Slack notifier. Route-level exceptions weren't surfacing because the framework caught them silently. The event hook fixes that without forcing any team's logging convention; the trace-leak fix is independently a security concern.

---

## v3.13.6 (2026-06-09)

Parity-version bump alongside Python's #46 / #47 fixes. **No PHP source changes** - both issues were verified against the PHP codebase and required no action here.

### #46 - PostgreSQL transaction cascade (no fix needed)

The cascade behaviour that prompted Python's fix is psycopg2-specific (DB-API 2.0 mandates an implicit transaction on first statement). PHP's `pg_query` / `pg_query_params` use libpq in autocommit mode by default - each statement is its own transaction, so a failed query does not poison subsequent ones.

`PostgresAdapter::query()` already populates `$this->lastError` from `pg_last_error()` on every failure, accessible via `$db->getError()`:

```php
$db = \Tina4\Database\Database::create('postgres://localhost:5432/mydb');
$db->fetch("SELECT * FROM does_not_exist");
$error = $db->getError();  // already populated - has been since 3.x
```

### #47 - Driver install hints (no change needed)

PHP's driver-missing exceptions already include OS-level install guidance (`sudo apt-get install php-pgsql`, `brew install php`). PHP database drivers are extensions, not Composer packages, so the Python/Ruby/Node-style "extras" pattern doesn't apply.

### Tests

2,871 passing - no regressions.

---

## v3.13.5 (2026-06-05)

Frond static-facade parity across PHP, Ruby, Node.js. Closes the last documented v3 parity gap (tina4-python task #32). Python's `Frond.add_filter` / `add_global` / `add_test` have worked as classmethods since v3.13.0 - now PHP / Ruby / Node match.

### What changes

Filters, globals, and tests registered at app-startup persist across `new Frond()` instances. Every framework now supports the same pattern:

```php
// PHP
\Tina4\Frond::addFilter("money", fn($v) => number_format((float)$v, 2));
\Tina4\Frond::addGlobal("APP_NAME", "My App");
\Tina4\Frond::addTest("positive", fn($v) => $v > 0);
```

```ruby
# Ruby
Tina4::Frond.add_filter("money") { |v| "%.2f" % v.to_f }
Tina4::Frond.add_global("APP_NAME", "My App")
Tina4::Frond.add_test("positive") { |v| v > 0 }
```

```typescript
// Node.js
Frond.addFilter("money", (v) => Number(v).toFixed(2));
Frond.addGlobal("APP_NAME", "My App");
Frond.addTest("positive", (v) => Number(v) > 0);
```

```python
# Python - already shipped in v3.13.0
Frond.add_filter("money", lambda v: f"{float(v):.2f}")
Frond.add_global("APP_NAME", "My App")
Frond.add_test("positive", lambda v: v > 0)
```

In every framework, registering at the class level updates a static registry. The next `new Frond()` drains that registry into its own filter/global/test maps automatically. No need to thread a single `Frond` instance through the application - register at startup, render everywhere.

### Instance form still works

Existing per-instance registration continues to work, and now propagates to the class registry too - so the lifecycle is symmetric:

```php
$frond = new \Tina4\Frond();
$frond->addFilter("currency", $fn);
// Future `new Frond()` instances also see "currency"
```

### `clearRegistry()` for test fixtures

Every framework exposes a class-level method to wipe user-registered filters/globals/tests without touching the built-ins (upper, lower, length, defined, even, ...). Useful in test setup/teardown to prevent state leaks between specs.

```php
\Tina4\Frond::clearRegistry();
```

```ruby
Tina4::Frond.clear_registry
```

```typescript
Frond.clearRegistry();
```

```python
Frond.clear_registry()
```

### Implementation notes per framework

| Framework | Mechanism |
|---|---|
| **Python** | `_ClassOrInstanceMethod` descriptor - one method, dual-callable via `__get__` |
| **PHP** | `__call` + `__callStatic` magic-method pair - PHP can't have same-name static and instance methods |
| **Ruby** | Same-name class method and instance method - Ruby naturally allows this |
| **Node.js** | TypeScript class supports same-name `static foo()` and `foo()` instance methods - distinct lookup spaces |

### Test count

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,741 | 2,741 | 0 (already covered) |
| PHP | 2,858 | 2,871 | +13 |
| Ruby | 2,907 | 2,928 | +21 |
| Node.js | 3,508 | 3,526 | +18 |
| **Total** | **12,014** | **12,066** | **+52** |

### Upgrade

Drop-in patch. No breaking changes. Existing instance-form code (`$frond->addFilter(...)` / `frond.add_filter` / `frond.addFilter`) keeps working unchanged. The new static form is purely additive.

## v3.13.4 (2026-06-04)

Three middleware/header bug fixes across all four frameworks, plus Python chapter 10 + 18 docs rewrites. Reported in tina4-book#140 and tina4-book#141 by MichaelC8E.

### PY-10-02 - `@middleware()` no longer silently disables auth (SECURITY)

**Before**: Applying `@middleware(...)` to a POST/PUT/PATCH/DELETE route silently flipped `auth_required = false`, removing the framework's built-in Bearer-token gate. A developer adding custom logging or rate-limiting middleware to an admin endpoint would, with no warning, open it to unauthenticated callers.

**After**: Middleware is purely additive. Write routes stay Bearer-token-gated by default. Use `@noauth()` to open a write route, `@secured()` to lock a read route. Same rule across all four frameworks.

This is a **behaviour change** - if your code relied on the old auto-disable to handle auth in custom middleware, add `@noauth()` (and have your middleware enforce auth on its own).

### PY-10-03 - `request.headers` is now case-insensitive

**Before**: `request.headers["Content-Type"]` returned `None`/`undefined`/`nil`. The dict was lowercase-only; mixed-case lookups silently failed. Six chapter 10 examples (`Content-Type`, `X-API-Key`, `Authorization`, `User-Agent`) were broken.

**After**: HTTP headers are case-insensitive per RFC 7230 Section 3.2. Same is true in every framework:

| Framework | Implementation |
|---|---|
| Python | `CaseInsensitiveDict` (dict subclass, normalises string keys to lowercase on read/write) |
| PHP | `Tina4\CaseInsensitiveArray` (ArrayAccess + IteratorAggregate + Countable) |
| Ruby | `Tina4::CaseInsensitiveHash < Hash` (overrides `[]`, `[]=`, `key?`, `delete`, etc.) |
| Node | Proxy wrapper around `http.IncomingHttpHeaders` |

`request.headers.get("Content-Type")`, `request.headers.get("content-type")`, and `request.headers.get("CONTENT-TYPE")` all return the same value. Existing lowercase code keeps working unchanged.

### PY-10-01 - Function-based middleware now runs

**Before**: Chapter 10 taught Express-style `async def mw(req, resp, next_handler)` in 8+ examples, but the Python framework's dispatcher only looked for class-based `before_*`/`after_*` methods. Function-style middleware was silently inert - body never executed. PHP and Ruby had similar gaps (closures ran but no `next` continuation).

**After**: Express-style continuation chain is implemented across the family. Python adds `_is_function_middleware()` + `_invoke_handler_with_middleware()`. PHP wraps closures with `array_reverse` continuation. Ruby uses lambdas + `reverse_each`. Node already had `next()` continuation - added a regression test to keep it green.

```python
@middleware(my_mw)
@post("/api/orders")
async def create_order(req, resp):
    ...

async def my_mw(req, resp, next_handler):
    if not authorised(req):
        return resp.json({"error": "forbidden"}, 403)
    result = await next_handler(req, resp)   # continue the chain
    return result
```

First-declared middleware is the outermost layer; calling `next_handler` descends to the next layer (or the route handler if last). Omitting the `next_handler` call short-circuits the chain.

### Python chapter rewrites - book + docs

- **Chapter 18 (Testing)** - Fixed PY-18-04 (test runner output now shows real pytest output, not the fictional `[PASS] test_addition` format), PY-18-07a (added missing `from src.orm.Product import Product` import), PY-18-08 (`resp.status_code` -> `resp.status` across 14+ call sites, positional body `self.post(path, dict)` -> keyword `self.post(path, json=dict)`).
- **Chapter 10 (Middleware)** - Added two callouts: headers are case-insensitive in v3.13.4+; `@middleware()` is purely additive (does not change auth_required). Existing mixed-case header examples now work against v3.13.4.

### Test count

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,725 | 2,741 | +16 |
| PHP | 2,844 | 2,858 | +14 |
| Ruby | 2,887 | 2,906 | +19 |
| Node.js | 3,477 | 3,508 | +31 |
| **Total** | **11,933** | **12,013** | **+80** |

### Upgrade

PY-10-02 is a behaviour change with a security implication. Audit routes that use `@middleware()` on POST/PUT/PATCH/DELETE: if you rely on custom middleware to handle auth, add `@noauth()` above `@middleware()` (and make sure your middleware enforces auth). Otherwise, no action - your write routes were always supposed to require Bearer tokens.

PY-10-01 and PY-10-03 are purely additive - no breaking changes.

## v3.13.3 (2026-06-03)

Two reporter-driven ergonomic additions, shipped across all four frameworks with full parity per `feedback_parity`.

### `Env` typed env-var helpers (tina4-python#43)

Reading env vars by hand gets old fast: every boolean flag becomes a `os.getenv("TINA4_DEBUG", "false").lower() in ("1", "true", "on", "yes")` incantation. Every numeric tuning knob needs a try/except around `int()`. `Env` centralises it:

```python
from tina4_python import Env

debug   = Env.bool("TINA4_DEBUG", default=False)
workers = Env.int("WORKERS", default=4)
rate    = Env.float("RATE_LIMIT", default=10.0)
region  = Env.str("AWS_REGION", default="us-east-1")
```

Same API across all four frameworks:

- **Python** - `from tina4_python import Env`
- **PHP** - `Tina4\Env::bool / int / float / str`
- **Ruby** - `Tina4::Env.bool / int / float / str`
- **Node.js** - `import { Env } from "@tina4/core"`

Truthy tokens (case-insensitive after `strip`/`trim`): `1`, `true`, `on`, `yes`, `y`, `t`. Falsy: `0`, `false`, `off`, `no`, `n`, `f`, empty string. Anything else returns the `default` - never raises. `int`/`float` parse failures log a warning via `Log` and fall back to default.

### Function-name in log lines (tina4-python#41)

Opt-in via `TINA4_LOG_FUNC=true`. When enabled, the calling function name is injected into every log line so a `tail -f` gives you free context:

```
2026-06-03T14:22:18.341Z [INFO   ] [super_trooper] Hello from inside the function
```

Or in JSON mode:

```json
{"timestamp":"...","level":"INFO","function":"super_trooper","message":"Hello..."}
```

Default off - zero overhead unless opted in. When on, ~5% per-call cost from the stack walk.

Per-framework implementation:

- **Python** - `inspect.currentframe()` walk past Log's own frames
- **PHP** - `debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS)` + `{closure}` filter
- **Ruby** - `caller_locations(2, 16)` + block-noise regex
- **Node.js** - `new Error().stack` regex parse + anonymous filter

Anonymous frames (`<lambda>`, `<module>`, `{closure}`, anonymous IIFEs) are filtered as noise - showing `[<lambda>]` would be uglier than nothing.

### Test count

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,675 | 2,725 | +50 |
| PHP | 2,780 | 2,844 | +64 |
| Ruby | 2,839 | 2,887 | +49 (+1 pre-existing rack_app fail unchanged) |
| Node.js | 3,420 | 3,477 | +57 |
| **Total** | **11,714** | **11,933** | **+220** |

### Upgrade

Drop-in patch. No breaking changes. Two new exports (`Env`, plus one new env var `TINA4_LOG_FUNC`). Existing logs and existing code keep working unchanged.

## v3.13.2 (2026-06-03)

Bug-fix patch - three field reports, fixed with full cross-framework parity audit per `feedback_crosscheck_bugs`.

### SCSS calc() with mixed units (tina4-python#42, tina4-php#116, tina4-nodejs#1)

The SCSS math evaluator silently folded mixed-unit arithmetic by keeping operand 1's unit and dropping operand 2's, producing wrong CSS:

- `max-height: calc(100vh - 170px)` -> `calc(-70vh)` (negative, layout-breaking)
- `width: 100% - 20px` -> `80%` (pixel term silently lost)
- `padding: 1rem + 4px` -> `5rem`

Fixed in Python, PHP, and Node - the evaluator now captures both operand units, only folds when units match (or one side is unitless for `*`/`/`), and masks `calc(...)` ranges so the browser computes them as intended. Ruby unaffected (delegates to libsass).

### Router.group docs taught a crashing pattern (tina4-python#44)

The Python book and docs site showed `Router.group("/api/v1", lambda: [...])` with a zero-arg lambda. Source intentionally passes a `RouteGroup` instance to the callback, so users hit `TypeError: <lambda>() takes 0 positional arguments but 1 was given`. Docs rewritten to `lambda group: [group.get(...), group.post(...)]` matching the real contract (Node has always taught this correctly; PHP and Ruby use ambient state, no group arg needed).

### DATABASE_URL -> TINA4_DATABASE_URL drift (tina4-python#45)

Three real bugs:

- **Python ORM error message** told users to "set DATABASE_URL in .env" - but the v3.12 boot guard rejects that bare name. Users following the error message hit a hard stop.
- **Python dev-admin `.env` writer** stripped the `TINA4_` prefix when updating existing rows, actively corrupting the config every time the user saved a new connection through the dashboard.
- **Node `Database.fromEnv()`** defaulted to `"DATABASE_URL"` as the env-var key, missing the project's actual connection. The ORM error message had the same drift.

All fixed. PHP and Ruby audited - already correct in both.

### Test count

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,665 | 2,675 | +10 |
| PHP | 2,774 | 2,780 | +6 |
| Ruby | 2,839 | 2,839 | 0 (parity bump only) |
| Node.js | 3,406 | 3,420 | +14 |
| **Total** | **11,684** | **11,714** | **+30** |

### Upgrade

Drop-in patch. No breaking changes. No new public API.

## v3.13.1 (2026-06-02)

Cross-framework parity patch. Closes the remaining audit-flagged docs-vs-code gaps that didn't make 3.13.0 - the documentation claimed APIs across PHP / Ruby / Node that only Python had. This release ships those APIs everywhere and rewrites the PHP chapters that referenced fictional symbols.

### Convenience parity additions (Groups A / B)

Three highest-impact cross-framework methods every documentation set already claimed existed. PHP / Ruby / Node now match Python:

- **`db.fetchAll(sql, params)` / `db.fetch_all` / `$db->fetchAll`** - returns the records list directly. Symmetric with `fetch_one`. For the 80% case where you don't need the `DatabaseResult` metadata.
- **`Database.getConnection(url)` / `.get_connection` / `::getConnection`** - classmethod factory matching SQLAlchemy's `engine.connect()`. Falls back to in-memory SQLite when no URL or env resolves.
- **`Api(bearerToken=, username=, password=, headers=, verifySsl=)` ergonomic kwargs** - three setter calls collapse to one constructor. Bearer wins over basic-auth when both are passed. `verifySsl=False` is the positive form of `ignoreSsl=true`.

### Decorator-style GraphQL resolvers across the family

Python `@GraphQL.resolve` shipped in 3.13.0. This release adds:

- **PHP** - `GraphQL::resolve("Type", "field", $callable)` static method + class-level resolver registry that `new GraphQL()` drains into its schema.
- **Ruby** - `Tina4::GraphQL.resolve("Type", "field") { |root, args, ctx| ... }` with block-based registration.
- **Node.js** - `GraphQL.resolve(typeName, fieldName, resolver)` matching the cross-framework shape.

All four frameworks now support the FastAPI / Strawberry / Ariadne pattern where resolvers register at module-import time before any `GraphQL` instance is constructed, and where post-startup registrations land in the active default singleton via `setDefault(gql)` / `Tina4::GraphQL.default_instance = gql`.

### Class-based service pattern across the family

`class FooWorker extends Service { run() { ... } }` - chapter 27 / equivalent docs have long taught this pattern. Until 3.13.1, only the runner was real:

- **PHP** - new `Tina4\Service` abstract base class + `ServiceRunner::registerService($name, $service)` static helper.
- **Ruby** - new `Tina4::Service` class + `Tina4::ServiceRunner.register_service(name, service)`.
- **Node.js** - new `Tina4Service` abstract class + `ServiceRunner.registerService(name, service)`.
- **Python** - new `tina4_python.service.Service` base + `ServiceRunner.register_service(name, service)` (this release closes the gap; Python had only the function-style runner before).

All four ship `run()` (abstract), `stop()`, and `should_stop()` / `shouldStop()` helpers backed by an internal flag. Function-style services using bare callables continue to work alongside the new class-based pattern.

### PHP chapter rewrites (`docs/php/` and `book-2-php/`)

The 3.13.0 audit found that the PHP testing-chapter disaster was the tip of a larger pattern - multiple PHP chapters taught APIs that didn't exist. 3.13.1 rewrites all seven of them:

- **Chapter 15 - Logging** - primary surface now `Tina4\Log::info()/warning()/error()` instead of the legacy `Tina4\Debug::message()` shim (still works).
- **Chapter 18 - Testing** - `$response->statusCode` -> `$response->status` across 23 occurrences; CLI section updated (`tina4 test` runs the suite; `vendor/bin/phpunit` for targeted runs).
- **Chapter 19 - Scaffolding** - v2 `Tina4\Get::add()` / `Post::add()` / `Put::add()` / `Delete::add()` syntax replaced with `Tina4\Router::get/post/put/delete`; fictional `->description()` chain replaced with real `->swagger([...])`.
- **Chapter 22 - GraphQL** - chapter's decorator pattern (`GraphQL::resolve("Type", "field", $fn)`) now matches real source (built this release).
- **Chapter 25 - WSDL** - `@wsdl_operation` docblock replaced with `#[WSDLOperation([...])]` PHP attribute; methods now return associative arrays matching the response-shape spec; `Router::soap()` -> `Router::any()` + manual `(new Service($request))->handle()`.
- **Chapter 27 - ServiceRunner** - `new ServiceRunner()` + `->add()` instance API replaced with `ServiceRunner::registerService()` + `ServiceRunner::start()` static API. The `Tina4\Service` base class the chapter teaches now exists.
- **Chapter 34 - Deployment** - un-prefixed env vars (`SECRET`, `CORS_ORIGINS`, `SMTP_USER`, `JWT_SECRET`, `API_KEY`, `SWAGGER_TITLE`) replaced with `TINA4_`-prefixed forms. The v3.12 boot guard rejects the legacy names with `exit(2)`.

### Test count

Net new across the family this release:

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,654 | 2,665 | +11 |
| PHP | 2,749 | 2,774 | +25 |
| Ruby | 2,827 | 2,839 | +12 |
| Node.js | 3,384 | 3,406 | +22 |
| **Total** | **11,614** | **11,684** | **+70** |

### Upgrade

Drop-in patch - no breaking changes. Existing source-code patterns from 3.13.0 continue to work; the new methods are additive. Documentation rewrites in chapters 15 / 18 / 19 / 22 / 25 / 27 / 34 redirect copy-paste examples to the real APIs the framework actually ships.

## v3.13.0 (2026-06-01)

The docs-vs-code parity release. A cross-framework audit of 381 markdown files surfaced 146 hallucinations, signature drifts, and stale references across Python, PHP, Ruby, Node, and tina4-js. 3.13.0 closes the chapter-18 disaster pattern - where documentation taught a class-based API that didn't exist - by shipping the missing pieces, renaming the misnamed pieces, and rewriting the aspirational chapters.

### The headline fire: `Test` class with HTTP helpers

Every framework's chapter 18 has long shown integration tests like:

```python
class UserApiTest(Test):           # tina4_python.test.Test
    def test_health(self):
        resp = self.get("/health")
        assert_equal(resp.status, 200)
```

Until 3.13.0, only `Test` (the bare assertion base) existed - calling `self.get(...)` crashed with `AttributeError`. The HTTP test client lived in a separate `TestClient` class that the docs never mentioned.

This release mixes `TestClient.get / post / put / patch / delete` into the `Test` base across every framework:

- **Python** - `tina4_python.test.Test` (extends `unittest.TestCase`, pytest auto-discovers)
- **PHP** - `Tina4\Test` (extends `PHPUnit\Framework\TestCase`)
- **Ruby** - `Tina4::Test` (zero-dep; built-in `run_all` runner)
- **Node.js** - `Tina4Test` (zero-dep; built-in `Tina4Test.runAll()` runner)

Plus positional assertions on every framework - `assertEqual(actual, expected, message)`, `assertNotEqual`, `assertTrue`, `assertFalse`, `assertNull`/`assertNullValue`, `assertNotNull`/`assertNotNullValue`, `assertRaises` - matching the documented `(actual, expected, message)` shape.

### `Auth.valid_token` now returns the payload, not a bare bool - **BREAKING**

The most common silent-fail pattern caught by the audit. Every framework's docs claimed `valid_token` returned the decoded JWT payload; every framework's source returned `bool` and forced a second `get_payload` call.

| Framework | Before | After |
|---|---|---|
| Python | `Auth.valid_token(token) -> bool` | `Auth.valid_token(token) -> dict \| None` |
| PHP | `Auth::validToken(token) -> bool` | `Auth::validToken(token) -> array \| null` |
| Ruby | `Auth.valid_token(token) -> Boolean` | `Auth.valid_token(token) -> Hash \| nil` |
| Node | `validToken(token) -> boolean` | `validToken(token) -> Record<string, unknown> \| null` |

Matches PyJWT / firebase-jwt-ruby / firebase/php-jwt / jsonwebtoken conventions. Truthy/falsy contract preserved - existing `if (validToken(t))` callers keep working because a non-null object is truthy and null is falsy.

### Python-specific groups (mirrored to PHP/Ruby/Node in follow-up patches)

The Python framework is the reference per `feedback_python_master`. Six groups landed in tina4-python:

- **Group A - ergonomic additions**: `Database.get_connection()`, `db.fetch_all()`, `db.pool`, `DatabaseResult.columns`, `Job.error`, `Queue.produce(delay_until=datetime)`, module-level `migrate(db)`/`rollback(db)`/`status(db)`, module-level `i18n.t()`, dict-style `session[key]`, `WebSocketConnection.connection_count`. All zero-risk additions - no signatures changed.
- **Group B - signature expansions**: `Api(bearer_token=, username=, password=, headers=, verify_ssl=)` kwargs, `Model.find(pk)` int overload (Active Record convention), `@description(summary, detail=, params=, query=)`, `@tags(str | list)`, `@example_response(status_code, data)`, `response.render(template, data, status_code)`, `response.cookie(name, value, options_dict)`, `response(data, headers={})`, `@get(path, description=, middleware=["ResponseCache:300"])` with string-form middleware parser.
- **Group C - mixins + decorators**: the Test HTTP mixin (covered above), `Frond.add_filter / add_global / add_test` callable as classmethod OR instance method via a `_ClassOrInstanceMethod` descriptor, `@GraphQL.resolve("Type", "field")` decorator with class-level registry - chapter 22's pattern now works as documented.
- **Group D - return-type changes (BREAKING)**: `Container.reset()` now clears singleton cache only (factories survive); new `Container.reset_all()` for the old wipe-everything behaviour. `queue.dead_letters()` returns `list[Job]` with `.error` populated, not `list[dict]`. `Model.where(..., with_count=True)` returns `(list, int)` tuple for pagination UIs.
- **Group E - renames (BREAKING)**: `ai.install_all()` -> `ai.install_context()`; new `ai.detect_ai()`, `ai.detect_ai_names()`, `ai.status_report()`. `queue.consume(id=)` -> `queue.consume(job_id=)`. `Api.send_request()` -> `Api.send()`. `I18n(locale=, path=)` preferred over `I18n(locale_dir=, default_locale=)` (legacy kept). `TINA4_TOKEN_EXPIRES_IN` preferred over `TINA4_TOKEN_LIMIT` for JWT expiry (both honoured; new wins; constructor arg overrides both).
- **Group F - top-level re-exports + scaffolder**: `from tina4_python import Api, WSDL, wsdl_operation, GraphQL, AutoCrud, Messenger, on, emit, once, off, tests` now resolve. `Model.select()` with no args defaults to `SELECT * FROM <table>` so the CRUD-list scaffolder template's emitted code actually runs.

### PHP-specific: `Tina4\Debug` shim

Chapter 15 of the PHP logging docs taught `Tina4\Debug::message($msg, TINA4_LOG_INFO, [...])`. Neither the class nor the constants existed. Real logger is `Tina4\Log`.

This release ships a `Tina4\Debug` compatibility shim that forwards to `Tina4\Log`, plus defines the `TINA4_LOG_*` level constants - so the chapter's code samples run as-written. For new code, prefer `\Tina4\Log::info()` etc.

### Documentation sweep

Aside from the source-side changes, the audit caught hundreds of stale references in docs site + book + AI skills + CLAUDE.md files. All fixed in this release:

- ~80 occurrences of `from tina4 import` -> `from tina4_python import` (the Python package is `tina4_python`, not `tina4`)
- `from tina4_python.router` -> `from tina4_python.core.router`
- `TINA4_SESSION_HANDLER` -> `TINA4_SESSION_BACKEND` (matches the env var the framework actually reads)
- `DATABASE_NAME=` -> `TINA4_DATABASE_URL=` (legacy un-prefixed names get rejected by the v3.12 boot guard)
- `@cached(True, max_age=N)` -> `@cached(max_age=N)` (bogus first arg)
- `Template.render()` -> `response.render()` (Template class doesn't exist; renamed to Frond)
- `Debug.error()` -> `Log.error()` in Python (Debug class doesn't exist)
- `Producer` / `Consumer` (removed in v3.2.0) -> `Queue.push / consume`
- `Email` -> `Messenger`, `event.fire / @listener` -> `emit / @on`, `gql` singleton -> `GraphQL()` + `@GraphQL.resolve`
- **Security fix**: `Auth.check_password(hash, password)` -> `(password, hash)` in skill ref - the bcrypt comparison was returning False every time due to reversed args (silent-failure auth)
- `request.files['content']` is **raw bytes** - drop `base64.b64decode()` from upload examples
- Deployment chapter env vars all `TINA4_`-prefixed (un-prefixed names brick boot under v3.12 guard)

### Aspirational chapters rewritten

Two Python chapters were built on APIs that didn't exist:

- **Chapter 22 (GraphQL)**: rewritten around the new `@GraphQL.resolve("Type", "field")` decorator (the FastAPI/Strawberry pattern). The previous `gql.schema.add_query("name", {dict})` form still works but is no longer the primary documented path.
- **Chapter 25 (WSDL)**: rewritten around the real subclass pattern (`class Calculator(WSDL): @wsdl_operation({"Result": int}) def Add(self, ...): ...; Calculator(request).handle()`). The previous `WSDL(service_name=, namespace=, endpoint=)` constructor + `handle_wsdl` / `handle_request` API was entirely fictional.

### tina4-js doc drift caught

The cross-framework audit's synthesis pass dropped tina4-js findings; the raw agent transcripts had 23 real findings:

- Every import in CLAUDE.md and `docs/js/09-graphql.md` used `"tina4-js"` (with hyphen). The npm package is named `tina4js`. Fixed.
- `pwa({...})` was treated as callable; real API is `pwa.register({...})`. `PWAConfig.icon` is a single string, not an `icons: [...]` array.
- `static props = { label: { type: String, default: "..." } }` - the `{ type, default }` wrapper is fictional. Real shape is `static props = { label: String }`.
- `router.navigate('/users/42')` - `navigate` is a top-level export, not a method on `router`.
- Chapter 14's `<slot>` inside a `static shadow = false` component - slots are a Shadow DOM feature. Chapter 14 contradicted chapter 4. Switched to `shadow = true`.

### Test counts

Net new across the family:

| Framework | Before | After | New |
|---|---|---|---|
| Python | 2,537 | 2,654 | +117 |
| PHP | 2,742 | 2,749 | +20 |
| Ruby | 2,800 | 2,816 | +16 (1 pre-existing unrelated rack_app failure) |
| Node.js | 3,366 | 3,384 | +18 |
| **Total** | **11,445** | **11,603** | **+171** |

### Upgrade

`Auth.validToken` is the breakage to know about - your `if Auth::validToken($t)` style code keeps working unchanged because non-null arrays are truthy and null is falsy. If you do `=== true` / `=== false` strict comparisons, switch to `!== null` / `=== null`.

Python: `ai.install_all()` -> `ai.install_context()`, `queue.consume(id=)` -> `consume(job_id=)`, `Api.send_request()` -> `Api.send()`, `Container.reset()` semantic change (use `reset_all()` for old behaviour).

Everything else is additive - new properties, new kwargs, new convenience methods that match what the docs have promised for years.

## v3.12.14 (2026-06-01)

Two independent fixes ship together as 3.12.14. **Python** - the `tina4_python.test` class-based xUnit testing surface that the chapter 18 documentation has always promised but never actually existed. Reports came in of developers copy-pasting `from tina4_python.test import Test, assert_equal, assert_true` straight out of the book and getting `ModuleNotFoundError`. The fix was to build the module to match the documentation, not the other way around. **PHP** - `:named` placeholder translation for the four non-PDO adapters where `ORM::save()` was silently failing.

### Python - `tina4_python.test` xUnit testing surface

The testing chapter taught a `Test` base class with positional assertions:

```python
from tina4_python.test import Test, assert_equal, assert_true

class BasicTest(Test):
    def test_addition(self):
        assert_equal(2 + 2, 4, "Basic addition should work")

    def test_string_contains(self):
        greeting = "Hello, World!"
        assert_true("World" in greeting, "Greeting should contain 'World'")
```

The module did not exist. Every developer who followed the chapter hit an immediate import error. The other surface, `tina4_python.Testing` with the inline `@tests` decorator, has always existed - but the two are for different purposes and the docs only documented one of them.

The fix ships the missing module - `tina4_python/test/__init__.py` - with the `Test` base class (inherits `unittest.TestCase`, so pytest discovers any subclass regardless of class-name convention) and 13 positional assertions. The signatures are uniform: `(actual, expected, message)`. The 2-arg legacy `(value, message)` form keeps working - a type-based dispatch detects which shape the caller used. `assert_raises` accepts three forms: docs form (`callable, exception, message`), context-manager form (`with assert_raises(X):`), and unittest order (`exception, callable`). Lifecycle hooks come in both flavours - snake_case `set_up`/`tear_down` (the Tina4 idiom) and camelCase `setUp`/`tearDown` (for users coming from unittest) - without double-calling when a subclass uses either one.

```python
# 13 assertions, all uniform (actual, expected, message)
assert_equal(actual, expected, message="")
assert_not_equal(actual, expected, message="")
assert_true(actual, expected=True, message="")
assert_false(actual, expected=False, message="")
assert_none(actual, expected=None, message="")
assert_not_none(actual, expected="not None", message="")
assert_in(item, container, message="")
assert_not_in(item, container, message="")
assert_is_instance(value, expected_type, message="")
assert_greater(actual, expected, message="")
assert_less(actual, expected, message="")
assert_almost_equal(actual, expected, places=7, message="")
assert_raises(callable, exception_class, message="")
```

51 new tests in `tests/test_test_module.py` pin the contract: BasicTest from the chapter runs verbatim, every assertion fails when it should and passes when it should, both 2-arg and 3-arg shapes work, snake_case and camelCase lifecycle hooks fire once each (never both). Full Python suite: 2,537 passing.

`tina4 test` continues to run pytest (`subprocess.run([sys.executable, "-m", "pytest", "tests/"] + args)`).

### Cross-framework parity check (testing)

PHP / Ruby / Node testing chapters already teach native conventions correctly - PHPUnit, RSpec, and `node:test` respectively. No fake API to fix. The Python-specific gap was that Tina4 had two testing surfaces (`tina4_python.Testing` for inline `@tests` decorator, `tina4_python.test` for class-based suites) and only one of the two existed. The other three frameworks defer to a single native runner each, so the same trap doesn't apply.

### PHP - :named placeholder translation across non-PDO adapters

The ORM's `save()` emits `:named` placeholders because PDO would accept them. Four of the five PHP database adapters do not use PDO. `MySQLAdapter` (mysqli), `MSSQLAdapter` (sqlsrv), `FirebirdAdapter` (ibase/fbird), and `PostgresAdapter` (pgsql) all bind positionally. Every INSERT/UPDATE through `save()` against those four engines failed silently. Reads worked because read paths typically use `?` or no params.

A single helper, `SqlTranslation::namedToPositional($sql, $params)`, translates `:name` to `?` and reorders `$params` to match the SQL order. Wired into the four affected adapters at the top of their prepare/execute paths. The helper skips string literals and SQL comments, so a literal `:colon` inside a value stays as a value. Duplicate names bind once per occurrence, so `WHERE id = :id AND parent_id = :id` works as expected.

`SQLite3Adapter` is untouched. ext-sqlite3 natively accepts `:name` via `SQLite3Stmt::bindValue`. The other four did not, and now do.

15 unit tests pin the helper in `tests/SqlTranslationNamedToPositionalTest.php`: order preservation, duplicate names, quoted strings, line and block comments, unknown placeholders, null values, and the `0`-as-value case. Full PHP suite: 2,290 passing.

### Cross-framework parity check (`:named` placeholders)

Python (`mysql-connector-python` uses `%s`), Ruby (`mysql2` uses `?`), and Node (`mysql2` uses `?`) build their INSERT/UPDATE SQL with positional placeholders from the ORM down. No `:named` ever emitted. Audited the MySQL adapter and `save()` path in each before shipping; confirmed clean. PHP-only fix.

### Upgrade

Drop in for both Python and PHP. No `.env` changes, no API changes.

**Python users** who followed chapter 18 and hit `ModuleNotFoundError` - bump to `3.12.14`, the `from tina4_python.test import Test, assert_equal, ...` import now resolves. Existing tests written against `tina4_python.Testing` (the inline `@tests` decorator) continue to work - that surface was not touched.

**PHP users** - `:named` and `?` both work, and the framework picks the right form for whichever driver is underneath. Existing ORM `save()` calls start succeeding on MariaDB/MySQL, PostgreSQL, MSSQL, and Firebird.

**Ruby and Node users** - no framework change shipped in 3.12.14. Stay on `3.12.13` or bump to `3.12.14` for version alignment. Both are functionally identical.

## v3.12.13 (2026-05-29)

Consolidated parity release. PHP ran ahead through two independent patch releases (3.12.11-3.12.12) while Python / Ruby / Node stayed at 3.12.10. This release realigns all four frameworks on **3.12.13** and ships the cross-framework dev-admin parity sweep - five tiers of work that bring PHP, Ruby and Node up to Python's AI-assisted development surface.

### Cross-framework dev-admin parity sweep (Tier 1-5)

The Python framework had pulled ahead on a series of dev-admin features driven by real frustration with the AI coder loop ("Applying a small patch went and messed up my whole file", "Says it is creating files but then doesn't", repeated import-error spirals). This release ports the full set to PHP, Ruby, and Node - same intent, language-idiomatic implementations.

**Tier 1 - MCP defensive write layer.** `file_write` and `file_patch` now refuse prose-as-filenames (the LLM occasionally emits `## FILE: I'll implement Step 1 by creating the database migration` and the parser used to write a zero-byte file with that sentence as its filename), normalise bare top-level `routes/` / `orm/` / `templates/` / `seeds/` / `controllers/` / `middleware/` paths to their canonical `src/<dir>/` form (auto-discovery only scans `src/`, so a file at `templates/foo.twig` was dead weight), back up existing files to `.tina4/backups/<flat-path>.<ISO-ts>.bak` before overwrite, and refuse suspicious truncations (>200B file -> <30% size = almost always a truncated LLM response). Every attempt logs to `.tina4/agent.log` with a structured category (`write.ok` / `write.refused` / `write.path_normalized` / `write.import_failed`) - the supervisor reads that file on every turn so it sees what broke last time and can self-correct without asking the developer "what's the error?".

**Tier 2 - Post-write syntax verification.** PHP shells out to `php -l`, Ruby to `ruby -c`, Node to `node --check` (and single-file `tsc --noEmit --allowJs --skipLibCheck` for `.ts`). On parse error the tool result gets an `import_error` field AND a `write.import_failed` log entry surfaces in the next supervisor turn's failure context. Catches hallucinated framework APIs (`CharField` doesn't exist in `tina4_python.orm.fields` - should be `StrField`; `auto_now_add` keyword on `Field.__init__()`) at write time instead of letting them propagate to a runtime 500 the user only discovers by hitting the URL.

**Tier 3 - `/__dev/api/threads` + `/__dev/api/chat` proxy.** The SPA now talks to the Rust supervisor agent the same way regardless of framework. `_supervisor_base_url()` matches Python's 4-step ladder (`TINA4_SUPERVISOR_URL` -> `TINA4_AGENT_PORT` -> `PORT+2000` -> `9145`). `active_file` rides through `/chat` POST verbatim so deictic phrases ("fix this", "explain this") bind to the editor's open file without the supervisor asking. The Node port forwards SSE chunks as they arrive; PHP and Ruby buffer (functional - EventSource parses fine - but feels less snappy until a future round of Rack/PHP-FPM streaming work).

**Tier 4 - Customer feedback widget.** A floating bubble for end-users of a shipped Tina4 app, gated by `TINA4_ENABLE_FEEDBACK=true` AND a non-empty `TINA4_FEEDBACK_WHITELIST`. The framework's response middleware injects `<script src="/__feedback/widget.js" data-tina4-feedback></script>` immediately before the LAST `</body>` tag on text/html responses, ONLY for whitelisted users, NEVER on `/__dev` or `/__feedback` paths (no double-bubble UX on the developer dashboard). One conversational turn at a time POSTs to `/__feedback/api/turn` -> server-side identity stamp from the verified JWT (clients cannot fake `sender`) -> forward to the Rust agent's intake-only agent (zero tools, JSON-only output). Finalised tickets land in the dev admin sidebar with `kind:"feedback"`. Rate-limited at 5 turns/hour per user.

**Tier 5 - Stale-source overlay badge + `list_plans()` merge.** The error overlay now stamps `captured_at` on render and tags each stack frame whose source file has been modified since: "FILE MODIFIED @ HH:MM:SS UTC - source may not match what failed". Stops the user from chasing ghosts when the AI coder rewrote the file between the error and the page reload. `list_plans()` reads from BOTH `plan/` (user-curated canonical) AND `.tina4/plans/` (AI-planner output), dedupes by filename with `plan/` winning on collision, sorts newest-first, and returns a `path` field so the SPA can open the right file regardless of source dir.

**Test counts.** Per-framework deltas across the sweep:

| Framework | Before -> After (full suite) |
|---|---|
| Python | 2453 -> 2453 (canonical - no new tests, just released) |
| PHP | 2235 -> 2714 (+479) |
| Ruby | 2747 -> 2800 (+53) |
| Node | 3263 -> 3368 (+105) |

PHP's larger delta reflects new tests + the 3.12.11 + 3.12.12 lineage rolling forward.

**Why all four frameworks at once.** Per the cross-framework parity rule: a feature that exists in only one framework is technical debt. The Python-only Tier 1-5 surface had been accumulating for two weeks while the UX was settling. With it settled, this release closes the gap in one coordinated sweep.

### Folded-in from PHP 3.12.11 - file upload regression (`tina4-book#139`)

`WebSocket::parseHttpHeaders()` previously split the entire raw HTTP request on `\r\n` and iterated every line for a `:` to fill the headers map. Multipart body parts have their own `Content-Type`, `Content-Disposition`, and `Content-Transfer-Encoding` headers - those lines matched the parser and overwrote the real request `Content-Type: multipart/form-data; boundary=...` with whatever the last body part's content type was (typically `application/pdf`, `image/png`). Downstream `str_contains($contentType, 'multipart/form-data')` then failed, the multipart branch was skipped, `$parsedFiles` was never set, and `$request->files` came out empty. Every file upload through the stream-socket server was silently lost - the body landed in `$request->body` as a raw multipart string with no way to parse it.

**Fix.** Stop the parser at the first `\r\n\r\n` (RFC 9112 Section 2.2 boundary between headers and body) before splitting into lines. One logical change in `Tina4/WebSocket.php`. 9 regression tests in `tests/BookIssue139Test.php` cover single-part, multi-part, and mixed-header cases.

**Cross-framework parity check.** Python (`http.server`), Ruby (`webrick`/`puma`), and Node (built-in `http` module) all delegate header parsing to upstream stdlib HTTP parsers that already split headers from body correctly. PHP was the only framework with a hand-rolled HTTP parser in this code path. No port needed.

### Folded-in from PHP 3.12.12 + Python 3.12.13 - v2 `tina4_migration` auto-upgrade (#115)

Projects upgrading from tina4 ^2.x to ^3.x carried a v2-shaped `tina4_migration` table that v3's `ensureMigrationsTable()` left untouched (the `CREATE TABLE IF NOT EXISTS` short-circuited). The v3 reader then selected columns that didn't exist, fell into the "never seen this migration, run it" branch, and re-applied already-applied migrations - typically failing on duplicate-column / table-already-exists errors when the SQL was non-idempotent. The AirOffices ~190-migration codebase tripped on this in March 2026 and needed a manual SQL backfill at the time.

| Framework | v2 schema | v3 schema |
|---|---|---|
| PHP | `migration_id VARCHAR(14)`, `description`, `content BLOB`, `passed` | `id INT PK`, `migration`, `batch`, `applied_at` |
| Python | `description` as identifier, `content`, `passed` | `migration_id`, `migration_name`, `executed_at` |

**Fix.** `ensureMigrationsTable()` (PHP) and `_ensure_tracking_table()` (Python) now detect a v2-shaped table (v2 columns present, v3 columns absent) and call an in-place upgrade that ALTERs in the v3 columns alongside the v2 ones, then backfills v3 fields from the v2 data. v2 columns are kept in place so a manual rollback path stays open - they're simply ignored by v3 readers. The match is by file stem: a v2 row's identifier is matched against `migrations/` files by basename (Python uses `000001_create_users.sql` -> stem `000001_create_users` -> v2 description `create_users`).

**Cross-framework parity check.** Ruby and Node never shipped a v2 migration table with the trapping shape - their v2 lineages used a different column layout that v3's tracker tolerated. Nothing to port.

### Folded-in from PHP 3.12.11 - request URL parity

`$request->url` now returns the full absolute URL (`https://host:port/path?query`) instead of just the path. `$request->queryString` (raw query bytes) added for parity with `request.query_string` on the other frameworks. Drop-in - old code that read `$request->path` (untouched) keeps working.

### Upgrade

Drop in. No `.env` changes, no API changes.

**For projects upgrading from v2.x:** the v2 `tina4_migration` auto-upgrade runs once on first boot against v3 - back up your migrations table beforehand if you're paranoid. The upgrade is non-destructive (v2 columns are kept alongside the new v3 ones).

**For projects using the dev admin AI coder loop:** the new MCP defensive layer will silently rewrite `## FILE: routes/foo.py` to `src/routes/foo.py` and log a `write.path_normalized` entry. If you were relying on the old behaviour (writes landing wherever the LLM emitted them), this will move some files. Run `tail -n 50 .tina4/agent.log | grep path_normalized` after upgrading to see what got rewritten.

**For shipping apps that want the customer feedback widget:** set `TINA4_ENABLE_FEEDBACK=true` AND `TINA4_FEEDBACK_WHITELIST=alice@example.com,bob@example.com` in `.env`. The widget appears only for those users on non-`/__dev` pages.

## v3.12.10 (2026-05-14)

Version-alignment release. PHP ran ahead through three independent patch releases (3.12.7-3.12.9) while Python / Ruby / Node stayed at 3.12.6. This release realigns all four frameworks on **3.12.10** and ships the ORM `save()` fix.

### PHP - `ORM->save()` no longer swallows write failures (#114)

`ORM->save()` called `update()`/`insert()` but ignored their `bool` return - it only caught exceptions. The PHP adapter's `exec()` returns `false` on a bad statement instead of throwing, so a failed `UPDATE` (commonly: one referencing a public model property with no matching DB column, since `getDbData()` includes every public property) slipped through. The empty transaction got committed and `save()` returned `$this` - the documented success signal. Callers relying on the `save(): static|false` contract believed the row persisted when nothing changed. **Silent data loss** - no exception, no log.

**Fix.** `save()` now captures the `bool` return of `update()`/`insert()`, rolls back, and returns `false` on a falsy result.

```php
$ok = $this->_exists || ... ? $this->update() : $this->insert();
if ($ok === false) { $this->_db->rollback(); return false; }
$this->_db->commit();
```

**Cross-framework parity check.** Python, Ruby and Node don't have this exact failure mode - they build the write payload from declared fields only (not all public properties), and their DB adapters raise on bad SQL, which the existing `try/except` already catches. PHP was the outlier on both counts. 3 regression tests in `tests/Issue114Test.php`; PHP suite 2235 -> 2238 passing.

### Also in the PHP 3.12.7-3.12.9 patch line

These shipped to PHP between 3.12.6 and this release; folded into the consolidated 3.12.10 line:

- **3.12.7** - `Request` now normalises caller-provided header keys to lowercase. Some upstream entry points (Apache+PHP-FPM custom mappings, certain proxies, hand-written test fixtures) hand headers in with original case. The constructor only looks them up by lowercase key, so without normalisation `multipart/form-data` content-type detection silently missed and the body fell through as raw bytes - a follow-up to the #135 fix.
- **3.12.8 / 3.12.9** - Router gained RFC 9110 HTTP method conformance: proper `HEAD` and `OPTIONS` handling, `405 Method Not Allowed` with an `Allow` header listing the methods a route does support.

### Python / Ruby / Node

Version-only bump 3.12.6 -> 3.12.10 to realign with PHP. No behavioural changes in these three since 3.12.6.

### Upgrade

Drop in. No `.env` changes, no API changes. PHP users on 3.12.9 get the `save()` fix; everyone else gets a version-number realignment.

## v3.12.6 (2026-05-06)

Python-only fix release. PHP / Ruby / Node ship the same version stamp for parity but carry no behavioural changes.

### Python - psycopg2 `%` substitution no longer trips PL/pgSQL function bodies (#40)

A migration containing a PL/pgSQL function with literal `%` characters in a `RAISE EXCEPTION` (or `format()`) call used to fail with the misleading:

> RuntimeError: Migration failed: list index out of range

The error message gave no hint that the `%` chars were the problem. The user-facing failure looked like a tina4 internal bug - actually psycopg2's argument-substitution system tripping on the literal percent signs.

**Root cause.** `PostgreSQLAdapter.execute(sql, params)` always called `cursor.execute(sql, params or [])`. psycopg2 interprets `%` as parameter placeholders WHENEVER the `params` arg is supplied - even an empty list `[]`. So a function body containing `RAISE EXCEPTION 'thing % conflicts with %', a, b` (perfectly valid PL/pgSQL) blew up because psycopg2 thought `%` was a placeholder and there were no values to substitute.

**Fix.** New `PostgreSQLAdapter._safe_execute(cursor, sql, params)` helper routes empty/None params through `cursor.execute(sql)` (no second arg), which makes psycopg2 skip the substitution pass entirely. Literal `%` chars flow through untouched. Applied at every `cursor.execute(...)` call site in the adapter (5 spots across `execute`, `fetch`, `fetch_one`).

**Tests.** 5 new unit tests in `tests/test_postgres_percent_substitution.py` pin the helper's branching. 3 live-Postgres regression tests in `tests/test_postgres_plpgsql_percent.py` exercise a real CREATE FUNCTION + trigger flow with literal `%` in the body - skipped automatically when no Postgres is reachable. Full suite: 2453 passing (was 2448).

**Cross-framework parity check.** PHP (`pg_query` vs `pg_query_params`) and Ruby (`exec` vs `exec_params`) already branch on params presence so they don't have this bug. Node uses `$1` placeholders not `%`, so the same class of bug doesn't apply.

### Long-standing tina4-js #37 confirmed fixed

`frond.form.submit` not following 3xx redirects - fixed in frond v2.1.2 back on April 11, 2026 (`xhr.responseURL` comparison + `window.location.href` navigation). All four framework `public/js/frond.min.js` copies carry the fix. The original issue stayed open because the reporter never confirmed against the patched build.

### Upgrade

Drop in. No `.env` changes, no API changes.

## v3.12.5 (2026-05-06)

PHP-only bug fix release. Python / Ruby / Node ship the same version stamp for parity but carry no behavioural changes.

### PHP - multipart bodies with file uploads now parse correctly (#135)

Two stacked bugs in `Tina4\Request::__construct` made `$request->body` come through as the raw multipart bytes (~11 KB blobs starting with `------WebKitFormBoundary...`) whenever the request included a file upload:

1. The constructor called `$this->parseBody()` BEFORE initialising `$this->files`. Inside parseBody's multipart branch, the line `$this->files = array_merge($this->files, $parsed['files'])` read an uninitialised typed property - fatal `Error`.
2. After fixing the init order, that same line tried to mutate the `readonly` `$files` property - another fatal `Error`.

Both errors got swallowed by the upstream error handler and the route handler received the raw multipart payload instead of the parsed associative array. Routes that worked fine for ordinary form posts broke the moment a file field came along.

**Fix.** Move `$this->files` initialisation AFTER `parseBody()` runs. parseBody stashes extracted multipart files on a new private mutable `$multipartFiles`; the constructor merges them into the readonly `$files` in a single assignment that respects the readonly contract.

4 new regression tests in `tests/Issue135Test.php` pin the constructor's contract. Full PHP suite: 2235 passing (was 2231).

### Upgrade

Drop in. No `.env` changes, no API changes, no other framework changes.

## v3.12.4 (2026-05-06)

Documentation-truth release. The `audit-truth.py` CI gate (introduced post-3.12.3) flagged 39 env vars referenced in docs that no framework actually read. This release closes that gap: 25 of them now exist in code, the other 14 are deleted from docs (11 hallucinations + 6 clustering vars deferred to [tina4#2](https://github.com/tina4stack/tina4/issues/2)). Both audit gates (CLI drift + env-var drift) are now strict in CI.

### 25 new env vars across all 4 frameworks

Server: `TINA4_HOST`, `TINA4_SUPPRESS`, `TINA4_ENV_FILE`. Health: `TINA4_HEALTH_PATH` (default `/__health`, with `/health` kept as a legacy alias), `TINA4_TRAILING_SLASH_REDIRECT`. Sessions: `TINA4_SESSION_HTTPONLY`, `TINA4_SESSION_NAME`, `TINA4_SESSION_SECURE`. Templates: `TINA4_TEMPLATE_CACHE_TTL` (`0` = permanent). GraphQL: `TINA4_GRAPHQL_AUTO_SCHEMA`, `TINA4_GRAPHQL_ENDPOINT`. Mail: `TINA4_MAIL_IMAP_ENCRYPTION` (`tls`/`starttls`/`none`). MCP: `TINA4_MCP`, `TINA4_MCP_PORT`. Swagger: `TINA4_SWAGGER_ENABLED`, `TINA4_SWAGGER_CONTACT_EMAIL`, `TINA4_SWAGGER_LICENSE`. Database: `TINA4_DB_POOL` (env override on the existing `Database(url, pool=N)` constructor argument).

### Logging - env-driven file output + rotation

Six new vars give you full control over logging without touching code:

| Var | Default | What it does |
|---|---|---|
| `TINA4_LOG_FILE` | _(empty - stdout only)_ | Path to a log file. Empty leaves you on stdout. |
| `TINA4_LOG_DIR` | `logs` | Directory for log files (joined with `_LOG_FILE` if relative). |
| `TINA4_LOG_FORMAT` | `text` | `text` or `json`. JSON mode emits one structured record per line. |
| `TINA4_LOG_OUTPUT` | `stdout` | `stdout`, `file`, or `both`. Strict - `stdout` means stdout only. |
| `TINA4_LOG_CRITICAL` | `false` | Enables a `Log.critical()` level above `error`. Off = no-op. |
| `TINA4_LOG_ROTATE_SIZE` | `10485760` (10 MB) | Rotate when the file exceeds this many bytes. `0` disables rotation. |
| `TINA4_LOG_ROTATE_KEEP` | `5` | Number of rotated files to retain (`app.log.1` ... `app.log.N`). Older ones are deleted. |

Implementation uses each language's stdlib - Python's `logging.handlers.RotatingFileHandler`, Ruby's `Logger.new(path, shift_age, shift_size)`, and a roll-your-own atomic-rename pattern in PHP and Node. Zero new dependencies in any framework.

### Documentation-truth CI gate now strict on both axes

The `audit-truth.py` script now blocks merges to `main` of `tina4-documentation` whenever a doc references a `tina4 <command>` or `TINA4_*` env var that doesn't exist in source. Previously CLI drift was strict; env drift was warn-only. Today both are strict.

### Tests added

- Python: +53 tests in `tests/test_env_vars.py` (2395 -> 2448)
- PHP: +59 tests in `tests/EnvVarTest.php` (2172 -> 2231)
- Ruby: +51 examples in `spec/env_vars_spec.rb` (2696 -> 2747)
- Node: +59 tests in `test/envVars.test.ts` (3204 -> 3263)

**Cross-framework total: 10,689 tests passing, +222 from 3.12.3.**

### Upgrade path

Drop in. No breaking changes - every new env var is opt-in with a sensible default. If you were setting any of the 17 deleted vars in your `.env`, the boot guard will warn (then ignore) - clean them out at your leisure.

## v3.12.3 (2026-05-05)

Cross-framework parity sweep. Two minor breaking changes in the Ruby and PHP public API that bring all four frameworks onto the same shape.

### Breaking changes (Ruby + PHP only)

**Ruby Container - predicate now uses `?` suffix.**

```ruby
# before (3.12.2 and earlier)
Tina4::Container.has(:mailer)        # outdated

# after (3.12.3)
Tina4::Container.has?(:mailer)       # idiomatic Ruby predicate
```

This brings Ruby in line with Python (`has()`), PHP (`has()`), and Node (`has()`) while still respecting Ruby's `?`-suffix idiom for predicates returning bool. The pre-existing `resolve` -> `get` rename happened earlier; only the predicate was lagging.

**ResponseCache public surface - middleware-only across all four frameworks.**

The cache has always been middleware. Two of the four frameworks (PHP, Ruby) historically exposed lookup/store as public methods, which let users couple to internals. The public API is now consistent across all four: use the middleware on a route, and read stats with module-level helpers.

```ruby
# Ruby - module-level helpers (parity with Python)
Tina4.cache_stats   # -> { hits:, misses:, size:, backend:, keys: }
Tina4.clear_cache   # flush all entries

# PHP - static methods on the class
\Tina4\Middleware\ResponseCache::cacheStats();
\Tina4\Middleware\ResponseCache::clearCache();
```

Internal methods that used to be public (`get`, `lookup`, `store`, `cache_response`) are now private. Tests that needed them retain access via `_internal*` test seams marked `@internal`.

### Doc parity - CLAUDE.md and book chapter 33

- **CLAUDE.md**: every framework's "Key Method Stubs" section now covers the same surface area Python documents - Queue, QueryBuilder, Frond, Api, Background Tasks, ResponseCache, etc. PHP added 4 sections; Ruby added 5; Node added 13.
- **Book chapter 33**: env var tables are now grounded in source. Each framework's chapter 33 lists every `TINA4_*` var its source actually reads. Found and fixed several gaps - Ruby was missing `TINA4_CACHE_*`, `TINA4_QUEUE_*`, `TINA4_KAFKA_*`, `TINA4_RABBITMQ_*`, `TINA4_MONGO_*`, `TINA4_WS_BACKPLANE`, and the entire `TINA4_SESSION_VALKEY_*` block.

### Other fixes

- **Ruby `lib/tina4/ai.rb`** - subprocess output is now force-encoded to UTF-8 before `String#strip`, fixing `Encoding::CompatibilityError` that crashed 4 ai specs on systems with non-ASCII pip output.
- **Node `test/serverParity.test.ts`** - sets `TINA4_OVERRIDE_CLIENT=true` so `start()` actually runs, plus emits the `N passed, M failed` summary line the runner expects. The test was effectively a no-op before; now it's recorded properly.

### Genuine gaps surfaced by the parity audit (follow-up, not blocking 3.12.3)

The chapter 33 audit flagged env vars Python documents that no other framework actually reads - Ruby/PHP/Node lack `TINA4_OPEN_BROWSER`, `TINA4_DEV_POLL_INTERVAL`, `TINA4_PUBLIC_DIR`, `TINA4_TOKEN_EXPIRES_IN` alias, plus a few framework-specific gaps (Ruby has no Mongo session backend; Node `TINA4_CSRF` defaults to `false` vs Python's `true`). Tracked for a future patch.

### Upgrade path

| Symptom | Fix |
|---|---|
| Ruby: `NoMethodError: undefined method 'has' for Tina4::Container` | Replace `has(:key)` with `has?(:key)` |
| PHP: `BadMethodCallException` calling `$cache->lookup(...)` | Use the middleware: `[ResponseCache::class, 'beforeCache']` / `[..., 'afterCache']`. Or call `_internalLookup` if you really need direct access (test code only - `@internal`). |
| Ruby: `NoMethodError: undefined method 'get' for ResponseCache instance` | Use `Tina4.cache_stats` / `Tina4.clear_cache` for stats. Lookup goes through the middleware. |

No `.env` changes from 3.12.2.

## v3.12.2 (2026-05-05)

Quality-of-life patch. Two related portability fixes - no breaking changes from 3.12.1.

### Firebird URL auto-detect

Firebird is the awkward one in the stack. Every other engine has a server-side database name (`postgres://host:port/dbname`), but Firebird wants either an absolute file path on the server, a Windows drive-letter path, or an alias. The classic URI form needs a double slash to keep the leading `/` of an absolute path through the URL parser - unintuitive to anyone used to the way postgres / mysql / mssql encode the database name.

The framework now accepts five equivalent forms and normalises all of them transparently:

| URL path you write | Resolved Firebird identifier |
|---|---|
| `//abs/path/db.fdb`   (classic double-slash) | `/abs/path/db.fdb` |
| `/abs/path/db.fdb`    (single-slash, intuitive) | `/abs/path/db.fdb` |
| `/C:/Data/db.fdb`     (Windows drive letter) | `C:/Data/db.fdb` |
| `/C%3A/Data/db.fdb`   (URL-encoded colon) | `C:/Data/db.fdb` |
| `/employee`           (Firebird alias) | `employee` |

For ops setups that keep server URL and DB location in separate config layers - or for Windows backslash paths that fight URL encoding - set `TINA4_DATABASE_FIREBIRD_PATH`. The env override wins over whatever path is in the URL.

```bash
TINA4_DATABASE_FIREBIRD_PATH=C:\firebird\data\app.fdb
TINA4_DATABASE_URL=firebird://SYSDBA:masterkey@localhost:3050/ignored
```

Shipped to all 4 frameworks. 11 regression tests per framework (8 unit + 3 live).

### Bug fix specific to PHP - `mysqli` localhost+port quirk

PHP's `mysqli` has a long-standing quirk where `host == "localhost"` triggers a Unix socket lookup and IGNORES the port argument entirely. Connecting to `mysql://...:53306` against a Docker container fails with "No such file or directory" - `mysqli` is hunting for `/tmp/mysql.sock` instead of opening a TCP connection. `MySQLAdapter::rewriteHostForTcp()` now rewrites `localhost` to `127.0.0.1` when a non-zero port is specified, forcing the TCP code path. Bare `mysql:///db` (no port) is preserved so existing socket-based setups keep working.

### Other fixes

- **chore(python):** `pyproject.toml` had drifted to `3.10.41` while `__init__.py` read `3.12.1`. Synced both to 3.12.2 so `uv build` and runtime introspection now agree.
- **chore(claude.md, all 4):** stale framework version banners in `CLAUDE.md` headers updated.

No `.env` changes from 3.12.1, no migration needed. Existing 3.12.1 installs upgrade by changing one version number.

## v3.12.1 (2026-05-04)

CI-only patch - no framework code changes from 3.12.0.

- **fix(ci, all 4):** every `publish.yml` workflow now declares `permissions: contents: write` on the publish job. Without this, `softprops/action-gh-release` 403'd against the default `GITHUB_TOKEN` on repos whose default Workflow permissions setting was read-only (Ruby and Node hit this every release; PHP and Python worked by luck of repo settings). The explicit declaration makes the workflow self-sufficient.
- **chore(ci):** bumped `softprops/action-gh-release` from `@v1` (unmaintained) to `@v2`.

No `.env` changes, no API changes, no migration needed. Existing 3.12.0 installs can upgrade without touching anything else.

The version-bump itself is the test: a successful 3.12.1 release proves the workflow fix works on Ruby and Node where 3.12.0 needed manual `gh release create`.

## v3.12.0 (2026-05-04)

> **Warning: Breaking change - read before upgrading.** Every framework env var now uses the `TINA4_` prefix. Existing `.env` files set with `DATABASE_URL`, `SECRET`, `SMTP_HOST`, `HOST_NAME`, etc. will cause the framework to refuse to boot. Run `tina4 env --migrate` to rewrite, or follow the rename table below.

### Why this release

Tina4's env vars had grown inconsistent. Some had the `TINA4_` prefix (`TINA4_DEBUG`, `TINA4_LOCALE`, `TINA4_CACHE_BACKEND`), others didn't (`DATABASE_URL`, `SECRET`, `SMTP_HOST`). Newcomers had to guess which convention applied to which feature. Existing tools and PaaS dashboards collided with un-prefixed names like `SECRET` and `API_KEY` that other libraries also read. Documentation drifted - 91 env-var names appeared in the docs that didn't exist in any framework, and 22 framework-specific env vars in the code didn't match the names users were told to set.

This release closes all three gaps with a single hard rename. No deprecation period, no fallback chain. The framework refuses to boot if it detects a legacy name in the environment, prints a list of every var to rename, and tells you which command to run.

### What changed

- **22 env vars renamed** to `TINA4_*` form. See the migration table below.
- **`tina4 env --migrate` CLI** added to all four frameworks. Reads your `.env`, rewrites it in place, leaves a `.env.bak` backup, prints a diff. Idempotent.
- **Boot-time guard** scans `os.environ` (or the language equivalent) for the 22 legacy names. If any are present, prints the rename map and exits with code 2. Bypass with `TINA4_ALLOW_LEGACY_ENV=true` for migration scripts that need both names set during transition.
- **All 4 framework books rewritten.** Chapter 33 (Environment Variables) is now a clean canonical list - every var prefixed, descriptions current, legacy names removed.
- **Doc-vs-code drift closed.** Of the 91 stale env vars previously documented, 61 were renames (corrected), 32 were never implemented (removed). The `audit-links.py` CI gate stays at 0 broken links / 0 broken anchors.
- **Frond bundle** rebuilt at v2.1.3 - `frond.min.js` footer now shows the version explicitly so users can verify what they have.

### Bug fixes shipped alongside the rename

- **#38 PostgreSQL UUID-PK transaction abort** - the post-INSERT `lastval()` probe is now wrapped in a SAVEPOINT, so UUID-PK INSERTs no longer poison the outer transaction with `InFailedSqlTransaction`. Live regression test against PostgreSQL 16. (Affects all 4 frameworks where the PG adapter does this probe.)
- **#39 Landing page + template auto-routing** -
  - Auto-routing now scans `src/templates/pages/` only. Partials, layouts, base.twig, errors/, components/, and `_*` files never auto-serve from a URL.
  - `TINA4_TEMPLATE_ROUTING=off` kills the feature entirely.
  - `src/public/index.html` auto-serves at `/` (and `/foo/` serves `src/public/foo/index.html`) - SPA hosting Just Works.
  - The framework landing page only renders when `TINA4_DEBUG=true`. Production never shows it; framework version, dev-admin link, and gallery don't leak to real users.
  - The malformed `HTTP/1.1 404 OK` status line is fixed - every status code now uses its canonical RFC 7231/9110 reason phrase.
- **#37 frond.form.submit redirect handling** - verified shipped at v2.1.x; `xhr.responseURL` change triggers `window.location` navigation correctly.
- **#36 Session file handler** - re-verified safeguards (lazy save, WebSocket skip, probabilistic GC, new-and-empty skip) all still in place.

### Migration - every renamed var

| Legacy name | New name |
|---|---|
| `DATABASE_URL` | `TINA4_DATABASE_URL` |
| `DATABASE_USERNAME` | `TINA4_DATABASE_USERNAME` |
| `DATABASE_PASSWORD` | `TINA4_DATABASE_PASSWORD` |
| `DB_URL` | `TINA4_DATABASE_URL` (alias dropped) |
| `SECRET` | `TINA4_SECRET` |
| `API_KEY` | `TINA4_API_KEY` |
| `JWT_ALGORITHM` | `TINA4_JWT_ALGORITHM` |
| `SMTP_HOST` | `TINA4_MAIL_HOST` |
| `SMTP_PORT` | `TINA4_MAIL_PORT` |
| `SMTP_USERNAME` | `TINA4_MAIL_USERNAME` |
| `SMTP_PASSWORD` | `TINA4_MAIL_PASSWORD` |
| `SMTP_FROM` | `TINA4_MAIL_FROM` |
| `SMTP_FROM_NAME` | `TINA4_MAIL_FROM_NAME` |
| `IMAP_HOST` | `TINA4_MAIL_IMAP_HOST` |
| `IMAP_PORT` | `TINA4_MAIL_IMAP_PORT` |
| `IMAP_USER` | `TINA4_MAIL_IMAP_USERNAME` |
| `IMAP_PASS` | `TINA4_MAIL_IMAP_PASSWORD` |
| `HOST_NAME` | `TINA4_HOST_NAME` |
| `SWAGGER_TITLE` | `TINA4_SWAGGER_TITLE` |
| `SWAGGER_DESCRIPTION` | `TINA4_SWAGGER_DESCRIPTION` |
| `SWAGGER_VERSION` | `TINA4_SWAGGER_VERSION` |
| `ORM_PLURAL_TABLE_NAMES` | `TINA4_ORM_PLURAL_TABLE_NAMES` |

### Names that stay un-prefixed (not framework config)

`PORT`, `HOST`, `NODE_ENV`, `RACK_ENV`, `RUBY_ENV`, `ENVIRONMENT` - these are runtime / PaaS conventions, not framework config. Heroku, Railway, Vercel, and friends set them; we keep reading them.

### How to upgrade

1. **Backup your `.env`:** `cp .env .env.bak.pre-v3.12`
2. **Run the migration:** `tina4 env --migrate` - rewrites your `.env` in place.
3. **Update PaaS dashboards:** Heroku, Railway, Vercel, Render, Fly.io etc - rename the same vars in your provider's env-var UI.
4. **Restart your app.** The boot guard verifies nothing legacy remains.

If your app uses `SECRET`, `DATABASE_URL`, or any other listed name in places besides `.env` (e.g. your CI pipeline's `env:` blocks), update those too - the boot guard checks `os.environ`, not just `.env`.

### Parity

All 4 frameworks aligned at **3.12.0**:
- tina4-python 3.11.32 -> 3.12.0
- tina4-php 3.11.32 -> 3.12.0
- tina4-ruby 3.11.32 -> 3.12.0
- tina4-nodejs 3.11.32 -> 3.12.0

Coordinated release across PyPI, Packagist, RubyGems, npm.

## v3.11.32 (2026-04-25)

**Critical fix - pool + transactions are now actually atomic.** Plus a coordinated parity release that aligns all four frameworks at the same version after months of drift.

Before this release, creating a `Database` with `pool > 0` silently broke transactions. The pool's round-robin checkout rotated to a different adapter on every call - so `start_transaction()` pinned its flag on adapter A, the executes autocommitted on adapters B and C, and the final `commit()` / `rollback()` landed on adapter D, which had nothing to commit. Result: `rollback()` was a no-op, writes leaked through, and no error or log surfaced the problem.

The fix pins one adapter to the calling context for the lifetime of a transaction. Each language uses its own primitive:

- **Python** - `threading.local()` on the `Database` instance
- **Ruby** - `Thread.current[:tina4_pinned_adapter_<obj_id>]`
- **Node.js** - `AsyncLocalStorage` from `node:async_hooks` (async-safe across overlapping awaits)
- **PHP** - per-instance property (PHP-FPM is one process per request; threading.local is unnecessary)

While pinned, every database call routes to the same adapter. `commit()` and `rollback()` release the pin so subsequent calls round-robin again.

- **fix (database / all 4):** adapter pinning across transaction scope in `Database._get_adapter()` (and language equivalents). Every backend is affected - SQLite, PostgreSQL, MySQL, MSSQL, Firebird. Firebird exposed it loudest because of its honest "commit-empty-txn is a real no-op" semantics; the others mostly hid the bug behind eager autocommits but still lost rollback atomicity.
- **tests (all 4):** new regression suite - three INSERTs followed by `rollback()` under `pool=4` now leaves zero rows (was leaking three). Three INSERTs followed by `commit()` persists exactly three. Pin-release after commit/rollback verified. `pool=0` regression test added so single-connection mode stays unaffected.
- **parity / version alignment:** all 4 frameworks bumped to 3.11.32 - closes the cross-framework version drift that had built up (PHP at 3.11.31, Python at 3.11.24, Ruby and Node at 3.11.19). A single coordinated release across all four registries: PyPI, Packagist, RubyGems, npm.

**No migration needed.** Code using `pool=0` (the default for every adapter except where explicitly raised) is unaffected. Code using `pool>0` will now actually honour transactions instead of silently dropping them.

**If you've been seeing intermittent "writes vanished" or "rollback didn't help" reports on a pooled `Database`, this release is the cause and the cure.**


## v3.11.13 (2026-04-16)

Issue-driven release. Everything reported in the open tina4-book issues either was fixed in this version or is already fixed in 3.11.12; this release consolidates the remaining bits and corrects documentation drift.

- **feat (router / all 4):** Explicit typed-parameter system shared across Python, PHP, Ruby, Node. Adds `alpha`, `alnum`, `slug`, `uuid`, and explicit `string` types in addition to the existing `int`/`integer`, `float`/`number`, `path`/`.*`. **Unknown type names now throw at registration** - `{name:str}`, `{id:inetger}`, etc. raise with a clear message listing the valid types instead of silently falling through to the default matcher. Fixes tina4-book#125. +45 new tests across the four suites.
- **fix (gallery / python+php+ruby):** Gallery Try-It / View buttons now open the deployed example in a new tab (`window.open(url, '_blank')`) instead of navigating away from the gallery home. Fixes tina4-book#115.
- **fix (ruby gemspec):** `sqlite3` promoted from `add_development_dependency` to `add_dependency`. Matches the "zero-config SQLite on first run" promise. Fixes tina4-book#100.
- **docs (tina4-book):** PHP Chapter 2 updated - correct port (7145), `->noAuth()` on write-method examples, and an explicit callout explaining the secure-by-default policy for POST/PUT/PATCH/DELETE. Addresses tina4-book#87, #94, #123.
- **docs (tina4-book):** Python `@template` decorator ordering corrected (must sit BELOW the route decorator) in book chapters 04 and 10; Python `request->query` vs `request->params` distinction in PHP chapter 1.
- **tests (python):** Session-handler tests updated to reflect the real default TTL of 3600s (were stale at 1800s).
- **verified already fixed in earlier 3.11.x releases** - closed comments posted on all of these:
<div v-pre>

  - #79 dotted numeric index (`{{ items.0.name }}`)
  - #80 `truncate` filter
  - #82 `{{ parent() }}` / `{{ super() }}` across all 4 frameworks
  - #83 Ruby dashboard - WEBrick is runtime dep
  - #89 `load_dotenv` rename, `DatabaseResult` methods, SQLite WAL locking
  - #91 Ruby `request.params` symbol + string keys via `IndifferentHash`
  - #93 Ruby `/docs/*` and bare `/*` wildcard routes
  - #97 Frond ternary operator
- **parity:** All 4 frameworks bumped to 3.11.13.

</div>


## v3.11.12 (2026-04-16)

**Breaking:** `sqlite:///X` URLs are now relative to the project root (cwd), matching the documented convention. For absolute paths use four slashes (`sqlite:////abs/path.db`) or a Windows drive letter (`sqlite:///C:/Users/app.db`).

Before this release, `TINA4_DATABASE_URL=sqlite:///data/app.db` was interpreted differently by every framework. Python/Node/Ruby tried to open `/data/app.db` (absolute) which crashed on macOS with `OSError: [Errno 30] Read-only file system: '/data'`. PHP did the same under the hood. All four frameworks now agree: three slashes = relative, four slashes = absolute.

- **fix (all 4):** `sqlite:///X` resolves under cwd; parent directory auto-created only when inside cwd. Absolute paths are trusted and never mkdir'd at root.
- **fix (python):** `_ensure_folders` no longer creates a bogus `src/migrations/` directory. The migration runner always looks at `migrations/` at the project root - there is only one correct location.
- **parity (php, ruby, node):** Same `sqlite:///X` parsing as Python. Dedicated `resolve_path` / `resolveSqlitePath` helpers in each framework so adapters consistently handle `:memory:`, `./` forms, Windows drive letters.
- **tests:** 9 new Python tests in `TestSQLiteConnectionPath` + `TestProjectFolders`. 4 new PHP tests in `DatabaseUrlTest` covering relative/absolute/Windows/bruce-regression. 6 new Ruby specs in `database_drivers_spec.rb :: SqliteDriver.resolve_path`. Node URL tests expanded in `database.test.ts` with the full relative/absolute/Windows/:memory: matrix.
- **parity:** All 4 frameworks bumped to 3.11.12.

**Migration note:** If your `.env` has `TINA4_DATABASE_URL=sqlite:///data/app.db`, it will now create `./data/app.db` in the project root (which is what most users actually want). If you genuinely want an absolute path, change to `sqlite:////data/app.db` (four slashes).


## v3.11.11 (2026-04-16)

- **fix (python ORM):** `Field.validate` no longer re-coerces values that are already the correct type. Previously, any PostgreSQL/MSSQL read of a row containing a `DateTimeField` crashed because `datetime(datetime_instance)` raises `TypeError`. The fix accepts native driver types (`datetime`, `bytes`, `int`, `bool`, `float`, `str`) without re-wrapping, and parses ISO-8601 strings into `datetime` for SQLite. See `tina4-python/plan/orm-field-validate-native-types.md`.
- **fix (python ORM):** `BooleanField` vs `IntegerField` ordering handled explicitly. `BooleanField(1)` still coerces to `True`, `IntegerField(True)` still coerces to `1`; no regression for either direction (bool is a subclass of int in Python).
- **tests (python):** 10 new `TestFieldsNativeTypes` cases covering datetime/int/bool/float/bytes/string/ForeignKey round-trips.
- **tests (parity):** Regression-guard "datetime round-trip on read path" tests added to PHP (`ORMV3Test`), Ruby (`orm_spec`) and Node.js (`orm.test.ts`) so an equivalent bug can't creep in there later.
- **parity:** All 4 frameworks bumped to 3.11.11.


## v3.11.10 (2026-04-15)

- **fix (php):** Hot-reload loop - DevAdmin's polling fallback used `mt=0` as the baseline, so the first poll after every page load triggered `location.reload()`, which reset `mt=0` again. Loop now initialises the baseline on the first poll.
- **fix (php):** Reload sentinel removed - PHP was the only framework recursively walking `src/` and touching `src/.reload_sentinel` on every reload POST. The sentinel lived inside the Rust CLI's watched tree and fed back into the watcher, triggering a second loop. Replaced with the same in-memory counter used by Python/Ruby/Node.
- **fix (php):** Polling no longer starts more than once when the WebSocket reconnect retry budget is exhausted (added a `pollStarted` guard).
- **feat (parity):** `GET /__dev/api/queue/topics` and `GET /__dev/api/queue/dead-letters` added to PHP, Ruby and Node (previously only in Python). PHP queue endpoints now read from the real `Tina4\Queue` backend instead of returning stubs.
- **feat (devadmin):** Refreshed `tina4-dev-admin.js` bundle (87.8 KB) across all 4 frameworks - adds the topic selector dropdown, inline payload expand/copy, and corrected version display.
- **tests:** 4-way parity tests for hot-reload: mtime starts at 0, POST /__dev/api/reload bumps the counter, no sentinel file is written to disk, mtime is monotonic across successive reloads. Mirrored in `tina4-php/tests/DevAdminTest.php`, `tina4-python/tests/test_dev_admin.py`, `tina4-ruby/spec/dev_admin_spec.rb`, `tina4-nodejs/test/devAdmin.test.ts`.
- **parity:** All 4 frameworks bumped to 3.11.10.


## v3.11.9 (2026-04-15)

Catch-up release covering v3.11.0 -> v3.11.9 across all 4 frameworks.

- **feat (websocket):** Full WebSocket parity across Python/PHP/Node/Ruby - `get_client_rooms()` / `getClientRooms()`, `route()` usable as decorator or direct handler registration, matching room/broadcast semantics, plus new parity tests on all 4.
- **feat (graphql):** Input validation and field-level `@auth` directives with context threading.
- **feat (graphql):** Auto-discovery of schemas; removed legacy DevAdmin HTML/JS in favour of the new UI.
- **feat (devadmin - Python):** Queue tab with topic selector, dead-letter listing and replay endpoints, inline payload expand/copy, version display.
- **feat (cli):** Rust CLI now owns file watching - frameworks receive `POST /__dev/api/reload` and internal watchers are disabled when launched by the Rust CLI (`--managed`).
- **fix (cli):** `parseFlags` / `parse_flags` / `parseCliArgs` no longer swallow `host:port` or positional args after boolean flags.
- **fix (scss):** SCSS recompilation loop fixed; output path corrected to `src/public/css/` to match CLI and static serving.
- **fix (frond - Python):** Numeric dotted index for lists (`items.0.name`) now resolves correctly.
- **fix (router - Ruby):** Bare `/*` wildcard capture exposed under `"*"` key for parity.
- **fix (orm - PHP):** Three data-sync bugs fixed: `load()` double-fill, `getPrimaryKeyValue`, `save()` ID sync.
- **fix (graphql):** `from_orm` / `fromOrm` list resolver used `select(skip=)` instead of `all(offset=)`.
- **fix (metrics):** Windows backslash paths normalised to forward slashes.
- **fix (app - PHP):** No longer crashes on notices/deprecations in loaded files; `run()` now prints the banner when starting the server directly.
- **chore:** Example demo store ships with the repo; Windows-friendly setup; `.env.example` and setup scripts added.
- **parity:** All 4 frameworks bumped to 3.11.9. PHP aligned to the 3.x tag scheme on `v3`.

## v3.10.99 (2026-04-12)

- **breaking:** `autoMap` now defaults to `true` - ORM models automatically map between camelCase properties and snake_case DB columns. Set `public bool $autoMap = false;` on your model to restore the old behaviour.
- **breaking:** `all()` now returns a flat array of model instances instead of `['data' => [...], 'total' => N, ...]`. Use `count()` separately if you need the total.
- **feat:** `toDict(include, case)` parameter - pass `case: 'snake'` to get snake_case keys matching DB columns, or `case: 'camel'` (default) for camelCase.
<div v-pre>

- **feat:** Frond `replace` filter now accepts dict args - `{{ v|replace({"T": " ", "-": "/"}) }}` for multiple substitutions in one call.
- **feat:** `$app->background(callback, interval)` - register periodic tasks that run cooperatively in the `stream_select` event loop. No threads, no separate processes.
- **feat:** Background timing guard - warns when callbacks exceed their interval, helping developers identify blocking operations.
- **feat:** WebSocket room management moved to `Server` class - `joinRoom()`, `leaveRoom()`, `broadcastToRoom()` now work reliably via `WebSocketConnection->server`.
- **feat:** Docker image now bundles the example store demo - `docker run tina4stack/tina4-php:v3` starts a working app out of the box.
- **fix:** AutoCrud updated for new `all()` return format.
- **fix:** Cart nav badge now updates reactively on quantity change and item removal.
- **fix:** Non-blocking queue consumer - `processOrders()` uses `$queue->pop()` instead of blocking `$queue->consume()`.
- **tests:** 6 new parity tests covering `toDict(case:)`, `autoMap` default, `replace` filter (dict + positional), and `background()` registration. 2,345 tests passing.
- **parity:** All features shipped identically across Python, PHP, Ruby, Node.js.

</div>

## v3.10.97 (2026-04-11)

- **fix:** frond.form.submit redirect handling - XHR follows 3xx redirects transparently; fixed by detecting `xhr.responseURL` mismatch and navigating instead.
- **dep:** Updated frond.min.js to v2.1.2.
- **parity:** All 4 frameworks bumped to 3.10.97.

## v3.10.93 (2026-04-11)

- **fix:** Frond bracket depth tracking in `findOutsideQuotes()` and `splitOutsideQuotes()` - expressions like `$arr[$i % 2]` no longer treated as top-level arithmetic.
- **fix:** Frond subscript expression evaluation - bracket content uses `evaluateExpression()` instead of `resolveVariable()`, enabling `arr[loop.index0 % 2]`.
- **fix:** Frond slice with variable bounds - `items[start:end]` evaluates bounds through `evaluateExpression()`.
- **docs:** Developer skills updated - Metrics Dashboard guidance, Frond Template Parity rules, `@noauth` security warnings.
- **parity:** All Frond fixes applied identically across Python, PHP, Ruby, Node.js. 2,339 tests passing (263 Frond).

## v3.10.92 (2026-04-10)

- **feat:** Add `RateLimiterMiddleware` class with `beforeRateLimit()`, `check()`, `reset()` static methods.
- **breaking:** Rename `ErrorOverlay` methods - `render()` -> `renderErrorOverlay()`, `renderProduction()` -> `renderProductionError()`.
- **feat:** Add `Server::handle(Request $request): Response` for cross-framework parity.
- **feat:** Add `DatabaseResult::size()` method.
- **breaking:** Rename `WebSocketBackplane::create()` -> `WebSocketBackplane::createBackplane()`.
- **feat:** Add `DevAdmin::health()` method.
- **feat:** Add `ScssCompiler::compileScss()` method.
- **fix:** Add `DatabaseSessionHandler::delete()` delegating to `destroy()`.
- **fix:** `SmokeTest` - pass secret explicitly to `Auth::getToken()` to fix test ordering issue.
- **parity:** 44/44 cross-framework features green. 2,305 tests passing.

## v3.10.91 (2026-04-10)

- **feat:** Add parity methods - `GraphQLType::parse()`, `Response::send()` params, `MCP::registerRoutes()` optional router.
- **breaking:** Rename `from()` -> `fromTable()`, `template()` -> `render()` - align with Python canonical names.

## v3.10.90 (2026-04-09)

<div v-pre>

- **docs:** Chapter 4 (Templates) - new "Dumping Values for Debugging" section covering both `{{ $x|dump }}` and `{{ dump($x) }}` forms, their shared `<pre>var_dump()</pre>` output, and the `TINA4_DEBUG=true` production gate. Filter table entry updated to reference the new section.
- **docs:** `plan/parity/parity-template.md` updated with a cross-framework dump helper comparison table and marks dump parity as confirmed across all 4 frameworks at v3.10.89.
- **chore:** Version sync release - brings all 4 frameworks to the same patch version (3.10.90) so downstream users can upgrade PHP/Python/Ruby/Node.js in lockstep without hunting version mismatches.

</div>

## v3.10.89 (2026-04-09)

<div v-pre>

- **feat:** `{{ dump(value) }}` global function form added to Frond alongside the existing `{{ value|dump }}` filter. Both call a single `Frond::renderDump()` helper and produce identical output (`<pre>var_dump()</pre>`).
- **security:** Dump is now **gated on `TINA4_DEBUG=true`**. In production (env var unset or `false`) both the filter and function silently return an empty string. This prevents accidental leaks of internal state, object shapes, and sensitive values into rendered HTML when a developer leaves a `{{ dump($x) }}` call in a template.
- **test:** 4 new tests in `FrondTest.php` covering debug-mode output, production silencing, function/filter parity, and function-form production silencing.

</div>

## v3.10.87 (2026-04-09)

- **fix:** Dev toolbar no longer vanishes after a hot-reload. `Server::onFilesChanged()` used to call `Router::clear()` and then loop `include_once` over every `.php` file in `src/routes/`. Because `include_once` is a no-op for already-included files, routes were never re-registered after a template/CSS/JS edit - subsequent requests fell through to the 404 handler and the dev toolbar injection was lost. The router is now left intact on template/asset edits (Frond re-reads templates in dev mode, static files are served from disk per request, so nothing else needs to move). PHP file edits log a warning that a full server restart is required (classes cannot be redeclared in-process).
- **fix:** This also resolves a related issue where rapid browser refreshes during hot reload would return 500s - the router wipe left a brief window with zero routes registered.

## v3.10.86 (2026-04-09)

- **feat:** `$foreignKeys` property on `ORM` auto-wires both sides of a foreign key relationship. Declaring `public array $foreignKeys = ['user_id' => 'User']` injects a `belongsTo` accessor (`$post->user`) on the declaring model and a `hasMany` accessor (`$user->posts`) on the referenced model via a cross-model FK registry. Extended form supports a custom has-many key: `['user_id' => ['model' => 'User', 'related_name' => 'blog_posts']]`.
- **feat:** Cross-framework parity - same FK auto-wiring semantics now available in Python (`ForeignKeyField`), Ruby (`foreign_key_field`), and Node.js (`type: "foreignKey"`)
- **docs:** Chapter 6 (ORM) updated with a new "$foreignKeys - Auto-Wired Relationships" section

## v3.10.85 (2026-04-09)

- **fix:** Removed duplicate `Job` class from `Queue.php` - canonical definition is `Job.php` only
- **fix:** `Job.php::fail()` now delegates to `writeFailed()` instead of calling private `getBasePath()` directly

## v3.10.84 (2026-04-09)

- **fix:** Router/middleware was setting `request.user` / `request.auth` / auth payload to `true` (boolean) instead of the actual JWT payload after `validToken()` was changed to return bool - any code reading `request.user["sub"]` etc. would have failed silently or crashed
- **fix:** CSRF middleware was not correctly rejecting invalid tokens (nil check on bool result always passed)
- **fix:** `toObject()` declared wrong return type (`array` vs actual `object`)
- **fix:** Router `request.user` and gallery auth verify endpoint updated for bool `validToken`
- **add:** Headless routing auth payload integration tests to prevent regression

## v3.10.83 (2026-04-08)

- **fix:** CORS headers now set before auth short-circuit (#106)
- **fix:** ORM find/all/where no longer crash with DatabaseResult object (#108)
- **fix:** toObject() returns stdClass, not array (#107)
- **fix:** Firebird absolute path no longer strips leading slash (#101)
- **feat:** WebSocket rooms - joinRoom, leaveRoom, broadcastToRoom, getRoomConnections, roomCount
- **feat:** queue signature parity - instance-scoped, no topic params on public methods
- **feat:** auth alias cleanup - removed createToken/validateToken aliases

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js


## Version History

Tina4 PHP follows semantic versioning. The major number changes when something breaks. The minor number changes when something new arrives. The patch number changes when something gets fixed. Each release is available on Packagist.

This chapter covers the full v3 line -- from the first release candidate through the current stable release. If you are upgrading from v2, read Chapter 37 first. It covers every breaking change and gives you a migration checklist.

---

## v3.10.68 (2026-04-03) - Full Parity Release
- **100% API parity** across Python, PHP, Ruby, Node.js - 30+ issues fixed
- **ORM:** save() returns self/false, arrays not tuples, toDict/toAssoc, scope registers method, where()/all() on Node, count() on PHP
- **Auth:** expires_in minutes, PBKDF2 260k, env TINA4_SECRET fallback, API key fallback
- **Session:** dual-mode flash(), get_flash, cookieHeader, getSessionId
- **Database:** execute() bool/DatabaseResult, get_last_id/get_error, getColumns, cacheStats
- **Request/Response:** files dict, query, cookies, contentType, xml(), callable
- **Queue:** consume() poll_interval
- **WebSocket:** event naming, connection properties
- **GraphQL:** schema_sdl() + introspect() on all 4
- **Events:** emitAsync() on all 4
- **i18n:** zero-dep YAML support

## v3.10.67 (2026-04-03)
- **load() returns bool** - `$model->load($sql, $params)` calls selectOne internally, populates the instance, returns `true`/`false`. Use `findById()` for PK lookups
- **api.upload()** added to tina4-js - sends FormData with Bearer token auth for multipart file uploads
- **ORM CLAUDE.md rewrite** - all method stubs now match actual API signatures
- **File upload docs** - `$request->files` format documented in CLAUDE.md

## v3.10.66 (2026-04-03)
- **Metrics file detail fix** - clicking bubbles in framework scanning mode now resolves paths correctly via scan root tracking

## v3.10.65 (2026-04-03)
- **Metrics 3-stage test detection** - filename, path, and content matching
- **Metrics framework mode** - scans framework source with correct relative paths
- **tina4 console** - interactive REPL with framework loaded
- **tina4 env** - interactive environment configuration
- **Brand** - "TINA4 - The Intelligent Native Application 4ramework"
- **Quick references** - 36 sections, DotEnv API documented
- **37 chapters** - 7 new (Events, Localization, Logging, API Client, WSDL/SOAP, DI Container, Service Runner)
- **MongoDB + ODBC adapters** across all 4 frameworks
- **Pagination standardized** - limit/offset primary, merged dual-key response
- **Port kill-and-take-over** on startup

---

## v3.10.60 (2026-04-03)
- **tina4 console** - interactive PHP REPL with framework loaded ($db, $app, Router, Auth)
- **tina4 env** - interactive environment configuration
- **Brand update** - "TINA4 - The Intelligent Native Application 4ramework"
- **Dynamic version** - reads from composer metadata at runtime, no hardcoded constant
- **Packagist v2 API** - version checker uses repo.packagist.org
- **@noauth docblock** - annotations now affect dispatch (#114)
- **Port kill-and-take-over** - default port always reclaimed
- **MongoDB adapter** (ext-mongodb), **ODBC adapter** (pdo_odbc)
- **Pagination standardized** - limit/offset primary, merged dual-key response
- **#101** Firebird paths, **#102** autoMap uppercase, **#104** TINA4_DATABASE_URL, **#105** CORS fix

---

## v3.10.57 (2026-04-02)
- **MongoDB adapter** - `Database("mongodb://host:port/db")`, requires ext-mongodb
- **ODBC adapter** - `Database("odbc:///DSN=MyDSN")` via pdo_odbc
- **Pagination standardized** - limit/offset primary, merged dual-key toPaginate() response
- **Test port at +1000** - user testing port (e.g. 8146) stable, no hot-reload
- **Dynamic version** - read from composer metadata, no hardcoded constant
- **Packagist v2 API** - version checker uses repo.packagist.org/p2/
- **#101** FirebirdAdapter path parsing preserves absolute paths
- **#102** ORM snakeToCamel handles uppercase columns
- **#104** ORM ensureDb() auto-discovers TINA4_DATABASE_URL
- **#105** CorsMiddleware matches request origin correctly
- **#114** @noauth docblock annotations now affect dispatch
- **108 features at 100% parity**, 2,220 tests

---

## v3.10.54 (2026-04-02)
- **Auto AI dev port** - second socket on port+1 with no-reload when TINA4_DEBUG=true
- **TINA4_NO_RELOAD** env var + --no-reload CLI flag
- **#101** FirebirdAdapter path parsing preserves absolute paths
- **#102** ORM snakeToCamel handles uppercase columns (Firebird/Oracle)
- **#104** ORM ensureDb() auto-discovers TINA4_DATABASE_URL
- **#105** CorsMiddleware matches request origin correctly
- **SQLite commit()** no-op without transaction
- **Gallery fixes** - SQLite paths, auth bypass
- **QueryBuilder docs** - added to ORM chapter

---

## v3.10.48 - April 2, 2026

### Bug Fixes

**FrankenPHP requires `--production` flag** - FrankenPHP no longer auto-detected when debug is off. Use `tina4php serve --production` to enable it. Gallery tests (19) and live reload tests (36) added. Fixed `DotEnv::load()` -> `DotEnv::loadEnv()` in Server.php.

---

## v3.10.46 - April 1, 2026

### Test Coverage

Massive test expansion - 605 new tests added across session handlers, queue backends, database drivers, Frond template engine, dev admin, ORM, auth, seeder, log, service runner, container, CORS, form token, HTML element, migration, i18n, events, SCSS, CRUD, rate limiter, and CSRF middleware. PHP now at 1,937 tests with full parity across all 49 core areas.

### Bug Fixes

**CSRF query param check** - Fixed `$request->params` shadowing `$request->query` in the CSRF middleware, so query string token detection now works correctly.

---

## v3.10.45 - April 1, 2026

### Bug Fixes

**CLI serve hijack** - When `index.php` calls `App::run()`, the CLI `serve` command now sets a `TINA4_CLI_SERVE` constant so `run()` returns early, letting the CLI manage the server lifecycle (port, debug mode, browser open).

---

## v3.10.44 - April 1, 2026

### New Features

**Database tab redesign** - The dev admin Database panel now uses a split-screen layout. Tables are listed on the left as a navigation sidebar with click-to-select highlighting. The query editor, toolbar, and results occupy the right panel.

**Copy CSV / Copy JSON** - Two new buttons in the database toolbar copy query results to the clipboard in CSV or JSON format.

**Paste data** - A Paste button opens a modal for pasting JSON arrays or CSV/tab-separated data. Auto-detects the format and generates INSERT statements. Prompts for a table name if none is selected, and generates CREATE TABLE for new tables. SQL input passes through unchanged.

**Multi-statement execution** - The query runner handles multiple SQL statements separated by semicolons, running them in a single transaction with automatic rollback on error.

**Database badge on load** - The Database tab count badge shows the table count immediately on page load.

**Star wiggle animation** - The GitHub star button on the landing page uses an empty star (*) with a wiggle animation: 3-second delay, then wiggles at random 3-18 second intervals.

### Bug Fixes

**Default port** - PHP default port confirmed as 7145 (PHP=7145, Python=7146, Ruby=7147, Node=7148).

**SQLite LIMIT fix** - Prevents double-LIMIT errors when browsing tables in the dev admin.

**browseTable quote escaping** - Fixed broken onclick handlers for table names using addEventListener.

<div v-pre>

**Frond template engine** - Fixed string concatenation (`~` operator) and inline if/else expressions (`{{ 'yes' if active else 'no' }}`). A greedy quoted-string fallback in `evaluateLiteral()` was treating compound expressions as single string literals.

</div>

### Test Coverage

Major test expansion - 200 new tests added (FakeData 42, Cache 30, DevMailbox 33, Static files 31, Metrics 20, CLI scaffolding 31, plus v3.10.44 feature tests). 1,532 tests passing, 0 failures.

---

## v3.10.40 - April 1, 2026

### Bug Fixes

**Dev overlay version check** - Fixed misleading "You are up to date" message when running a version ahead of what's published on Packagist. The overlay now shows a purple "ahead of Packagist" message. Also added a breaking changes warning (red banner with changelog link) when a major or minor version update is available.

---

## v3.10.39 - April 1, 2026

### Breaking Changes

**`Auth::hashPassword()` - separator changed from `:` to `$`**

The password hash format now uses `$` as a separator (matching Python, Ruby, and Node.js):

```
# BEFORE: pbkdf2_sha256:100000:salt:hash

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

# AFTER:  pbkdf2_sha256$100000$salt$hash

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

```

Existing hashed passwords stored in your database **will not verify** after upgrade. Rehash passwords on next user login:

```php
if (!Auth::checkPassword($password, $storedHash)) {
    // try old format first, then rehash
}
```

**`Database::update()` and `Database::delete()` filter signature changed**

```php
// BEFORE (v3.10.38 and earlier) - associative array filter
$db->update('users', ['name' => 'Alice'], ['id' => 1]);
$db->delete('users', ['id' => 1]);

// AFTER (v3.10.39+) - SQL string + params (matches Python, Ruby, Node.js)
$db->update('users', ['name' => 'Alice'], 'id = ?', [1]);
$db->delete('users', 'id = ?', [1]);
```

**`Router::list()` removed - use `Router::getRoutes()` or `Router::listRoutes()`**

```php
// BEFORE
$routes = Router::list();

// AFTER
$routes = Router::getRoutes();   // or Router::listRoutes()
```

### New Features

**`ORM::findById(int|string $id)`** - explicit primary method (with `find()` and `load()` as aliases).

**`Session`: `TINA4_SESSION_HANDLER` env var** - replaces `TINA4_SESSION_BACKEND` (old name still accepted for backward compatibility).

**`Session\RedisSessionHandler`** - new zero-dependency Redis session handler using raw RESP protocol over TCP sockets. Configure with `TINA4_SESSION_REDIS_HOST`, `TINA4_SESSION_REDIS_PORT`, `TINA4_SESSION_REDIS_PASSWORD`, `TINA4_SESSION_REDIS_DB`.

**`Database::cacheStats()` and `Database::cacheClear()`** - query cache wired to `TINA4_DB_CACHE=true` env var.

---

## v3.10.38 -- April 1, 2026

### Code Metrics & Bubble Chart

The dev dashboard (`/__dev`) now includes a **Code Metrics** tab with a PHPMetrics-style bubble chart visualization. Files appear as animated bubbles sized by LOC and colored by maintainability index. Click any bubble to drill down into per-function cyclomatic complexity.

The metrics engine uses `token_get_all()` for zero-dependency static analysis covering cyclomatic complexity, Halstead volume, maintainability index, coupling, and violation detection. File analysis is sorted worst-first. Results are cached for 60 seconds.

### AI Context Installer

`bin/tina4php ai` now presents a simple numbered menu instead of auto-detection. Select tools by number, comma-separated or `all`. Already-installed tools show green. Generated context includes the full skills table.

### Dashboard Improvements

Full-width layout, sticky header/tabs, full-screen overlay. Removed junk migrations (`mooo`, `hkhkhk`), sample routes, and test templates.

### Cleanup

Removed old `plan/` spec documents, replaced with `PARITY.md` and `TESTS.md`. Central parity matrix added to tina4-book.

---

## v3.10.x -- Previous Releases

**Released:** 28-30 March 2026

The v3.10 line introduced the Frond template engine as a singleton, automatic ORM field mapping, transaction safety, the `tina4 ai` CLI command, and a round of Frond parser fixes.
### v3.10.29 -- `tina4 ai` Command (30 March 2026)

The `tina4 ai` CLI command stopped returning a stub message and started doing real work. It scans your project for AI coding tools -- Claude Code, Cursor, GitHub Copilot, Windsurf, Aider, Cline, and OpenAI Codex -- then installs context files for each one it finds.

```bash
# Detect tools and install context files

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

tina4 ai

# Install for all known AI tools

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

tina4 ai --all

# Overwrite existing context files

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

tina4 ai --force
```

### v3.10.28 -- DevReload Performance Fix (30 March 2026)

The development server's live-reload system polled too often and reloaded too fast. This patch fixed both problems.

- **Poll interval** increased from 2 seconds to 3 seconds (configurable via `TINA4_DEV_POLL_INTERVAL`)
- **Debounce** added a 500ms window before triggering a reload, preventing rapid successive refreshes
- **CSS hot-reload** now busts stylesheet cache links instead of forcing a full page reload

```php
// .env -- set poll interval in milliseconds
TINA4_DEV_POLL_INTERVAL=1000  // 1 second
TINA4_DEV_POLL_INTERVAL=5000  // 5 seconds
```

### v3.10.27 -- Frond Macro HTML Escaping Fix (30 March 2026)

<div v-pre>

Macro output was getting HTML-escaped when used inside expressions. A `{% macro %}` that returned HTML would render as visible `&lt;div&gt;` tags instead of actual markup. This patch marks macro output as safe, matching standard Twig behaviour.

</div>

**Before (broken):**

```twig
{% macro button(label) %}
  <button class="btn">{{ label }}</button>
{% endmacro %}

{# Rendered as: &lt;button class=&quot;btn&quot;&gt;Click&lt;/button&gt; #}
{{ button("Click") }}
```

**After (fixed):**

```twig
{# Renders as: <button class="btn">Click</button> #}
{{ button("Click") }}
```

### v3.10.26 -- Rebrand and ORM Transaction Safety (30 March 2026)

Two changes landed together. The framework rebranded to "This Is Now A 4Framework" across all default pages, CLI banners, and READMEs. More important: ORM `save()`, `delete()`, and `restore()` now wrap their operations in explicit transactions.

**Before (manual workaround for SQLite):**

```php
$db->startTransaction();
try {
    $user = new User();
    $user->name = "Alice";
    $user->save(); // Without this wrapper, SQLite could silently drop the write
    $db->commit();
} catch (\Exception $e) {
    $db->rollback();
}
```

**After (automatic transaction wrapping):**

```php
$user = new User();
$user->name = "Alice";
$user->save(); // save() now calls startTransaction() / commit() / rollback() internally
```

The fix also removed the hardcoded `version` field from `composer.json`, which was blocking Packagist sync.

### v3.10.22-24 -- Form Tokens and Template Fixes (29-30 March 2026)

- **v3.10.24** -- Fixed stale templates in dev mode. The Frond engine now checks file modification times during development
- **v3.10.23** -- Added `formTokenValue` and `form_token_value` as template globals for CSRF protection
- **v3.10.22** -- Form tokens now include a nonce in the JWT payload, making each token unique per form render

```twig
<form method="POST" action="/users">
  <input type="hidden" name="formToken" value="{{ formTokenValue }}">
  <input type="text" name="name">
  <button type="submit">Create</button>
</form>
```

### v3.10.18-20 -- Frond Parser Fixes (28-29 March 2026)

- **v3.10.20** -- Race-safe `getNextId()` for pre-generating database IDs. Frond engine optimization for template compilation
- **v3.10.18** -- Fixed ternary and inline-if parsing when the expression contained quoted strings

**Before (broken):**

```twig
{# This crashed the parser because the colon inside the string confused the ternary operator #}
{{ isActive ? "status: active" : "status: inactive" }}
```

**After (fixed):**

```twig
{# Parser now tracks quote boundaries before splitting on operators #}
{{ isActive ? "status: active" : "status: inactive" }}
```

### v3.10.14-16 -- Filters, Auto-Commit, and ID Generation (28 March 2026)

- **v3.10.16** -- Added `to_json`, `tojson`, and `js_escape` template filters
- **v3.10.15** -- Fixed the `|replace` filter when the replacement string contained backslashes
- **v3.10.14** -- Added `get_next_id()` for engine-aware ID pre-generation
- **v3.10.13** -- ORM now auto-commits on write operations

```twig
{# to_json filter -- pass PHP data to JavaScript #}
<script>
  const config = {{ settings|to_json }};
</script>

{# js_escape filter -- safe string embedding in JavaScript #}
<script>
  const message = "{{ userInput|js_escape }}";
</script>
```

### v3.10.10-12 -- Firebird, Sessions, and Dictionary Access (28 March 2026)

- **v3.10.12** -- Session garbage collection and NATS backplane parity
- **v3.10.11** -- Fixed dictionary access with variable keys in Frond templates
- **v3.10.10** -- Fixed Firebird migration runner for idempotent schema changes

**Before (broken in v3.10.9):**

```twig
{% set key = "name" %}
{# This returned null instead of the value #}
{{ user[key] }}
```

**After (fixed in v3.10.11):**

```twig
{% set key = "name" %}
{# Now resolves the variable and uses it as the dictionary key #}
{{ user[key] }}
```

### v3.10.5 -- Frond Quote-Aware Operator Matching (28 March 2026)

Template operators (`~`, `??`, comparisons) no longer match inside quoted strings. The expression evaluator gained `findOutsideQuotes()` and `splitOutsideQuotes()` helpers.

### v3.10.1 -- autoMap for ORM Field Mapping (28 March 2026)

The ORM gained an `$autoMap` flag. Set it to `true` and the ORM converts between `snake_case` database columns and `camelCase` PHP properties without manual field mapping.

**Before (manual mapping):**

```php
class UserProfile extends \Tina4\ORM {
    public $tableName = "user_profiles";
    public $fieldMapping = [
        "first_name" => "firstName",
        "last_name"  => "lastName",
        "created_at" => "createdAt",
    ];
}
```

**After (automatic mapping):**

```php
class UserProfile extends \Tina4\ORM {
    public $tableName = "user_profiles";
    public $autoMap = true;

    // DB columns: first_name, last_name, created_at
    // Auto-mapped to: $firstName, $lastName, $createdAt
}
```

Explicit entries in `$fieldMapping` take precedence. The auto-mapper never overwrites manual mappings.

### v3.10.0 -- Singleton Frond Engine (28 March 2026)

The Frond template engine became a singleton. One instance serves all template renders during a request, eliminating redundant initialization and token parsing. This is an internal change -- no API differences -- but template-heavy pages render faster.

---

## v3.9.x -- QueryBuilder, Sessions, Security

**Released:** 26-27 March 2026

The v3.9 line brought three headline features: a fluent query builder, automatic sessions, and secure-by-default routing. It also fixed a critical `setcookie()` error in the built-in server.

### v3.9.0 -- QueryBuilder, Sessions, Path Injection (26 March 2026)

**QueryBuilder.** A fluent SQL builder that works standalone or through the ORM.

```php
// Through the ORM
$admins = User::query()
    ->where("role = ?", ["admin"])
    ->orderBy("name")
    ->limit(10)
    ->get();

// Standalone
$results = QueryBuilder::fromTable("orders")
    ->where("total > ?", [100])
    ->join("customers", "customers.id = orders.customer_id")
    ->orderBy("total DESC")
    ->get();
```

The builder supports `select`, `where`, `orWhere`, `join`, `leftJoin`, `groupBy`, `having`, `orderBy`, `limit`, `first`, `count`, `exists`, and `toSql`.

**Path parameter injection.** Route handlers receive path parameters as named function arguments.

```php
// The framework injects $id directly into the handler
Router::get("/users/{id:int}", function (int $id) {
    $user = (new User())->load("id = ?", [$id]);
    return $user->toArray();
});
```

**Auto-start sessions.** Every route handler now has `$request->session` available with zero configuration.

```php
Router::get("/dashboard", function ($request) {
    $request->session->set("lastVisit", date("Y-m-d H:i:s"));
    $username = $request->session->get("username");
    return ["user" => $username];
});
```

The session API includes: `get`, `set`, `delete`, `has`, `clear`, `destroy`, `save`, `regenerate`, `flash`, `getFlash`, and `all`.

### v3.9.1 -- Secure by Default (27 March 2026)

POST, PUT, PATCH, and DELETE routes now require authentication by default. CSRF middleware ships built in with session-bound form tokens.

**Breaking change.** If your application has unprotected POST routes, they will return 401 after upgrading.

**Before (v3.8.x):**

```php
// This worked without any auth
Router::post("/comments", function ($request) {
    // Anyone could post
});
```

**After (v3.9.1):**

```php
// Option 1: Add authentication
Router::post("/comments", function ($request) {
    // Requires valid auth token
})->secure();

// Option 2: Explicitly allow public access
Router::post("/comments", function ($request) {
    // Public endpoint
})->allowAnonymous();
```

This release also standardized environment variables: `TINA4_CORS_CREDENTIALS`, `TINA4_RATE_LIMIT`, `TINA4_CSRF`, `TINA4_QUEUE_BACKEND`, and `TINA4_TOKEN_LIMIT`.

### v3.9.2-3 -- NoSQL QueryBuilder and Cookie Fixes (27 March 2026)

- **v3.9.3** -- Fixed `SameSite` cookie handling and session `save()` visibility. Set `SameSite=Lax` as the default
- **v3.9.2** -- Extended QueryBuilder to work with MongoDB. Added WebSocket backplane support

### v3.9.4 -- setcookie Fatal Error Fix (27 March 2026)

The built-in HTTP server called `setcookie()` after headers had already been sent. This caused a fatal error on any route that set a cookie. The fix buffers cookie headers before flushing the response.

---

## v3.8.x -- Hot Reload, Security Headers, Connection Pooling

**Released:** 25-26 March 2026

### v3.8.0 -- Hot Reload and Frond Filters (25 March 2026)

The PHP development server gained hot reload. Save a file and the browser refreshes. The Frond template engine added `base64encode` and `base64decode` filter aliases.

```php
// .env
TINA4_DEBUG=true  // Enables hot reload in dev mode
```

### v3.8.1-3 -- Security and Validation (25 March 2026)

Three patches shipped on the same day:

- **SecurityHeadersMiddleware** -- Adds `X-Frame-Options`, `Strict-Transport-Security`, `Content-Security-Policy`, and `X-Content-Type-Options` to every response
- **Validator class** -- Input validation with error response envelopes
- **Upload size limit** -- Configurable via `TINA4_MAX_UPLOAD_SIZE` (default 10MB)

```php
// .env
TINA4_MAX_UPLOAD_SIZE=20  // 20MB limit
```

### v3.8.7 -- Connection Pooling (26 March 2026)

Database connections now support round-robin pooling. Pass a `pool` parameter to the connection string.

```php
// Pool of 5 connections
$db = new Database("sqlite:///data/app.db?pool=5");
```

---

## v3.7.x -- Template Auto-Serve, Typed Route Params

**Released:** 25 March 2026

### v3.7.0 -- Template Auto-Serve (25 March 2026)

Place an `index.html` or `index.twig` in `src/templates/` and the framework serves it at `/`. No route registration needed. If you register a `GET /` route, your route takes priority. If neither exists, the framework falls back to the default landing page.

This release also made Firebird migrations idempotent. `ALTER TABLE ADD` statements check `RDB$RELATION_FIELDS` before executing. Columns that already exist are skipped and logged.

### v3.7.1-2 -- Typed Route Parameters (25 March 2026)

Route parameters gained type constraints: `{id:int}`, `{price:float}`, `{slug:path}`. The framework validates the type before the handler runs. Mismatched types return a 404.

```php
Router::get("/products/{id:int}", function (int $id) {
    // $id is guaranteed to be an integer
});

Router::get("/files/{path:path}", function (string $path) {
    // $path matches the full remaining URL segment
});
```

Template lookup caching arrived for production mode. In development, the framework checks the filesystem on every request to pick up changes.

---

## v3.6.x -- Reference Cleanup

**Released:** 24 March 2026

### v3.6.0 (24 March 2026)

Fixed outdated API references across the codebase. Corrected `getToken`/`validToken` method names and the `TINA4_LOCALE` environment variable. No new features -- housekeeping only.

---

## v3.5.x -- Bundled Frontend, Swagger, Middleware

**Released:** 24 March 2026

### v3.5.0 (24 March 2026)

The `tina4js.min.js` reactive frontend library (13.6KB) now ships bundled with the framework. No CDN link, no npm install -- the file is included in the package.

- **AutoCrud** routes now include Swagger metadata
- **Swagger generator** parses docblock annotations from route handlers
- **Middleware** standardized around `before*` and `after*` naming with three built-in middleware classes

```php
/**
 * @description Get user by ID
 * @tags Users
 * @param int $id User ID
 * @return User
 */
Router::get("/api/users/{id:int}", function (int $id) {
    return (new User())->load("id = ?", [$id]);
});
```

The Swagger generator picks up the `@description`, `@tags`, `@param`, and `@return` annotations and builds the OpenAPI spec.

---

## v3.4.x -- DatabaseResult, File Uploads, WebSocket Broadcast

**Released:** 24 March 2026

### v3.4.0 (24 March 2026)

The database layer gained a `DatabaseResult` class as a standardized return type for `fetch()`. Every query now returns an object with `data`, `error`, `count`, and a lazy `columnInfo()` method for schema metadata.

**Breaking change.** If your code accessed raw arrays from database queries, you need to use `->data` on the result.

**Before (v3.3.x):**

```php
$rows = $db->fetch("SELECT * FROM users");
foreach ($rows as $row) {
    echo $row["name"];
}
```

**After (v3.4.0):**

```php
$result = $db->fetch("SELECT * FROM users");
foreach ($result->data as $row) {
    echo $row["name"];
}
// Also available: $result->error, $result->count
```

Other changes in this release:

- **File uploads** normalized to a consistent format: `filename`, `type`, `content`, `size`. Added `data_uri` template filter for inline images
- **WebSocket broadcast** scoped to specific paths
- **`Database::getConnection()`** added as an alias for accessing the underlying connection
- **Queue job files** changed extension from `.json` to `.queue-data`
- **Auth method rename** -- `getToken` became the primary method, `createToken` became an alias

---

## v3.3.x -- Queue API, Route Chaining, Dev Toolbar

**Released:** 24 March 2026

### v3.3.0 (24 March 2026)

The queue system arrived with a full lifecycle API. Produce messages, consume them with a generator, and manage job state through `complete()`, `fail()`, and `reject()`.

```php
use Tina4\Queue;

// Produce a job
Queue::produce("emails", ["to" => "alice@example.com", "subject" => "Welcome"]);

// Consume jobs
foreach (Queue::consume("emails") as $job) {
    try {
        sendEmail($job->data);
        $job->complete();
    } catch (\Exception $e) {
        $job->fail($e->getMessage());
    }
}
```

Route handlers became flexible. They accept zero, one, or two parameters with type-hint detection. Chaining modifiers arrived: `.secure()` and `.cache()`.

```php
// Zero params
Router::get("/health", function () {
    return ["status" => "ok"];
});

// One param -- type-hint determines if it's request or response
Router::get("/users", function (\Tina4\Request $request) {
    return $request->query;
});

// Chain modifiers
Router::get("/admin/users", function ($request) {
    return User::query()->get();
})->secure()->cache(300);
```

The `render()` method arrived as an alias for `template()`. The dev admin dashboard made routes clickable -- each one opens in a new tab.

---

## v3.2.x -- Flexible Route Handlers, Strict Mode, Live Reload

**Released:** 23 March 2026

### v3.2.0 (23 March 2026)

Route handlers gained support for zero, one, or two parameters. The framework detects whether your single parameter is a request or response by checking the type hint.

```php
// Single param with Request type-hint
Router::get("/search", function (\Tina4\Request $request) {
    return ["q" => $request->query["q"]];
});
```

The authentication API consolidated. `getToken` and `validToken` are the only token methods - there are no `createToken`/`validateToken` aliases.

```php
$token = \Tina4\Auth::getToken(["userId" => 42, "role" => "admin"]);
$valid = \Tina4\Auth::validToken($token);
```

Other changes: inline `Router::` calls now work in route discovery. The error overlay passes full request details. Windows path separators are normalized after gallery deploy.

### v3.2.1-2 -- Strict Mode and Benchmarks (23 March 2026)

- **Strict mode** -- PHP warnings and notices now throw `ErrorException`. Silent failures become visible failures
- **Stream-select server** gained a 35% throughput improvement
- **Live-reload polling** added for PHP dev mode

---

## v3.1.x -- Drop-In Server Support, Migration Guide

**Released:** 22 March 2026

### v3.1.0 (22 March 2026)

The framework gained drop-in support for production-grade PHP servers. The application exposes an `__invoke()` method compatible with Swoole, RoadRunner, FrankenPHP, and ReactPHP.

```php
// RoadRunner worker
$app = new \Tina4\App();
// $app is callable -- pass it to your server's handler
```

The `toDict()` method was renamed to `toArray()` as the primary name. `toDict()` remains as an alias.

### v3.1.1-2 -- README and CI Fixes (22 March 2026)

- Fixed `composer.json` to remove the `version` field (Packagist recommendation)
- Updated README code examples to match the v3 API
- Added the v2 to v3 migration guide (`MIGRATE.md`)

---

## v3.0.0 -- The Rewrite

**Released:** 22 March 2026

The v3.0.0 release is a ground-up rewrite. Zero Composer dependencies. The HTTP server, template engine, ORM, and database drivers are all native PHP. No Guzzle, no Twig, no Doctrine.

### What Changed

- **Custom HTTP server** built on `stream_select` with WebSocket support -- replaces `php -S`
- **Frond template engine** with pre-compilation and token caching -- replaces Twig
- **Native database drivers** for SQLite, PostgreSQL, MySQL, MSSQL, and Firebird
- **Standardized connection strings** -- `driver://host:port/database`
- **DevAdmin dashboard** with panels for routes, database, queue, mailbox, requests, errors, and connection info
- **`tina4 generate` command** scaffolds models, routes, migrations, and middleware
- **DB query caching** via `TINA4_DB_CACHE=true` for transparent read caching
- **Unified queue** switches between SQLite, RabbitMQ, and Kafka via `.env` with no code change
- **Unified messenger** for email sending, driven by `.env` configuration
- **Interactive gallery** with seven example apps, each with deploy and live-try buttons
- **Dead letter queue** support with `deadLetters()`, `purge()`, and `retryFailed()`

### Breaking Changes from v2

These are the changes that will break existing code. See Chapter 37 for a full migration checklist.

**PHP version.** Requires PHP 8.0 or later.

**Package.** Still `tina4stack/tina4php`, now at `^3.0`, and it is the only package: the v2 split packages (`tina4php-core`, `tina4php-database`, `tina4php-orm`) are gone.

```bash
# v2

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

composer require tina4stack/tina4php

# v3

## v3.10.70 (2026-04-06)

- **New:** SSE (Server-Sent Events) support via `response.stream()` - pass a generator, framework handles chunked transfer encoding, keep-alive, and `text/event-stream` content type
- **New:** Chapter 24 added to documentation: Server-Sent Events
- Feature count: 45 (was 44)
- Full parity across Python, PHP, Ruby, Node.js

composer require tina4stack/tina4php:^3.0
```

**Directory structure.** `Tina4/` moved from `src/Tina4/` to the project root.

**Database connection strings.** Scheme aliases removed.

```php
// v2 -- these aliases no longer work
$db = new \Tina4\DataSQLite3("database.db");
$db = new \Tina4\DataFirebird("localhost:database.fdb");

// v3 -- use standardized connection strings
$db = new \Tina4\Database("sqlite:///database.db");
$db = new \Tina4\Database("firebird://localhost/database.fdb");
```

**Environment variable rename.** `TINA4_AUTOCOMMIT` became `TINA4_AUTOCOMMIT` (no underscore between AUTO and COMMIT).

**Method naming.** All methods follow camelCase.

```php
// v2
$db->start_transaction();

// v3
$db->startTransaction();
```

### Release Candidates (21 March 2026)

Five release candidates shipped before the final v3.0.0 release. They covered the initial rewrite (`rc.1`), Frond pre-compilation with a 2.8x render speedup (`rc.4`), and final test fixes (`rc.5`). The RC period lasted one day. The test suite passed before the final tag.

---

## Upgrade Path Summary

| From | To | Action Required |
|------|----|----------------|
| v2.x | v3.0.0 | Full migration -- see Chapter 37 |
| v3.0-3.3 | v3.4.0 | Update `fetch()` calls to use `->data` on DatabaseResult |
| v3.0-3.8 | v3.9.1 | Add auth to POST/PUT/PATCH/DELETE routes or mark them `->allowAnonymous()` |
| v3.9.x | v3.10.x | No breaking changes -- update and test |

The version numbers move fast. The API stays stable. Pick the latest v3.10.x patch and your application gets every fix listed here without changing a line of code.
