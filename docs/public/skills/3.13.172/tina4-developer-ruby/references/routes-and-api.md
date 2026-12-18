# Routes & API Development (Ruby)

## Creating Routes

Drop a file in `src/routes/` and it's auto-discovered. No registration needed. Register routes with
the top-level **`Tina4.get` / `Tina4.post` / `Tina4.put` / `Tina4.patch` / `Tina4.delete`** DSL (or
the equivalent `Tina4::Router.get` / `.post` / …). Each takes a block with `|request, response|`.

> **There is NO bare `get "/x" do ... end`.** A top-level `get`/`post` is not defined — you must
> qualify it as `Tina4.get` / `Tina4.post` (or `Tina4::Router.get` / `Tina4::Router.post`). A bare
> `get "/x" do ... end` raises `NoMethodError`.

```ruby
# src/routes/hello.rb
Tina4.get "/hello" do |request, response|
  response.text "Hello World"
end

Tina4.get "/users/{id}" do |request, response|
  user = User.find(request.params[:id])         # find is a CLASS method
  if user
    response.json(user.to_h)
  else
    response.json({ error: "User not found" }, Tina4::HTTP_NOT_FOUND)
  end
end

# Write routes are secure by default (bearer token required). This one is a
# public create for demo purposes, so both auth gates are cleared.
Tina4.post("/users", auth: false) do |request, response|
  user = User.create(request.body)              # request.body is a parsed Hash (String keys)
  response.json(user.to_h, Tina4::HTTP_CREATED) # 201
end.no_auth

Tina4.put "/users/{id}" do |request, response|
  user = User.find(request.params[:id])
  next response.json({ error: "Not found" }, Tina4::HTTP_NOT_FOUND) unless user
  user.name = request.body["name"]
  user.save
  response.json(user.to_h)
end

Tina4.delete "/users/{id}" do |request, response|
  user = User.find(request.params[:id])
  user&.delete
  response.status(204)          # 204 No Content
end
```

Status codes: pass an Integer as the second argument to `response.json` / `response.text` /
`response.html`, or use the `Tina4::HTTP_*` constants (`HTTP_OK` 200, `HTTP_CREATED` 201,
`HTTP_NO_CONTENT` 204, `HTTP_BAD_REQUEST` 400, `HTTP_UNAUTHORIZED` 401, `HTTP_FORBIDDEN` 403,
`HTTP_NOT_FOUND` 404, `HTTP_SERVER_ERROR` 500). Note: the 500 constant is `HTTP_SERVER_ERROR` —
there is no `HTTP_INTERNAL_SERVER_ERROR`.

## Smart Response Types

The framework infers what you want. Inside a handler, either **return** a value or **call** a
`response.*` method:

- Return a **Hash**, an **Array**, an ORM model or a `DatabaseResult` → strict JSON
  (`Content-Type: application/json`). The type decides, never the content (ADR-0050)
- Return a **String** → `text/plain; charset=utf-8`, even when it starts with `<`. Use
  `response.html(...)` or `response.render(...)` for markup
- Return an **Integer**, a **Float**, `true` or `false` → a JSON value (`404` is the body, never a status)
- Return `nil` → the response as the handler left it, or 204 when it never touched it
- `response.json(data, status = 200)` → JSON (serialises ORM models, Arrays of models, and
  `DatabaseResult` automatically)
- `response.text(content, status = 200)` → `text/plain`
- `response.html(content, status = 200)` → `text/html`
- `response.render("template.twig", data)` → Frond template rendering
- `response.redirect("/path")` → HTTP redirect (302)
- `response.file("path/to/file", download: true)` → file download
- `response.status(code)` → chainable status setter (`response.status(204)`)

Every `response.*` method returns `self`, so calls chain: `response.status(201).json(user.to_h)`.

## Path & Query Parameters

Path params use `{name}` syntax (optionally typed: `{id:int}`, `{slug:slug}`, `{uid:uuid}`).
`request.params` is an **indifferent-access** Hash — read a param with either a Symbol or a String
key. `request.body` (the parsed JSON/form body) uses **String** keys.

```ruby
Tina4.get "/users/{id}/posts/{post_id}" do |request, response|
  user_id = request.params[:id]          # Symbol key (indifferent access)
  post_id = request.params["post_id"]    # String key also works
  # ...
end

# GET /search?q=hello&page=2
Tina4.get "/search" do |request, response|
  query = request.query["q"] || ""        # query string: request.query, a plain Hash with STRING keys
  page  = (request.query["page"] || "1").to_i
  # request.params holds ROUTE params only; request.body is the parsed body.
end
```

`request.params` is **route-only** — `?q=` never lands there, so `request.params[:q]` is always nil.
Read the query string from `request.query` (string keys; `request.query[:q]` is nil).

Typed params (`{id:int}`) are cast: an `int`/`integer` param arrives as an Integer, a `float`/`number`
as a Float. An unknown type name raises `ArgumentError` at route registration (a typo can't silently
match everything). A bare `*` or `*path` segment is a catch-all: `request.params["*"]` /
`request.params[:path]`.

## Middleware

Cross-cutting concerns (auth, logging) come in two Ruby forms.

**Class-based (global)** — define static `before_*` / `after_*` methods. What each returns decides
what happens next (ADR-0045):

- `before_*`: return a `Tina4::Response` to answer and stop (any status, so a redirect works too),
  `false` to refuse with a 403, or `nil` to continue. `[request, response]` also continues, but it
  does not swap objects: change the request and response in place. A response left at 400 or more
  after the hook stops the chain. Anything else is a logged 500.
- `after_*`: change the response in place and return `nil`, or return a `Tina4::Response` to
  replace it. The `[request, response]` pair also keeps it, with a logged warning (it was a 500 in
  3.13.171 only). `false` or anything else is a logged 500. Every
  `after_*` runs, whatever an earlier one returned.

A hook is a class method whose name starts with `before_` or `after_`. A middleware class with none would never
run, so the app refuses to start and names the class and its route (`MiddlewareConfigError`,
ADR-0123, 3.13.172).

A Ruby method returns its last expression, so end every hook with `nil` on purpose.

```ruby
# src/middleware/auth_check.rb
class AuthCheck
  def self.before_auth(request, response)
    # authenticate_request verifies the Bearer token and refuses a Frond form
    # token (signed with the same secret, handed to anonymous visitors by any
    # page with {{ form_token() }}). Checking only that the header is present,
    # or gating on valid_token alone, lets either through.
    auth = Tina4::Auth.authenticate_request(request.headers)
    return response.json({ error: "Unauthorized" }, 401) unless auth   # a Response answers and stops
    request.user = auth
    nil                                                                 # nil continues
  end

  def self.after_stamp(request, response)
    response.header("X-Served-By", "tina4")
    nil                                                                 # keep the response
  end
end

Tina4::Router.use(AuthCheck)   # register globally
```

**Block-based (global, path-scoped)** with `Tina4.before` / `Tina4.after`:

```ruby
Tina4.before("/admin/*") do |request, response|
  # runs before any /admin/* route
end
```

**Per-route middleware** — pass classes via `middleware:` on the registration, or chain `.middleware`:

```ruby
Tina4::Router.get("/protected", middleware: [AuthCheck]) do |request, response|
  response.json({ secret: "data" })
end
# `middleware:` is on `Tina4::Router.get` (`lib/tina4/router.rb:476`), NOT on the
# `Tina4.get` shortcut (`lib/tina4.rb:678` — signature is
# `(path, auth: nil, swagger_meta: {}, &block)`). Passing `middleware:` to the
# shortcut raises `ArgumentError: unknown keyword: :middleware`.

# or chain:
Tina4::Router.get("/protected") { |request, response| response.json({ ok: true }) }.middleware(AuthCheck)
```

> Middleware is **additive** — attaching middleware NEVER turns off the secure-by-default auth on a
> write route. To make a write route public you must explicitly call `.no_auth` (and pass
> `auth: false` when registered via `Tina4.post`).

## Route Groups

```ruby
Tina4::Router.group("/api/v1") do
  get("/users")  { |request, response| response.json(User.all) }
  post("/users") { |request, response| response.json(User.create(request.body).to_h, 201) }
end
```

`Tina4.group(prefix, auth: handler)` applies an auth handler to the whole group.

## Swagger / OpenAPI

Auto-generated at `/swagger`. Add per-route metadata via the `swagger_meta:` keyword:

```ruby
Tina4.get "/users", swagger_meta: {
  summary: "List all active users",
  tags: ["Users"],
  description: "Returns every active user"
} do |request, response|
  response.json(User.where("is_active = ?", [1]).map(&:to_h))
end
```

## CSRF / Form Token Protection

All state-changing browser forms must include a CSRF token. In a Frond template:

```twig
<form method="post" action="/contact">
    {{ form_token() }}
    <input type="text" name="name">
    <button type="submit">Send</button>
</form>
```

`{{ form_token() }}` renders a hidden `<input name="formToken" value="…">`.
`frond.form.submit("formId", "/endpoint", "messageId")` collects every input in the form, including
that hidden field as rendered, so the token travels with AJAX submissions. Posting by hand? Send
`{{ formTokenValue() }}` as the `X-Form-Token` header.

A form token proves ORIGIN (this write came from a form you rendered), not identity. CSRF and
`.no_auth` are orthogonal:

- **Public form** (contact, sign-up): a `.no_auth` route + `{{ form_token() }}` in the form. It posts
  with no login AND stays CSRF-protected. `.no_auth` no longer skips CSRF.
- **Protected form**: a real identity token authenticates the write (frond.js sends it as the
  `Authorization: Bearer` header). A form token is not an identity, so a protected route 401s without
  one - send the login token, do not drop `.no_auth`.
- **Webhook / server-to-server** (no browser, no form): chain `.no_csrf` (with `.no_auth`) to opt out
  of the form-token check.

**CSRF validation is OFF by default** — it is opt-in. `Tina4::CsrfMiddleware`
(`lib/tina4/middleware.rb:601`) is NOT attached to the pipeline unless
`TINA4_CSRF` is truthy (`middleware.rb:603`). To enable it:

```env
TINA4_CSRF=true
TINA4_SECRET=your-long-random-secret   # required — the middleware fails closed without it
```

Or attach it explicitly in `app.rb` / `config.rb`:

```ruby
Tina4::Router.use(Tina4::CsrfMiddleware)
```

Once enabled it validates `formToken` on every state-changing request and returns
`403 CSRF_INVALID` on a missing / invalid / expired token. Until you enable it
your forms submit without any CSRF check.

**Never skip CSRF protection on browser forms — enable it.**

## CORS

Built-in. CORS is **deny by default** (ADR-0018), in development too: with `TINA4_CORS_ORIGINS` unset no
`Access-Control-Allow-Origin` is sent and the browser blocks cross-origin calls. List the origins you
allow, e.g. `TINA4_CORS_ORIGINS=http://localhost:5173,https://app.example.com` (`*` allows any, and is
then never paired with credentials). Same-origin requests need nothing. There is no per-response
helper: `response.add_cors_headers` was removed with ADR-0050, so CORS always comes from the
middleware and `TINA4_CORS_ORIGINS`.

## Rate Limiting

Built-in and off by default (ADR-0049). `TINA4_RATE_LIMIT=true` turns it on at 240 requests per
60 seconds per client address; a number sets the limit (`TINA4_RATE_LIMIT=100`), and
`TINA4_RATE_WINDOW` sets the window in seconds (default 60, decimals allowed). `Tina4.initialize!`
reads the policy once, at boot; no code is needed.

- It is a token bucket: the limit is the burst, and tokens come back at limit/window a second. A
  refused request takes no token.
- `TINA4_RATE_LIMIT=false` (or `0`, `no`, `off`, or unset) leaves it off; `false`/`off` also stand
  down any `Tina4::RateLimiterMiddleware` you attached, and say so once in the log.
- A value that cannot work stops the boot with a `Tina4::RateLimitConfigError` naming the setting:
  the limit, the window, `TINA4_RATE_LIMIT_URL` and `TINA4_TRUSTED_PROXIES` are all checked.
- One process counts in memory (`TINA4_RATE_LIMIT_URL=memory://`, the default). Several workers
  share one quota through Redis or Valkey:
  `TINA4_RATE_LIMIT_URL=redis://:password@redis:6379/0?prefix=my-app`. Limiting on with
  `memory://` and `WEB_CONCURRENCY` above 1 stops the boot, because each worker would count on its
  own. If Redis stops answering, requests are let through, one error is logged a minute, and
  `Tina4::RateLimiter.degraded?` reports it until Redis is back.
- Every request counts before route matching and before the auth gate, so a 404 and a failed
  sign-in count too. To slow down sign-in guessing, rely on this global limiter: a
  `Tina4::RateLimiterMiddleware` attached to a route (`middleware: [Tina4::RateLimiterMiddleware]`)
  uses the same buckets and never counts a request twice.
- Health and readiness probes (`TINA4_HEALTH_PATH` or `/__health`, `/health`,
  `TINA4_READINESS_PATH` or `/__ready`, `/ready`, exact paths only) and a CORS preflight are never
  counted.
- The client address is `request.ip`, which honours `X-Forwarded-For` only from proxies listed in
  `TINA4_TRUSTED_PROXIES` (exact addresses or CIDR ranges, as a comma list or a JSON array). A
  malformed forwarded chain is ignored and the proxy's own address is used. Behind a proxy or load
  balancer, list it there, or every client shares one limit.
- Every allowed response carries `X-RateLimit-Limit`, `X-RateLimit-Remaining` and
  `X-RateLimit-Reset` (the Unix time the bucket is full again); a route cannot overwrite them. A
  refusal is a 429 with `Retry-After`, `Cache-Control: no-store` and the body
  `{"error":"Too Many Requests","status":429,"retry_after":17}`.
- `Tina4::RateLimiter.new(limit: 10, window: 60)` is a route's own limit with its own buckets, on
  top of the global one: `limiter.check(ip)` takes one token and returns
  `{ allowed:, limit:, remaining:, reset:, retry_after:, window: }`.
