# Tina4 Decision Log (ADRs)

The durable record of architecture/API decisions across all four frameworks: WHAT we
decided, WHEN, and (the part that gets lost over months) WHY, and which alternatives we
rejected at the time. Search this before changing a contract. You may not silently
re-decide a logged decision: supersede its ADR explicitly (new entry, mark the old
`Superseded by ADR-NNNN`).

Conventions:
- **One FILE per decision**: `plan/v3/decisions/ADR-NNNN.md`. This file is the INDEX.
  The number is the filename, so two parallel branches can never collide on one line -
  the failure that produced a four-way conflict on 2026-08-01 (see ADR-0019..0022).
- ID `ADR-NNNN` (zero-padded, monotonic). Claim the number AND create the file up front.
- Anchor it in the code: a `tina4: ADR-NNNN` comment at the decision site, and the
  lock-in/regression test names the ADR ID. That makes "why is this a bool?" one grep.
- Status: Proposed | Accepted | Prototype-gated | Superseded | Rejected.

---

## Index

| ID | Decision | Status |
| --- | --- | --- |
| ADR-0001 | [Introduce an ahead-of-time "compile" layer across all four frameworks](decisions/ADR-0001.md) | Prototype-gated |
| ADR-0002 | [Metrics engine moves into the tina4 Rust CLI (language-agnostic)](decisions/ADR-0002.md) | Prototype-gated |
| ADR-0003 | [Program order: template compile + Frond parity first, THEN the maintainability sweep, THEN the rest of the compile layer](decisions/ADR-0003.md) | Accepted |
| ADR-0004 | [Best implementation prevails: parity flows BOTH ways, and audits rank quality](decisions/ADR-0004.md) | Accepted |
| ADR-0005 | [Frond tracks Twig and Jinja2, not Blade: fragment/push/stack/switch are dropped](decisions/ADR-0005.md) | Accepted |
| ADR-0006 | [We own only OUR Dockerfiles; competitor images are official/community, cited](decisions/ADR-0006.md) | Accepted |
| ADR-0007 | [Base images stay on official runtime images; we do not compile a runtime to shrink one](decisions/ADR-0007.md) | Accepted |
| ADR-0008 | [A property name is a column name: no framework rewrites it silently](decisions/ADR-0008.md) | Accepted |
| ADR-0009 | [One folder per feature, in all four frameworks, so a feature can be deleted](decisions/ADR-0009.md) | Accepted |
| ADR-0010 | [Routes beat files - static assets resolve AFTER route matching](decisions/ADR-0010.md) | Accepted |
| ADR-0011 | [HEAD keeps its per-runtime mechanism - outcome parity, not mechanism parity](decisions/ADR-0011.md) | Accepted |
| ADR-0012 | [Settle a contract against real-world frameworks, not internal precedent](decisions/ADR-0012.md) | Accepted |
| ADR-0013 | [A CORS preflight carries Allow (RFC 9110 s9.3.7 conformance)](decisions/ADR-0013.md) | Accepted |
| ADR-0014 | [A middleware's return value is the contract; response state is a legacy path](decisions/ADR-0014.md) (result-table clause superseded by ADR-0045) | Accepted |
| ADR-0015 | [Route precedence - does a specific route beat a catch-all?](decisions/ADR-0015.md) | Accepted |
| ADR-0016 | [Liveness is process-only; readiness is a separate endpoint](decisions/ADR-0016.md) (clauses superseded by ADR-0046; the body's `version` key superseded by ADR-0078) | Accepted |
| ADR-0017 | [Graceful shutdown - drain in-flight requests, bounded, exit 0](decisions/ADR-0017.md) (clauses superseded by ADR-0047) | Accepted |
| ADR-0018 | [CORS denies by default, and never pairs the wildcard with credentials](decisions/ADR-0018.md) (enforcement clauses superseded by ADR-0048) | Accepted |
| ADR-0019 | [The rate limiter keys on the socket peer, and middleware never opens a gate](decisions/ADR-0019.md) (clauses superseded by ADR-0049 and ADR-0050) | Accepted |
| ADR-0020 | [The shared response cache obeys RFC 9111 on Authorization and Vary](decisions/ADR-0020.md) (rule 1 amended 2026-12-05, owner decision: a stored response to a request with credentials is keyed by a SHA-256 hash of them and served to those credentials only; anonymous responses unchanged; fixture `cache_contract.json`) | Accepted |
| ADR-0021 | [A session id is opaque, and an unverified credential is not an auth result](decisions/ADR-0021.md) (correction note 2026-12-04: PHP's own default is `session.use_strict_mode=0`, and the framework sets strict mode itself for the native session; decision 6 unchanged; the API-key item it left open is decided by ADR-0115) | Accepted |
| ADR-0022 | [The queue promises at-least-once, and each backend keeps that promise the way its protocol allows](decisions/ADR-0022.md) | Accepted |
| ADR-0023 | [The queue ack surface is job-centric, and a dead letter is a QUEUE](decisions/ADR-0023.md) | Accepted |
| ADR-0024 | [The swap must work - a provider is an env var, never a code change](decisions/ADR-0024.md) (amended 2026-12-17: a swallowed Redis/Valkey cache error is logged, once per operation per 60 seconds; fixture `cache_contract.json`) | Accepted |
| ADR-0025 | [The DocStore fallback imitates the driver - it is never the driver's job to imitate us](decisions/ADR-0025.md) | Accepted |
| ADR-0026 | [The document store is named for the CATEGORY, never for one of its backends](decisions/ADR-0026.md) | Accepted |
| ADR-0027 | [A session write() ttl of zero means use the configured default, not never expires](decisions/ADR-0027.md) (addendum 2026-12-04: `TINA4_SESSION_TTL=0` still never expires and its cookie carries no Max-Age; a negative, text or decimal value warns once and uses 3600) | Accepted |
| ADR-0028 | [The database session backend follows the configured connection on every engine](decisions/ADR-0028.md) | Accepted |
| ADR-0030 | [A query-cache key names the DATABASE it came from](decisions/ADR-0030.md) | Accepted |
| ADR-0031 | [memcached invalidates by NAMESPACE GENERATION, and redis clears by SCAN](decisions/ADR-0031.md) | Accepted |
| ADR-0032 | [sweep() returns entries EVICTED, and a server-expiring provider honestly returns 0](decisions/ADR-0032.md) | Accepted |
| ADR-0033 | [A missing DocStore driver raises - it never falls back to the local file](decisions/ADR-0033.md) | Accepted |
| ADR-0034 | [A test never asserts on a server-global metric](decisions/ADR-0034.md) | Accepted |
| ADR-0035 | [Tina4 supplies the uniform spelling on both providers; it does not delete it](decisions/ADR-0035.md) | Accepted |
| ADR-0036 | [find() is deferred, and there is one sort contract](decisions/ADR-0036.md) | Accepted |
| ADR-0037 | [The no-skip gate is a deny-list, not a two-axis allow-list](decisions/ADR-0037.md) | Superseded by ADR-0069 |
| ADR-0038 | [One canonical TINA4_TEST_* set, enforced by a gate](decisions/ADR-0038.md) | Accepted |
| ADR-0039 | [Defend, report, then replace. Never fork a dependency.](decisions/ADR-0039.md) | Accepted |
| ADR-0040 | [Ruby's file queue adopts the canonical store layout](decisions/ADR-0040.md) | Accepted |
| ADR-0041 | [An explicit argument always beats the environment](decisions/ADR-0041.md) | Accepted |
| ADR-0042 | [The messenger uid is the IMAP UID, never a sequence number](decisions/ADR-0042.md) | Accepted |
| ADR-0043 | [The paginate envelope is seven snake_case keys, derived from the query](decisions/ADR-0043.md) | Accepted |
| ADR-0044 | [Batch and first-row execution are adapter primitives](decisions/ADR-0044.md) | Accepted |
| ADR-0045 | [Middleware before/after hooks use phase-specific result tables](decisions/ADR-0045.md) (supersedes ADR-0014 clause) | Accepted |
| ADR-0046 | [Health owns a system-route tier, monotonic uptime and readiness](decisions/ADR-0046.md) (supersedes ADR-0016 clauses) | Accepted |
| ADR-0047 | [Graceful shutdown: six-state machine, bounded drain + cleanup reserve](decisions/ADR-0047.md) (supersedes ADR-0017 clauses) | Accepted |
| ADR-0048 | [CORS wildcard-credentials fails startup; per-origin warnings bounded](decisions/ADR-0048.md) (supersedes ADR-0018 clauses) | Accepted |
| ADR-0049 | [Rate limiting opt-in (amended 2026-12-08), token bucket, canonical-IP keyed](decisions/ADR-0049.md) (supersedes ADR-0019 clauses) | Accepted |
| ADR-0050 | [One buffered response, strict recursive JSON, explicit representation types](decisions/ADR-0050.md) (supersedes ADR-0019 clauses; amended 2026-12-08) | Accepted |
| ADR-0051 | [Systemic ORM row-cap: unbounded reads, pagination the only limiter](decisions/ADR-0051.md) (net-new; consolidates Features 5/21/22/23/24 row-cap clauses) | Rejected (cap of 100 stands) |
| ADR-0052 | [Frond extension registration scope follows the call target](decisions/ADR-0052.md) (resolves Feature 56 EX-DEC-01) | Accepted |
| ADR-0053 | [One zero-dependency app-facing AI client contract](decisions/ADR-0053.md) (resolves Feature 135) | Accepted |
| ADR-0054 | [Frameworks consume metrics; the native CLI owns metrics](decisions/ADR-0054.md) (completes ADR-0002) | Accepted |
| ADR-0055 | [Metrics measures production code and reports evidence honestly](decisions/ADR-0055.md) (resolves Feature 121) | Accepted |
| ADR-0056 | [Configuration-first OIDC hands identity into Tina4 sessions](decisions/ADR-0056.md) (introduces Feature 136) | Accepted |
| ADR-0057 | [PostGIS-first Point contract with GeoJSON output](decisions/ADR-0057.md) (introduces Feature 137) | Accepted |
| ADR-0058 | [RBAC is one claim-first role/permission guard in every framework](decisions/ADR-0058.md) (introduces Feature 138) | Accepted |
| ADR-0059 | [Graph databases are one URL-selected data layer, shaped exactly like Database](decisions/ADR-0059.md) (introduces Feature 139) | Accepted |
| ADR-0060 | [Streaming events, multimodal input, and reusable Api.stream primitives](decisions/ADR-0060.md) (introduces Feature 140) | Accepted |
| ADR-0061 | [The tool loop closes: tools sent, tool_result returned](decisions/ADR-0061.md) (introduces Feature 141) | Accepted |
| ADR-0062 | [Agent-experience contract: import-hint fallback and generate-resolution transparency](decisions/ADR-0062.md) (agent experience) | Accepted |
| ADR-0063 | [Scaffolding envelope v1.1: edit-hints, next-steps and surfaced test_paths](decisions/ADR-0063.md) (scaffolding) | Accepted |
| ADR-0064 | [ORM read queries return a uniform ModelCollection carrying the total](decisions/ADR-0064.md) (ORM reads; fixture `ormcollection_contract.json`, proven all four 3.13.171) | Accepted |
| ADR-0065 | [Database statement semantics: what a write is, fetch and execute of it, which ? is a placeholder](decisions/ADR-0065.md) (tina4-python #133, #138; fixture `statement_semantics_contract.json`) | Accepted |
| ADR-0066 | [Security headers on every response and entry point; CORS same-origin clarification](decisions/ADR-0066.md) (clarifies ADR-0048; tina4-python #134-#137, #139; fixtures `securityheaders_contract.json`, `cors_contract.json`) | Accepted |
| ADR-0067 | [Database drivers and optional servers are application dependencies, never framework runtime dependencies](decisions/ADR-0067.md) (Node optional peers, Ruby sqlite3 in the scaffold Gemfile, Puma opt-in) | Accepted |
| ADR-0068 | [Response headers refuse CR, LF and NUL; built-in servers enforce the upload cap before reading the body](decisions/ADR-0068.md) (Features 30 / 44; fixture `http_hardening_contract.json`) | Accepted |
| ADR-0069 | [Identifiers that reach SQL come from the model, never the request](decisions/ADR-0069.md) (AutoCrud filter/sort/ids/write bodies, ORM find()/save(), DB write helpers, DocStore field paths, test gate) | Accepted |
| ADR-0070 | [A framework opens a browser only in development, never when TINA4_NO_BROWSER is truthy (true/1/yes/on), never when --no-browser is passed, never under CI](decisions/ADR-0070.md) (fixture `browser_open_contract.json`) | Accepted |
| ADR-0071 | [Mail encryption means what it says: `ssl` is TLS on any port, STARTTLS is required, certificates are verified](decisions/ADR-0071.md) | Accepted |
| ADR-0072 | [A Content-Type set with header() is the one Content-Type; settings are read when they are used](decisions/ADR-0072.md) (tina4-python#143, #144) | Accepted |
| ADR-0073 | [Every change follows the ISO/IEC 18974 and ISO/IEC 5230 controls](decisions/ADR-0073.md) | Accepted |
| ADR-0074 | [Every database connection is lent to one borrower at a time, with an async twin for every call](decisions/ADR-0074.md) (fixture `pool_isolation_contract.json`; bounded exclusive ConnectionPool, DatabasePoolExhausted naming TINA4_DB_POOL, transaction affinity via ContextVar, SQLite BEGIN IMMEDIATE, `*_async` twins, fetch-once; default pool 10 is a behavioural change from the old shared connection) | Accepted |
| ADR-0075 | [Tina4 moves to MPL-2.0 with a Code Infinity commercial licence](decisions/ADR-0075.md) (legal review and contributor consent confirmed for this release) | Accepted |
| ADR-0077 | [Frond escapes by default; trusted output is a SafeString type only](decisions/ADR-0077.md) | Accepted |
| ADR-0078 | [Every development-surface request passes one gate, and /health discloses the version only in debug](decisions/ADR-0078.md) (dev-surface hardening, 3.13.139; written down 2026-11-30 from the four implementing commits; one Host/same-origin/loopback-peer gate for every /__dev request, MCP and /__dev_reload, loopback bind restated from DEVADMIN-DEC-02, TINA4_API_KEY no longer unlocks /__dev, resolve-then-deny paths, real table names, no dot segments in template routes; health clause re-affirmed 2026-11-30 and supersedes ADR-0016's `version` key and ADR-0082 s6; gate clauses refined by ADR-0082 s3-s5 and ADR-0096; fixture `health_contract.json` `body-keys-by-mode`; the PHP gallery item superseded by ADR-0120) | Accepted |
| ADR-0079 | [Auth-token rules: token purpose, secret strength, explicit debug, peer identity](decisions/ADR-0079.md) (`auth_token_contract.json`; s1.3/s1.4 extended by ADR-0116; s5.3 wording amended by ADR-0117; note 2026-12-05 (maintainer, owner may override): iteration count ASCII digits 1..5,000,000, a lone surrogate makes a JSON body malformed, time claims compare as numbers and a non-finite value is a 401) | Accepted |
| ADR-0080 | [The release is signed only over CI-verified bytes, and every install path verifies the published checksum](decisions/ADR-0080.md) (tina4 CLI signing pipeline, installers, `tina4 update`) | Accepted |
| ADR-0081 | [Package/registry publishing runs only from a protected `release` environment, with per-job least privilege](decisions/ADR-0081.md) (all publish workflows) | Accepted |
| ADR-0082 | [Credentials and development endpoints retain explicit trust boundaries](decisions/ADR-0082.md) (s6, the /health version, superseded by ADR-0078) | Accepted; implementation verification pending |
| ADR-0083 | [The built-in GraphQL route is CSRF-safe and its fan-out is bounded](decisions/ADR-0083.md) (Sept 2026 audit F2/F4; fixture `graphql_transport_contract.json`; `TINA4_GRAPHQL_MAX_NODES`; all four frameworks) | Accepted |
| ADR-0084 | [Outbound HTTP refuses private/internal addresses by default (SSRF guard for the Api client and Web Push)](decisions/ADR-0084.md) (Feature F7; fixture `ssrf_guard_contract.json`; `TINA4_ALLOW_PRIVATE_REQUESTS`) | Accepted |
| ADR-0085 | [A bare zero-argument callable global is invoked and its return value is used](decisions/ADR-0085.md) (aligns Python/PHP/Ruby to Node under ADR-0004; fixture `frond_globals_contract.json`; tina4-documentation#90) | Accepted |
| ADR-0086 | [One SQLite database-path resolver across the four frameworks](decisions/ADR-0086.md) (fixture `sqlite_path_contract.json`; mode 0775 everywhere, drive-letter recognised on every OS, an escaping relative path is refused not silently created) | Accepted |
| ADR-0087 | [A session's expiry slides on activity - a request that touched a stored session re-writes it to move the deadline forward](decisions/ADR-0087.md) (session concurrent-save fix; `fix/session-save-keeps-a-concurrent-logout`; all four frameworks; references ADR-0027; consequences note 2026-12-04: the cookie is re-sent with every response for a stored session, the later save wins across processes, saves take turns in one process) | Accepted |
| ADR-0088 | [The framework's own inline styles and scripts run under the strict default CSP via a per-response nonce](decisions/ADR-0088.md) (fixes a fresh project rendering unstyled; csp_nonce(); fixtures securityheaders_contract.json / http_hardening_contract.json; all four frameworks; Python reference #190) | Accepted |
| ADR-0089 | [tina4-go serve/DevReload is watch -> go build -> bounce the child, not in-process re-import](decisions/ADR-0089.md) (Go-port scoping; the biggest compiled-vs-interpreted fork; `plan/go/ARCHITECTURE.md`) | Accepted |
| ADR-0090 | [tina4-go ORM - the wire contract ports unchanged, the field API is a fresh idiomatic design](decisions/ADR-0090.md) (Go-port scoping; struct tags + reflection/generics; ADR-0008/0043/0064/0067) | Accepted |
| ADR-0091 | [tina4-go templating - port Frond, do not wrap html/template](decisions/ADR-0091.md) (Go-port scoping; the template output + filter contract must match; ADR-0005) | Accepted |
| ADR-0092 | [tina4-go CLI support - `tina4 init go` scaffold and a tree-sitter-go grammar for `tina4 metrics`, gated by parse health](decisions/ADR-0092.md) (Go-port scoping; the Pascal-declined precedent; ADR-0002) | Accepted |
| ADR-0093 | [WebMCP lets a running Tina4 app hand an agent its own actions as tools](decisions/ADR-0093.md) (fixture `webmcp_contract.json` owed; `webmcp.tool()` over a `navigator.modelContext` conformance layer, in-page for tina4-js SPA pages and a Frond backend bridge for SSR, tiered read/write consent, opt-in `tina4js/webmcp` module; distinct from the `/__dev/mcp` dev surface) | Accepted |
| ADR-0094 | [`Crud.to_crud` is a frontend over AutoCrud, rendered from overridable Frond templates](decisions/ADR-0094.md) (decision 7 amended 2026-12-05, owner decision: opt-in `secure_reads`/`secureReads` on `register`/`discover` makes the list and get-by-id routes require a token and shows them secured in route lists and Swagger; default stays public; fixture `autocrud_contract.json`) | Accepted |
| ADR-0095 | [Startup auto-migration holds a cross-process lock, so concurrent boots apply each migration exactly once](decisions/ADR-0095.md) (tina4-php#277; per-engine advisory lock + OS file-lock fallback held for the whole run; proven by a real multi-process test per framework, not a static fixture; cross-HOST file-lock engines still want TINA4_AUTO_MIGRATE=false) | Accepted |
| ADR-0096 | [The dev-admin peer gate exempts the static toolbar assets, gains a raw-peer opt-in, and never injects a toolbar it would refuse](decisions/ADR-0096.md) (tina4-php#279; TINA4_DEV_ALLOWED_PEERS raw-peer IP/CIDR allow-list, toolbar.css/.js ungated, no inject for a refused viewer; refines ADR-0078/0082 without relaxing the gate) | Accepted |
| ADR-0097 | [Zero dependency governs WASM adoption — browser-side yes, a backend runtime no by default, the parity engine behind a spike](decisions/ADR-0097.md) (COOP shipped + a TINA4_COEP opt-in for crossOriginIsolated; the Rust client may target wasm32 for its pure analysers; a WASM-as-single-impl parity engine breaks zero-dep in py/php/ruby, so it is a go/no-go spike, not a commitment; plan at WASM-PLAN.md) | Accepted |
| ADR-0098 | [Spec-Driven Development — a per-feature spec is the source of truth, mapped 1:1 to its contract fixture](decisions/ADR-0098.md) (specs/NNN-<feature>.md carries intent + AC-N acceptance criteria + non-goals + tasks; each AC maps to fixture cases and every case is claimed by an AC, gated by scripts/audit-spec-coverage.py; sits on top of the ADR/fixture backbone, adopted per feature, retires MASTER-SPEC.md; the skills carry the discipline; the spec layer under T4DD, ADR-0099) | Accepted |
| ADR-0099 | [Tina4-Driven Development (T4DD) — plan-driven development; the plan is the spine, spec/ADR/fixture/task plan are its layers](decisions/ADR-0099.md) (names what Tina4 already does, in Tina4's own name with "plan-driven" as the subtitle: no work off-plan, four layers under plan/ each with its own existing gate - ADR for why, spec/SDD for what, contract fixture for executable proof, task plan for tracking; adds NO new gate, enforcement is the sum of the layer gates; SDD unchanged beneath it; plan-first by design, the honest answer to "isn't this agile?") | Accepted |
| ADR-0100 | [The CSP nonce is not injected into a directive the app opted into `'unsafe-inline'`](decisions/ADR-0100.md) (refines ADR-0088; a present-or-default-derived script-src/style-src carrying `'unsafe-inline'` gets no nonce so a user-set TINA4_CSP is no longer silently broken; strict default still nonced; fixture `securityheaders_contract.json` invariant `csp-nonce-respects-unsafe-inline`, all four, mutation-proved; tina4-php#330, regression since 3.13.143) | Accepted |
| ADR-0101 | [The RTC config route and signalling socket require auth by default](decisions/ADR-0101.md) (tina4-python#252; secure-by-default, opt out with TINA4_RTC_REQUIRE_AUTH=false; blacklist-falsey parse so a typo stays secured; fixture `rtc_auth_contract.json` all four, mutation-proved; BREAKING for anonymous-calling apps) | Accepted |
| ADR-0102 | [A user-facing raw TCP service runs in-process, with a callback handler model and a connection registry for server→device push](decisions/ADR-0102.md) (feature 142; driving consumer GPS/GPRS car-tracker gateways; in-process folded into each runtime's existing loop; callbacks on_connect/on_data/on_close+on_line; raw on_data framing baseline; conn.identify + registry send_to/connection/broadcast in v1; TLS+UDP deferred; fixture `raw_tcp_service_contract.json` owed, all four) | Accepted |
| ADR-0103 | [The Frond `date` filter accepts both strftime and Twig/PHP `date()` letters, identical English output across the four](decisions/ADR-0103.md) (tina4-python#292; `date("Y-m-d")` == `date("%Y-%m-%d")`; a %-format stays strftime, any other maps PHP letters with hardcoded English names; PHP translates %-codes to date() letters; per-framework Frond date tests mutation-proved) | Accepted |
| ADR-0104 | [An unclosed Frond `{% block %}` fails loud, superseding tina4#271's silent leniency, while staying bounded against the hang](decisions/ADR-0104.md) (tina4-python#286/#290; raises TemplateSyntaxError/FrondSyntaxError naming the block instead of rendering it empty and serving 200; reverses #271 "do not raise" to fail-loud-for-AI; #271 hang guard rewritten to "raises AND does not hang"; all four, mutation-proved; BREAKING) | Accepted |
| ADR-0105 | [The Kafka queue backend durably commits consumer-group offsets per-record and consumes externally-produced records, all four frameworks](decisions/ADR-0105.md) (conformance to ADR-0022 decisions 2/3/4/8; tina4-python#274/#276; PHP/Ruby/Node `fix/kafka-durable-offsets-274`; FindCoordinator v1 / OffsetFetch v1 / OffsetCommit v2 simple-consumer; Node lands the persistent worker-thread connection and un-refuses `backend: "kafka"`; #264 bare-wire read preserved; mutation-proved on a live broker) | Accepted |
| ADR-0106 | [Class-level Frond globals are read live at render time, and the auto-wired i18n `t()` is one of them](decisions/ADR-0106.md) (supersedes ADR-0052's flattened-at-construction clause for globals only; a class global reaches the existing response.render engine whatever the registration order; instance globals stay local; `t("key")` and `t("key", {params})` in all four; Ruby `Tina4.template_global` reaches Frond; real route + real request path, mutation-proved) | Accepted |
| ADR-0107 | [Class-level Frond filters and tests reach engines that already exist](decisions/ADR-0107.md) (extends ADR-0106 and supersedes the rest of ADR-0052's flattened-at-construction clause; built-ins < class < instance, merged map rebuilt when a class-registry version counter moves; instance filters/tests stay local; real route + real request path in all four, mutation-proved) | Accepted |
| ADR-0108 | [A failing seed file fails loud: the seed-directory runner stops at it and raises, and `seed` exits non-zero](decisions/ADR-0108.md) (applies ADR-0104 fail-loud-for-AI and Feature 113 exit-code propagation; Python/Node `seed_dir` swallowed silently, Ruby logged and exited 0, PHP threw; one rule: stop at the first failing file, raise naming it, CLI exits 1; runners also call the generated seeder entry point (Python `run(db)`, PHP returned closure); row-level `SeedSummary`/`strict` unchanged; all four, implemented and mutation-proved; BREAKING) | Accepted |
| ADR-0109 | [The buffered `Api` verbs keep a binary response body byte-for-byte](decisions/ADR-0109.md) (tina4-nodejs#234; no new method: a body that is valid UTF-8 is decoded and JSON-parsed as before, one that is not is the raw bytes - Python `bytes`, Node `Buffer`, PHP/Ruby already returned the byte string; same for an error-status body; Python/Node fixed, PHP/Ruby pinned; real-socket tests, mutation-proved in all four) | Accepted |
| ADR-0110 | [A database reconnect replays the connect hooks, never re-runs a statement after a server-side transaction, and its silent retry can be turned off](decisions/ADR-0110.md) (tina4-python#337; the #236/#242/#244 reconnect dropped `SET`/`set_config` state silently, an RLS fail-open; hooks replay before any statement, `addConnectHook` in PHP/Ruby/Node, `TINA4_DB_RECONNECT_RETRY=false` surfaces the drop, retry gated on the server's transaction status so a raw `BEGIN` is never half-committed; PostgreSQL in all four, Firebird owed; mutation-proved on a real PostgreSQL) | Accepted |
| ADR-0111 | [A middleware hook runs where a route handler runs, so a blocking hook stalls no more than a blocking handler](decisions/ADR-0111.md) (tina4-python#338; Python ran class hooks on the event loop and never awaited `async` ones; sync app hooks now run in a worker thread with ContextVar writes kept, `async` hooks awaited, framework hooks inline, `current_route` set first; PHP/Ruby/Node already met the rule, Ruby and Node gain real-server guards) | Accepted |
| ADR-0112 | [A file that fails to load during boot discovery stops a production start; debug and dev reload keep skip-and-log](decisions/ADR-0112.md) (tina4-python#336; an import-time guard in `src/` failed open and `/health` stayed 200; outside `TINA4_DEBUG` the boot pass raises `DiscoveryError` and the server exits 1 before listening, per-request PHP answers 500; debug and re-discovery stay lenient; `TINA4_STRICT_DISCOVER` overrides either way; `/health` unchanged (ADR-0016); Ruby `serve` no longer loads route folders twice, Ruby/Node models now write the marker; all four, mutation-proved; BREAKING) | Accepted |
| ADR-0113 | [A database URL's query string is connection options: parsed once, passed to the driver or refused, never part of the database name and never dropped](decisions/ADR-0113.md) (applies Feature 4 decision 4; sets the per-provider option sets Feature 5.x left open; tina4-nodejs#229, migration engine regression tina4-nodejs#227) | Accepted |
| ADR-0114 | [SSO verifies the ID token against the provider's JWKS when `TINA4_SSO_VERIFY=jwks`, in all four frameworks](decisions/ADR-0114.md) (tina4-nodejs#230; supersedes the JWKS clause of ADR-0056; amended 2026-12-04: `iat` required in both modes, introspection mode checks the ID token's claims and leaves the signature to TLS, a missing introspected `sub` takes the ID token's; addendum 2026-12-05 (maintainer, owner may override): `TINA4_SSO_CLOCK_SKEW` at most 300 and `TINA4_SSO_JWKS_MAX_AGE` at most 86400 in ASCII digits, and an unreachable provider warns and the app serves, SSO routes answer 503 `SSO_PROVIDER_UNAVAILABLE`) | Accepted |
| ADR-0115 | [`TINA4_API_KEY` sent as `Bearer` opens secured routes in all four frameworks, with no user attached](decisions/ADR-0115.md) (decided by owner 2026-12-04; resolves ADR-0021's open API-key item and Feature 064 AK-01, option b; role/permission guards refuse it, CSRF does not apply to it; a key set only for the MCP fallback of ADR-0082 s4 now opens secured routes; fixtures `auth_token_contract.json`, `csrf_contract.json`) | Accepted |
| ADR-0116 | [A credential that is presented and fails is a 401, and FreshToken hands back the same token](decisions/ADR-0116.md) (decided by owner 2026-12-04; extends ADR-0079 s1.3/s1.4; the one carve-out is a failed token in the body `formToken` slot; a failed Bearer next to a live SSO session is a 401; fixture `auth_token_contract.json`) | Accepted |
| ADR-0117 | [Token lifetimes: 0 or less means the configured default, every token carries exp, and one setting order](decisions/ADR-0117.md) (decided by owner 2026-12-04; settles Feature 064 EX-01 and EN-01; `TINA4_TOKEN_EXPIRES_IN`, then `TINA4_TOKEN_LIMIT`, then 60, a bad value gives 60 and a warning; amends ADR-0079 s5.3 wording; fixture `auth_token_contract.json`) | Accepted |
| ADR-0118 | [The Mongo session store checks every reply, and a server with credentials needs the official driver](decisions/ADR-0118.md) (decided by maintainer (main session) 2026-12-05, owner may override; built-in clients check `ok` and fail loudly; credentials require pymongo / mongo gem / mongodb npm / ext-mongodb + mongodb/mongodb, absence is an error naming the package; no hand-rolled SCRAM; `session_contract.json` `a-backend-failure-is-loud-then-degrades`, owed `mongo-store-checks-replies-and-needs-the-driver-for-credentials`) | Accepted |
| ADR-0119 | [An anonymous form token is bound to a signed CSRF cookie and stores no session](decisions/ADR-0119.md) (maintainer (main session) 2026-12-05; accepted 2026-12-08 by the owner, amended: a page that issues the CSRF cookie is never cached; ships in 3.13.171) | Accepted |
| ADR-0120 | [Tina4 frameworks ship no demo code; the demos live in tina4stack/tina4-demos](decisions/ADR-0120.md) (owner decision 2026-12-05, 3.13.171; demo code in a framework package can end up deployed in applications; supersedes ADR-0078's PHP gallery item; no gallery special case in the gate; one demos repo with a folder per framework, the demo-key and no-open-route rules, a consistency workflow run against every release; amends `landing_page_contract.json` v2) | Accepted |
| ADR-0121 | [A route can set its own request body limit](decisions/ADR-0121.md) (owner decision 2026-12-07, from the review of tina4-python#360; the route's value replaces `TINA4_MAX_UPLOAD_SIZE` on that route, up or down, matched the way the dispatcher matches, enforced where the global cap is; a second 413 wording naming the route's max_body_size; applied before the auth gate, documented; amends `http_hardening_contract.json` v2, invariant `route-body-limit` owed until each port lands) | Accepted |
| ADR-0122 | [Foreign key columns are indexed by default; the constraint is opt-in](decisions/ADR-0122.md) (owner decision 2026-12-11, 3.13.171; every ORM foreign key field gets `idx_<table>_<column>` on every engine, opt out with `index=False`; `constraint=True` adds a real FOREIGN KEY with `on_delete` on PostgreSQL, MySQL, MSSQL and SQLite, raises on Firebird; `on_delete` without the opt-in still raises; both `create_table()` and generated migrations; supersedes REL-DEC-01 in part; fixture `foreign_key_contract.json`, rewords `relationships_contract.json` v2) | Accepted |

### 3.14 re-audit supersessions (Proposed, pending build-phase acceptance)

ADR-0045..0048 are the feature re-audit decisions taken 2026-08-10. Each supersedes
only the named clauses of its predecessor; the predecessors otherwise stay in force.
When each is Accepted in the build phase, flip the superseded predecessor's file to
carry a `Superseded (in part) by ADR-004N` marker.

| New | Supersedes | Predecessor keeps |
| --- | --- | --- |
| ADR-0045 | ADR-0014 "same table on every hook" | return-value-is-the-contract core |
| ADR-0046 | ADR-0016 system-route/uptime/readiness/path/header clauses | liveness/readiness split |
| ADR-0047 | ADR-0017 state-machine/deadline/validation/hook/worker clauses | drain-bounded-exit-0 intent |
| ADR-0048 | ADR-0018 wildcard-credentials fallback + per-origin warning | deny-by-default, 204-on-denial, allow-list Vary |
| ADR-0049 | ADR-0019 skip-and-log malformed trusted-proxy | socket-peer keying + trusted-proxy allow-list, middleware-never-opens-a-gate |
| ADR-0050 | ADR-0019 response-type status/429 clauses | routing-surface security intent (rate-limiter clauses -> ADR-0049) |

### 3.13.170 owner decisions (Accepted 2026-12-04, decided by owner)

Each row names the clause that changed and what the earlier decision keeps. The
earlier files carry an inline note at the changed clause.

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0115 | ADR-0021 "Deliberately NOT decided here", the API-key item (now decided: option b of Feature 064 AK-01) | opaque session ids, strict mode, the `_auth` result key, constant-time comparison |
| ADR-0115 | ADR-0082 s4 consequence: a key kept for the MCP fallback also opens secured routes | the MCP transport fallback itself; the development surface still refuses the key (ADR-0078, ADR-0082 s3) |
| ADR-0116 | ADR-0079 s1.3 (a presented credential that fails is a 401; a failed body `formToken` is the one carve-out) and s1.4 (`FreshToken` is the same token, not re-signed) | token purpose, the slot order, form tokens never an identity |
| ADR-0117 | ADR-0079 s5.3 wording (the form token follows `TINA4_TOKEN_EXPIRES_IN`, then `TINA4_TOKEN_LIMIT`, then 60) | form-token lifetime equal to the token lifetime in every framework |
| ADR-0027 addendum | the `TINA4_SESSION_TTL` setting: 0 = never expires with no cookie Max-Age; bad values warn once and use 3600 | a zero `write()` ttl means the configured default |
| ADR-0087 note | consequences: cookie re-sent for a stored session; later save wins across processes; saves take turns in one process | sliding expiry and the merged re-write |
| ADR-0021 correction | the statement of PHP's `session.use_strict_mode` default (it is 0); the framework sets strict mode itself | every decision, including decision 6 |
| ADR-0114 amendment | point 6 (`iat` required in both modes) and point 7 (a missing introspected `sub` takes the ID token's `sub`; introspection mode checks the ID token's claims, signature left to TLS) | JWKS verification as the `TINA4_SSO_VERIFY=jwks` choice, algorithms, key selection and caching |

### 3.13.170 maintainer decisions (2026-12-05, decided by maintainer (main session), owner may override)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0114 addendum 2026-12-05 | point 6 and point 5 settings get ceilings (300 s, 86400 s, ASCII digits); ADR-0056 discovery no longer stops boot when the provider is unreachable | discovery-driven configuration; a wrong discovery document still fails boot; logout local-first |
| ADR-0118 | the scope of session_contract `zero-dependency-fallback-in-every-framework` for Mongo: the zero-dependency client covers a server without credentials; with credentials the official driver is required, in all four | the zero-dependency default and its parity across the four |
| ADR-0119 | replaces session binding for anonymous form tokens (CSRF-DEC-02) with a signed CSRF cookie | session binding when a session exists; form token purpose (ADR-0079 s1) |
| ADR-0079 note 2026-12-05 | adds bounds and parsing rules for the stored iteration count, JSON bodies with lone surrogates, and numeric time-claim comparison | every ADR-0079 and ADR-0021 s4/s5 rule |

### 3.13.171 owner decisions (2026-12-05)

| Amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0020 rule 1 amendment 2026-12-05 | a stored response to a request with credentials (Authorization, or a session holding `_tina4_sso`/`token`) is keyed by a SHA-256 hash of them and served to the same credentials only | the storage condition (`public`/`s-maxage`/`must-revalidate`), rule 2, and every rule for anonymous responses, including serving them to a caller with a token |
| ADR-0094 decision 7 amendment 2026-12-05 | adds the opt-in `secure_reads`/`secureReads` on AutoCrud `register`/`discover` | public reads by default; secure-by-default writes; `public` opens writes only |

### 3.13.171 owner decisions (2026-12-11)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0122 | REL-DEC-01 (feature 021): a foreign key field that opts in with `constraint=True` emits a real FOREIGN KEY and ON DELETE; Python's `on_delete` is accepted again with the opt-in; every foreign key column is indexed by default | read-side-only for a field that does not opt in; `on_delete` without the opt-in still raises; the Firebird no-foreign-key rule |

### 3.13.171 owner decisions (2026-12-17)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0024 amendment 2026-12-17 (idea 07, approved 2026-12-07) | a Redis/Valkey cache operation that swallows a backend error logs `Cache <op> failed; serving fail-open (backend error swallowed)` naming get/set/delete/clear/stats, at most once per operation per 60 seconds with a count of the lines held back; the start-up probe never logs it; a raw-transport error reply is an error, and a rejected `SELECT` makes the backend unavailable | fail-open per operation; the construction-time fallback to file and its warning; a genuine miss logs nothing |

### 3.13.172 owner decisions (2026-12-18)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0045 amendment 2026-12-18 | the after table accepts the framework's own pair again: keeps the response, warns once per hook | every other row; a pair carrying another object is a protocol error |
| ADR-0123 | a middleware class without a hook stops the boot; one attached later refuses its requests | hook discovery by name; PHP's rule for a name that resolves to no class |

### 3.13.173 owner decisions (2026-12-21)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0113 point 4 amendment 2026-12-21 | Node's SQL Server connections are encrypted by default, certificate unchecked with one warning per host | every other default; `encrypt=false` and an explicit `trustServerCertificate` |
| ADR-0087 consequences point 3 amendment 2026-12-21 | no save from any process brings an ended session back (`update` on every store) | between two saves the later one wins |

### 3.13.175 proposed (2026-12-30)

| New / amendment | Changes | Predecessor keeps |
| --- | --- | --- |
| ADR-0124 (Proposed) | shapes: declared outside-data shapes, optional per route, never read from type hints; one strict conversion table; `VALIDATION_FAILED` 400 with `errors`; `Validator.integer` aligned to the table in all four | `Validator` and the ORM's own validation otherwise unchanged |
