# Owner decisions log (v3 audit)

The running record of DEC-* ratifications. Andre (owner) decides; each entry marks the feature doc's DEC-*
as OWNER-DECIDED. Status: FIX = a security/correctness fix (not a choice, ratified); DECIDED = a genuine
either/or the owner chose. Implementation follows in all four frameworks with real tests (no mocks); this log
is the authoritative "what was decided", the feature docs carry the detail.

## Standing (pre-run)

- Align to Python (standing rule, 2026-12-04) - DECIDED: when the frameworks differ and no ADR or owner
  decision settles the behaviour, the four align to Python. An ADR or an owner decision always comes first;
  this rule only settles what they leave open. Recorded with Batch 6 below.
- Frond compiler (50, CP-DEC-01) - DECIDED 2026-08-11: ALL FOUR languages get a Frond compiler (Ruby + Node
  build one matching Python/PHP; requires a parser/AST stage first). Parity/architecture call.
  BUILD DEFERRED to 3.13.100 as a fast-follow (owner call 2026-08-12) - the decision stands; only the
  .99 build is deferred. 48/49 (lexer/parser positions) still land in .99 as the compiler's foundation.

## Batch 1 - 2026-08-11

### Ratified fixes (vulns/correctness - not choices)

- CSRF secret (37, CSRF-DEC-01) - FIX: remove PHP's public `'tina4-default-secret'` fallback + the `$_ENV`
  mutation; fix Node's generator/validator secret split; make Python/Ruby's fail-closed the reference; port
  the Python SEC-01 regression test to PHP/Node/Ruby. (Highest-priority security fix in the audit.)
- Static asset symlink escape (41, ST-DEC-01) - FIX: adopt PHP's `realpath`+separator confinement as the
  reference (ADR-0050) and port it to Python/Ruby/Node; block dotfiles.
- Request-id injection (43, RID-DEC-02) - FIX: sanitize the inbound `x-request-id` in Python (allow-list
  charset, cap length, strip CR/LF); move request-id storage from `threading.local` to `contextvars`.
- Frond include/extends traversal (53, TAG-DEC-01) - FIX: confine `{% include %}`/`{% extends %}` paths under
  the templates dir (realpath + containment; reject `..`/absolute), all four.
- MongoDB unparseable-WHERE mass-delete (14, MONGO-DEC-01) - FIX: fail-closed - an unparseable/unsupported
  WHERE raises; reject an empty-filter delete/update; add a real-Mongo fixture.

### Decided (genuine either/or)

- Security headers (36, SECHDR-DEC-01) - DECIDED: REGISTER the SecurityHeadersMiddleware in the default chain
  (secure-by-default). Ship a migration note for CSP `default-src 'self'` (breaks inline scripts/CDNs).
  HTTPS-guard HSTS. Rename PHP's class to `SecurityHeadersMiddleware`; add wire tests.
- CSRF wiring (37, CSRF-DEC-02) - DECIDED: `TINA4_CSRF=true` ATTACHES the middleware (env-controllable), so
  the flag is no longer inert. (The secret FIX above is independent and mandatory.)
- CSRF vs auth, orthogonal (37, CSRF-DEC-03, 2026-11-01, SUPERSEDES the csrf-noauth-exempt invariant of
  CSRF-DEC-02) - DECIDED (tina4-python#265): `@noauth` / `->noAuth()` / `.no_auth` NO LONGER skips the CSRF
  check. `@noauth` controls IDENTITY (is a bearer token required); CSRF controls ORIGIN (did our own rendered
  form send this write). They are orthogonal. A public form (contact, sign-up) must be able to be BOTH open to
  anonymous visitors AND protected against cross-site posts, which the old coupling made impossible: a protected
  POST with only `{{ form_token() }}` got 401 (a form token is not an identity, ADR-0079 s1 - UNCHANGED), and
  `@noauth` to open it also turned CSRF off. Now a public form is `@noauth` + `{{ form_token() }}`: it posts
  (no identity required) and stays CSRF-protected (the session-bound form token is validated). A new explicit
  opt-out - `@no_csrf()` / `->noCsrf()` / `.no_csrf` / `export const noCsrf` - skips CSRF for server-to-server
  endpoints (webhooks, callbacks) that carry no browser session, so they do not regress to 403 when
  `TINA4_CSRF=true`. ADR-0079 (a form token is never an identity) is reaffirmed, not reopened: this changes the
  CSRF middleware only, never the auth gate. BREAKING only for an app that relied on `@noauth` disabling CSRF on
  a webhook while `TINA4_CSRF=true` - add `@no_csrf()` to that route. Shipped in all four with matching
  regressions; the `csrf-noauth-exempt` invariant is replaced by `csrf-noauth-still-gated` + `csrf-no-csrf-exempt`.
- Request param model (29, REQ-DEC-01) - DECIDED: keep route params and query SEPARATE (the PHP/Node model) -
  `request.params` is route-only, `request.query` is client-only. Closes the param-pollution surface.
  BREAKING for Python/Ruby apps that read query values via `params` (and Ruby's body-into-params) - needs a
  `Breaking:` changelog entry + migration note. Also add Python's missing `request.user` field.
- Python-only features (40 CE-DEC-01, 43 RID-DEC-01) - DECIDED: BUILD IN ALL FOUR. Port gzip compression + the
  dynamic content-hash ETag (40) and the real request-id (honour inbound, emit response header, log
  correlation) (43) to PHP/Ruby/Node. Parity is the v3 goal.

## Batch 2 - 2026-08-11 (all DECIDED)

- Frond |date convention (52, FILT-DEC-01) - DECIDED: `|date` uses strftime `%`-codes (the cross-language
  standard, Python/Ruby/Node already). PHP switches its `|date` from native `date()` codes to strftime, so a
  `{{ d|date(fmt) }}` arg is portable.
- ORM relationships cascade (21, REL-DEC-01) - DECIDED: relationships are READ-SIDE-ONLY. Referential
  integrity is the migrations/DB's job (consistent with the no-FK Firebird rule). DROP Python's `on_delete=`
  param that silently no-ops (a phantom API - do not ship a param that does nothing).
  Superseded in part 2026-12-11 by ADR-0122: foreign key columns are indexed by default and a field may opt in
  to a real constraint (`constraint=True`, with `on_delete`); read-side-only stays the default.
- AutoCrud invalid-create status (27, CRUD-DEC-01) - DECIDED: return 422 Unprocessable Entity with the FIELD
  errors, consistent across all four (fixes PHP/Ruby's buggy 500 and Python's 400).
- ORM result caching (25, CACHE-DEC-01) - DECIDED (owner overrode the drop-it recommendation): KEEP the
  explicit `Model.cached()` but FIX its invalidation - bust on ALL writes (save AND delete/force_delete/
  restore), tag a cached query by every table it touches, treat `ttl=0` as no-cache (not infinite) - and ADD
  `cached()` to Node for parity (Node has only the adapter auto-cache today).

## Batch 3 - 2026-08-11 (all DECIDED)

- ORM field model (18, FIELD-DEC-01) - DECIDED (owner overrode the Python-master default): reconcile the
  field model BEHAVIOUR-BY-BEHAVIOUR (ADR-0004 best-implementation-prevails), not a single language as master.
  Pick the best per behaviour; do not inherit any one language's quirk wholesale.
- Frond lexer/parser positions (48/49, LEX-DEC-01 + PARSE-DEC-02) - DECIDED: ADD source positions (line/col)
  + an EOF token to Frond tokens in all four, so lexical/parse/runtime errors are POSITIONED. Foundation for
  the owner-decided compiler (50) and real template diagnostics. Ruby+Node also gain a parser/AST stage.
- Error-page rendering (42, ERR-DEC-01 + ERR-DEC-02) - DECIDED: content-NEGOTIATE - a JSON error body for a
  JSON/API request, the HTML `errors/{code}.twig` page for a browser - uniformly across the four (this also
  resolves the 4-way 403 split; Ruby gains a JSON error path).
- Frond extensibility scope (56, EX-DEC-01) - DECIDED: an INSTANCE registration is instance-LOCAL (does not
  write the class registry); class-level `add_filter` is the process-wide one. Clean test isolation.
  Breaking for the rare code relying on the current global leak.

## Batch 4 - 2026-08-11 (owner delegated "pick the best" - ratified with principled defaults)

Ratified fixes: 24 clamp page>=1 + cap max per-page; 40 the 304 preserves ETag/Last-Modified + pin ONE weak
static ETag `W/"<size>-<mtime>"`; 41 honour `TINA4_PUBLIC_DIR` in Ruby+Node + one search-dir order; 28 fix
PHP's `seed_table` backtick quoting (breaks PG/MSSQL/Firebird + the dev-admin seed); 15 fix `migrate:status`
(py+php crash) + make the Node CLI use the real migrator + keep auto-migrate default-ON with
`TINA4_AUTO_MIGRATE=false` prod opt-out; 16 fix the generic next-id TOCTOU (lock/atomic) + the Mongo
no-increment; 22 fix Node's serialize-orphan + de-dup PHP's parallel impl + unify Python's cap; 23 fix PHP's
scope global-registry collision; 26 stop Python re-enforcing write constraints on READ + unify Ruby's two
read paths; 44 repeated field name -> a LIST in all four (no silent drop) + a safe-save helper + a running
per-chunk size counter in PHP/Ruby; 47 make Python run under production ASGI + guard PHP under FPM/Swoole; 45
fix Node's swagger boot-snapshot + add `/__feedback` to the exclusion list; 55 add Ruby's dotted
`obj.method()` call resolution; 58 disable the new Ruby/Node compilers under sandbox; 59/60 bound Python's
unbounded template caches + the fragment cache + compare mtime in prod.

Decided defaults: 47 background surface = a stop-handle + a `count()` in all four; 45 secured swagger ops
document a `401` (Python adds it); 52 `|join` default separator `", "` and `|default` keeps boolean `false`
(both 3-of-4 majority); 54 `even`/`odd` require a real integer (no PHP int-cast); 55 add `range()` as a global
in py/ruby/node + register the camelCase `formToken` alias everywhere; 57 `|tojson` uses the `\u`-escape model
everywhere + escaped charset `& < > " '` identical; 58 a denied filter RAISES (not PHP's silent pass-through);
59 template cache bound 256 insertion-order everywhere; 60 fragment cache within-instance-only but bounded +
keys namespaced (no network backend for now); 32 converge slash-normalization on PHP's grammar; 28 remove the
inert `seed_table(seed=)` param (same principle as the no-op `on_delete`); 22 imperative relationships are a
per-language idiom (do NOT force Ruby to add a distinct API - Ruby's is the declarative method invoked at
runtime).

## Batch 5 - 2026-08-11 (DB/ORM providers + dev-tooling/security - the last open findings)

### Decided (genuine either/or - owner)

- ODBC provider (13, ODBC-DEC-01) - DECIDED: ODBC is FIRST-CLASS. Provision a real ODBC source in CI
  (unixODBC + a SQLite/PostgreSQL ODBC driver) and run the shared write-path fixture through it - NOT
  "mark it experimental". This converts every latent ODBC finding into a caught bug. ODBC-DEC-02 (PK
  catalog query, remove Python `@@IDENTITY`/ignored-credentials, add the Node string-WHERE branch +
  owns-guard, fail-loud fetch) rides the fixture as fixes.
- Dev server bind (127, DEVADMIN-DEC-02) - DECIDED: BIND THE DEV SERVER TO LOCALHOST BY DEFAULT (not
  `0.0.0.0`), reusing the MCP loopback check for the REST surface. Defense-in-depth so a debug-on box is
  not a network-exposed RCE. The rest of the dev-admin package is ratified as fixes (below).
- HTTP client User-Agent (130, VERSION-DEC-03) - DECIDED: ADD a `Tina4/<version>` User-Agent to the
  outbound HTTP client in all four (outbound version visibility). VERSION-DEC-01 (single-resolver
  convergence in PHP + Node) and VERSION-DEC-02 (cross-source drift test) ride as fixes.
- Inline testing (132, INLINE-DEC-01) - DECIDED: wire ONE inline-testing surface per framework (the
  decorator/`@tests` model) so `tina4 test` actually discovers and runs the advertised tests with a
  real exit code, and fix the CLAUDE.md/docstring claims to match. INLINE-DEC-02 rides: resolve the
  assertion name collision, REMOVE PHP's `eval`/blanket `require_once` (arbitrary code execution), and
  de-couple the global registry in tests.

### Ratified fixes (vulns/correctness - not choices; principled defaults, ADR-0004 best-impl-prevails)

- Dev-admin security package (127, DEVADMIN-DEC-01/03/04/05/06) - FIX: fail-closed same-origin gate on
  the mutation surface (closes drive-by RCE); dotfile/secret denylist on the file endpoints (stop
  serving `.env`); escape the toolbar path in Python + Node (XSS); MERGE both the MCP-02 gate and these
  dev-admin fixes into v3 (the shipping branch currently exposes an ungated `mcp/call`); add
  real-dispatch conformance tests (no mocked req/resp).
- SQL translator (7, SQLTRANS-DEC-01/02/03) - FIX: literal-safe concat + bool/ilike rewrite
  (full-statement regressions); resolve the Ruby unwiring + remove the dead/duplicated code; BIGINT
  autoincrement + document the UPSERT/date-time omission.
- PostgreSQL as write-path oracle (9, PG-DEC-01) - FIX: make the adapter-contract test assert BEHAVIOUR
  with PostgreSQL as the model, all four.
- MySQL (10, MYSQL-DEC-01/02) - FIX: real-PK RETURNING emulation (not hardcoded `id`) with a non-`id`-PK
  regression; parameterize the DESCRIBE introspection; de-duplicate the batch-id math.
- MSSQL (11, MSSQL-DEC-01/02) - FIX: safe parameter handling (Ruby unknown-type bareword, Node
  Buffer->VarBinary); real-PK RETURNING; one pagination strategy.
- Firebird (12, FB-DEC-01/02/03) - FIX: replace the Ruby no-mock VIOLATION with a real reconnect test
  (non-negotiable per the project rule); generator last-id + real affected-count in Ruby/Node; verify
  blob + SRP-login handling; fix the CI-gate/CLAUDE.md claim; document the case trap.
- ORM base (17, ORM17-DEC-01) - FIX + MAINTAINABILITY: remove the vestigial state (Node `_exists`, PHP
  `tableFilter`, dead locals) - a less-code cleanup.
- ORM fields (18, FIELD-DEC-02) - FIX (the field MODEL itself is Batch 3, FIELD-DEC-01): convert the
  Python engine-DDL test to real engines; Ruby decimal precision; PHP datetime heuristic; Ruby FK name;
  PHP callable defaults.
- Input validation (19, VALID-DEC-01/02) - FIX: replace Python's placeholder validator tests with real
  ones; close Ruby's null-only ORM validation + Node's AutoCrud PUT validation gaps; unify the message
  vocabulary.
- Soft delete (20, SOFTDEL-DEC-01/02) - FIX: correct the force-delete record (it was PHP-only - a doc
  fix, no code change) + add PHP restore/with_trashed tests; make `create_table()` inject `is_deleted`
  for soft-delete models.
- Instance loading (26, LOAD-DEC-02) - FIX (LOAD-DEC-01 is Batch 4): pin the scalar read-coercion
  contract (JSON-only today) and make Node's read path consistent.
- Default landing page (46, LAND-DEC-01/02) - DECIDED dev-only (RATIFY - the code already suppresses in
  prod, which prevents an info-leak) + MAINTAINABILITY: unify the suppression conditions (remove Ruby's
  dead branch).
- Debug overlay (126, OVERLAY-DEC-01/02/03/04) - FIX + MAINTAINABILITY: DELETE the dead
  `render_production_error` in all four + its misleading docstring (a real production-no-leak test on
  the WIRED path replaces the unit test that only exercised a dead sibling); redact
  Authorization/Cookie/Set-Cookie in the dev overlay; guard the overlay render + cap the frame count;
  unify the debug gate.
- Dual test port (128, DUALPORT-DEC-01/02) - FIX: port Node's real dual-port test to Python/PHP/Ruby;
  single-source Ruby's base-port resolution; align PHP's constructor default.
- Port takeover (129, TAKEOVER-DEC-01/02/03) - FIX: add a Tina4-identity check before killing (PID file
  or `/__dev` probe) so it never kills a foreign process; bring the runtime path up to the CLI path's
  guards; add an opt-out (`TINA4_NO_TAKEOVER`/`--no-kill`) and gate takeover to dev.
- Test client (131, TC-DEC-01/02) - FIX: route Node's TestClient through the real dispatch pipeline
  (session stage + gate/middleware order); preserve duplicate headers on `TestResponse`, all four.
- Carbonah benchmarks (133, CARBON-DEC-01/02) - FIX: make `CARBONAH.md` a GENERATED artifact (from the
  benchmark JSONs + real suite counts + SCI); align the workload set across the four harnesses + add a
  workload-parity check.

## Status - DECISIONS COMPLETE

ALL v3 audit owner-decisions are ratified 2026-08-11 (Batches 1-5 + the standing compiler decision).
Every DEC-* across the 133 in-scope feature docs is OWNER-DECIDED. About 53 features carry at least one
ratified fix; the remaining features in 1-133 are already green and must STAY green.

**IMPLEMENTATION - 3.13.99 (owner target; re-numbered from 3.13.98 on 2026-08-11 - the skills release
took the .98 slot). Execution model REVISED by the owner 2026-08-11 - read this before any code:**

1. NO BASELINE RUN. The owner is explicit: "No baseline run" and "I am not comfortable with a base line
   run on python - everytime we do this we lose parity." We do NOT run the full suites up front to chase
   a green. Each feature is validated by ITS OWN real tests + the shared fixture, green in all four, on
   the lab.
2. ONE FEATURE FULLY COMPLETED BEFORE THE NEXT. "I want each feature to be fully completed before the
   next is tackled." A feature is done only when it is implemented in ALL FOUR frameworks, with real
   (no-mock) tests + the shared conformance fixture, and lab-validated GREEN in all four. Then commit,
   then the next feature. No batching across features, no parallel features - this is what protects
   parity (all four move together, one feature at a time).
3. GREEN FOR DEV, 1-133. The dev-release gate is: every feature in 1-133 is green. The ~53 with a
   ratified fix get implemented; the rest stay green (a feature's fix must never regress another).
4. MAINTAINABILITY LENS (owner: "optimize and make the code more maintainable"). Maintainability = LESS
   code. Each feature's definition-of-done also REMOVES the dead/duplicated code its finding names (7
   Ruby unwiring, 17 vestigial state, 22 PHP parallel impl, 28 inert param, 21 no-op on_delete, 46 Ruby
   dead branch, 126 dead `render_production_error`), prefers deleting to adding, and adds ZERO new
   runtime dependencies (the reuse ladder). A larger cross-cutting simplification becomes its own
   tracked item in the tracker - never a silent detour.

PER-FEATURE GATE (owner): implement in all four -> run the shared fixture + the feature's tests ON THE
.99 LAB BOX (real services, no mocks) -> a real GREEN in all four is the gate to commit + advance. Never
self-report green, never advance on a red. Branch discipline: feature/release3.13.99 -> v3 -> tag.
Per [[feedback_parity]], [[feedback_no_mock_testing]], [[feedback_conformance_testing]],
[[feedback_run_tests_on_99]], [[feedback_independent_verification]],
[[feedback_no_parallel_workers_one_tree]], [[feedback_maintainability_means_less_code]].
Tracker: `IMPLEMENTATION-3.13.99.md`.

## Batch 6 - 2026-12-04 (3.13.170, all DECIDED by owner)

Standing rule: when the frameworks differ and no ADR or owner decision settles it, align to Python.

- API key as Bearer (64, AK-01) - DECIDED option (b), align to Python: `TINA4_API_KEY` sent as
  `Authorization: Bearer` opens secured routes in all four, with no user attached. Role and permission
  guards refuse it (403); CSRF does not apply to it. Resolves ADR-0021's open API-key item. ADR-0115;
  `auth_token_contract.json` `auth-api-key-opens-secured-routes`, `csrf_contract.json` `csrf-api-key-exempt`.
  Consequence recorded there: a key set only for the MCP fallback (ADR-0082 s4) now opens secured routes.
- A presented credential that fails (64) - DECIDED: a 401 in all four, with one carve-out: a token in the
  body `formToken` slot that fails verification does not end the search (ADR-0079 s1.3). A failed Bearer
  next to a live SSO session is a 401. `FreshToken` hands back the same token and no longer re-signs it with
  a new lifetime. ADR-0116, extending ADR-0079.
- Token lifetime 0 (64, EX-01) - DECIDED option (b): a lifetime of 0 or less means the configured default;
  a negative value also logs a warning. No token is minted without `exp`. Deployments that minted tokens
  with a lifetime of 0 or less change `TINA4_SECRET` to retire them. ADR-0117.
- Lifetime setting order (64, EN-01) - DECIDED, align to Python: `TINA4_TOKEN_EXPIRES_IN`, then
  `TINA4_TOKEN_LIMIT`, then 60 minutes; a value that is not a positive whole number gives 60 and a warning.
  ADR-0117, which also amends the ADR-0079 s5.3 wording.
- Expired cookie when another request ended the session (65) - DECIDED: conform to ADR-0087 and Python. An
  expired cookie goes out only on an explicit `destroy()`; nothing goes out when `save()` finds the session
  already ended. Recorded in the ADR-0087 consequences note (2026-12-04), which also records that the cookie
  is re-sent for a stored session, the later save wins across processes, and saves take turns in one process.
- `TINA4_SESSION_TTL` values (65) - DECIDED: a negative, text or decimal value warns once and uses 3600, in
  all four. `TINA4_SESSION_TTL=0` still means never expires, and its cookie carries no Max-Age. ADR-0027
  addendum (2026-12-04).
- PHP native session strict mode (65) - DECIDED: PHP's own default is `session.use_strict_mode=0`; the
  framework sets strict mode itself for the native session. ADR-0021 s6 unchanged. ADR-0021 correction note
  (2026-12-04).
- SSO ID token (136) - DECIDED: `iat` is required (no more than the clock skew in the future) in both modes;
  introspection mode checks the ID token's `iss`, `aud`/`azp`, `exp`, `iat`, `sub` and `nonce` and leaves the
  signature to TLS (OIDC Core 3.1.3.7); an introspection answer without `sub` takes the ID token's `sub`, and
  UserInfo must match it. JWKS verification stays the `TINA4_SSO_VERIFY=jwks` choice. ADR-0114 amendment
  (2026-12-04); `sso_jwks_contract.json`.
- Route limiter and the auth gate (35) - DECIDED: align to Python and the `dispatch_contract.json`
  middleware-order fixture. Failed sign-ins are counted by the global limiter, which runs before routing in
  all four; the docs point to the global limiter for slowing down repeated sign-in attempts.

## Batch 7 - 2026-12-05 (3.13.170, decided by maintainer (main session) under the owner's "get it all done"; owner may override)

- SSO setting ceilings (136) - `TINA4_SSO_CLOCK_SKEW` at most 300 and `TINA4_SSO_JWKS_MAX_AGE` at most 86400,
  ASCII digits only; anything else fails configuration naming the variable. ADR-0114 addendum (2026-12-05);
  `sso_jwks_contract.json` `sso-settings-have-ceilings` (owed).
- SSO with the provider down (136) - boot fails only on local misconfiguration or a wrong discovery document;
  an unreachable provider gets one warning and the app serves; the SSO routes fetch discovery lazily and answer
  503 `SSO_PROVIDER_UNAVAILABLE`, retrying at most once per 60 s; ordinary routes never contact the provider;
  PHP under a web server keeps a file cache with a time limit, served stale on error. ADR-0114 addendum
  (2026-12-05); `sso_contract.json` `provider-outage-does-not-stop-the-app` (owed).
- Mongo session store (65) - the built-in clients check `ok` and fail loudly; with credentials the official
  driver is required and its absence is an error naming the package; no hand-rolled SCRAM. ADR-0118.
- Anonymous form pages (37, 65) - for 3.13.170 they keep storing a session, documented; the signed-CSRF-cookie
  design (Django model) is ADR-0119, accepted 2026-12-08 for the next 3.13 release.
- Passwords, JSON bodies, time claims (64) - the stored iteration count is ASCII digits, 1 to 5,000,000,
  enforced in hash and check; a JSON body holding a lone surrogate is malformed; token time claims compare as
  numbers with no integer wrap, and a non-finite value is a 401. ADR-0079 note (2026-12-05).

## 2026-12-05 - Demos leave the frameworks (ADR-0120)

- Demos (gallery) - DECIDED 2026-12-05: "demos should maybe be removed out of the repos and put in
  their own repo with a readme.md under demos with instructions to download", then "Just one with
  subfolders for each framework". Principle, in the owner's terms: Tina4 frameworks do not ship demo
  code; demo code inside a framework package can end up deployed in applications and can be a
  detriment to security. Target 3.13.171: the four frameworks drop the bundled gallery, its
  dev-admin list/deploy, the landing-page cards and deploy script, and PHP `Router::galleryRoutes()`
  with its gate and Swagger special cases. Each framework gets `demos/README.md`; the dashboard and
  landing page show links only. The demos live in tina4stack/tina4-demos (`python/`, `php/`, `ruby/`,
  `nodejs/`). CLI: no new command, README instructions only.
- Demo key (auth demo) - DECIDED 2026-12-05, option 2: the Auth demo signs with its own fixed key
  `tina4-gallery-demo-key-not-a-secret` (HS256, with an expiry), never TINA4_SECRET; its tokens open no
  application route. No demo route is open unless the demo needs it, and then only in debug, said in
  its README.
- Release consistency - DECIDED 2026-12-05: "When a new version is released the demos need to be
  checked for consistency." The tina4-demos `Demos` workflow runs with the released version after the
  registries confirm it, and must be green before the release is announced (Releasing page).

## Batch 8 - 2026-12-05 (3.13.171, decided by the owner)

- Response cache and credentials (72, 80) - option (a): a cached response to a request that carried
  credentials (a Bearer token, the API key, a session cookie whose session holds a signed-in identity)
  is only ever served to that same credential. Such entries are keyed by a SHA-256 hash of the
  credential, never the raw value, so other callers, anonymous ones included, miss them. Responses to
  anonymous requests keep the current rules. ADR-0020 rule 1 amendment (2026-12-05);
  `cache_contract.json` `response-cache-entry-for-credentials-is-served-to-those-credentials-only`.
- AutoCrud read protection (27) - option (a): an opt-in `secure_reads` (Python, Ruby) / `secureReads`
  (PHP, Node) on the AutoCrud `register`/`discover` API. When true, the list and get-by-id routes
  require a token, as `secure` routes do, and route lists and Swagger report that. The default stays
  false, with no behaviour change. ADR-0094 decision 7 amendment (2026-12-05);
  `autocrud_contract.json` `autocrud-secure-reads-is-opt-in`.

## 2026-12-17 - Logger caller-depth override, point 02 (3.13.171, decided by the owner)

- Logger caller depth (2, point 02) - DECIDED: approved. Every logger event method takes a
  caller-depth override, `levels_back` (Python/Ruby keyword, PHP named argument `levelsBack`, Node
  third positional `levelsBack`), so a logging wrapper can have the `function` stamp name its own
  caller. The default of 0 is unchanged; the value is an integer, a negative one counts as 0, a
  depth past the top of the stack omits the function, and any non-integer raises the logger
  argument error (Decision 25). Additive; supersedes no decision. Started by Schalk
  (py#426, php#488, rb#253, node#296, docs#263) and finished for 3.13.171;
  `logger_contract.json` `logger-caller-depth`, LOG-K01 to LOG-K09; feature 002, "Caller-depth
  override". Earlier text cited this as "approved 2026-12-07"; this entry is the record.
