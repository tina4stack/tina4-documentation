# Middleware & Security

## 1. The Gatekeepers

Your API needs CORS headers for the React frontend. Rate limiting for public endpoints. Auth checking for admin routes. All without cluttering your handlers.

You could copy-paste 10 lines of CORS code into every handler. That breaks the moment you forget one. You could pile all the checks into a giant `if` tree. That buries business logic under boilerplate.

Middleware solves this. Wrap routes with reusable logic that runs before or after the handler. Each middleware does one job -- check a token, set CORS headers, log the request, enforce rate limits -- then passes control to the next layer. Route handlers stay focused on their actual purpose.

Chapter 2 introduced middleware. This chapter goes deep. Built-in middleware. Custom middleware. Execution order. Short-circuiting. Real-world patterns.

---

## 2. What Middleware Is

Middleware is code that runs before or after your route handler. It sits in the HTTP pipeline between the incoming request and the response. Every request can pass through multiple middleware layers before reaching the handler.

Tina4 Ruby supports two styles of middleware:

**Method-based middleware** receives the request, the response, and a `next_handler` callable. Call `next_handler` to continue. Skip it to short-circuit.

```ruby
def passthrough(request, response, next_handler)
  next_handler.call(request, response)
end
```

```ruby
def block_everything(request, response, next_handler)
  response.json({ error: "Service unavailable" }, 503)
end
```

**Class-based middleware** uses naming conventions. Class methods prefixed with `before_` run before the handler. Methods prefixed with `after_` run after it. Each method receives `(request, response)` and returns `[request, response]`.

```ruby
class MyMiddleware
  class << self
    def before_check(request, response)
      # Runs before the route handler
      [request, response]
    end

    def after_cleanup(request, response)
      # Runs after the route handler
      nil   # keep the response; return a Response to replace it
    end
  end
end
```

Register class-based middleware globally with `Middleware.use`:

```ruby
Tina4::Middleware.use(Tina4::CorsClassMiddleware)
Tina4::Middleware.use(Tina4::RateLimiterMiddleware)
Tina4::Middleware.use(Tina4::RequestLoggerMiddleware)
```

What a hook returns decides what happens next (ADR-0045). A `before_*` method that returns a Response answers with it and the handler is skipped; `false` refuses with a 403 (or the response it already set); `nil` continues. The `[request, response]` pair also continues, but it does not swap objects: change the request and response in place. After `nil` or the pair, a response left at 400 or more stops the chain as it stands. Any other return value is a logged 500.

An `after_*` method changes the response in place and returns `nil`, or returns a Response to replace it. The pair keeps the response too, and logs a warning once per hook. Anything else, `false` included, is a logged 500. Every `after_*` method runs, whatever an earlier one returned.

A hook is a class method whose name starts with `before_` or `after_` (`before` alone is not one). A middleware class without one would never run, so the app refuses to start and names the class and the route it is on (`MiddlewareConfigError`). A class attached after the app started refuses its requests with a logged 500.

When the auth gate refuses a request (a 401 or 403), the route's own middleware and its `after_*` hooks don't run, because the route never ran. Global middleware registered with `Tina4::Middleware.use` still runs its `after_*` hooks, so a logger or a header middleware sees the refusal too.

Path-pattern middleware (`Tina4::Middleware.before("/api/*")`) matches `request.path`, the same decoded path the router matches.

---

## 3. Built-in CorsMiddleware

Cross-Origin Resource Sharing (CORS) is the browser mechanism that controls which domains can call your API. Tina4 provides a built-in `CorsMiddleware` that handles this. Configure it in `.env`:

```bash
TINA4_CORS_ORIGINS=http://localhost:3000,https://myapp.com
TINA4_CORS_METHODS=GET,POST,PUT,PATCH,DELETE,OPTIONS
TINA4_CORS_HEADERS=Content-Type,Authorization,Accept
TINA4_CORS_EXPOSE_HEADERS=X-Request-ID
TINA4_CORS_MAX_AGE=86400
TINA4_CORS_CREDENTIALS=true
```

There is nothing to attach. The server adds the CORS headers to every response and answers preflight `OPTIONS` requests itself, so no route or group names `CorsMiddleware`.

Tina4 reads all six settings once, when the app starts, after `.env` is loaded, and every request uses that one policy. A value that cannot work stops the app at startup with `Tina4::CorsConfigError` naming the setting: an origin with a path, query, userinfo or wildcard host, `*` beside other origins, an empty list entry (`a,,b`), a method or header name that isn't a token, `*` in `TINA4_CORS_EXPOSE_HEADERS`, a credentials value that isn't a boolean, or a max-age that isn't a whole number of seconds. Configured origins are compared lower-cased with the default port dropped, so `https://App.Example:443/` matches the browser's `https://app.example`. An allowed response carries `Access-Control-Expose-Headers` (`TINA4_CORS_EXPOSE_HEADERS`, default `X-Request-ID`) so browser code can read the request id; a preflight and a refusal carry none.

`Tina4.initialize!` raises it, so `app.rb`, `Tina4.run!` and `config.ru` stop before they listen.

---

## 4. Built-in RateLimiter

Rate limiting stops a single client from overwhelming your API. It keeps a token bucket per client address: the limit is the burst, tokens come back at limit/window a second, and a refused request takes no token. It is off until you set `TINA4_RATE_LIMIT` in `.env`:

```bash
TINA4_RATE_LIMIT=100
TINA4_RATE_WINDOW=60
```

That allows a burst of 100 requests per client address, refilled over 60 seconds. `true` (or `on`, `yes`) uses 240. `Tina4.initialize!` reads the settings once, at boot. With the limiter on, the dispatcher counts every request before route matching and before the auth gate, so a 404, a `HEAD`, a bare `OPTIONS` and a failed sign-in count like any other request. `TINA4_RATE_WINDOW` defaults to 60 seconds and takes decimals.

- `false`, `0`, `no` or `off` switches every limiter off, and the boot logs that once.
- A value that can't work, in `TINA4_RATE_LIMIT`, `TINA4_RATE_WINDOW`, `TINA4_RATE_LIMIT_URL` or `TINA4_TRUSTED_PROXIES`, stops the boot with `Tina4::RateLimitConfigError`, naming the setting.
- Health and readiness probes (the exact paths `/health`, `/__health`, `/ready`, `/__ready` and the paths in `TINA4_HEALTH_PATH` / `TINA4_READINESS_PATH`) and a valid CORS preflight are never counted.
- The client address is `request.ip`, which reads forwarded headers only from a proxy listed in `TINA4_TRUSTED_PROXIES`. A malformed `X-Forwarded-For` from that proxy is ignored and the proxy's own address is used. Behind an unlisted proxy every client shares the proxy's address.

Every allowed response carries `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`, the Unix time the bucket will be full again. When a client runs out it gets a 429 with `Retry-After` and `Cache-Control: no-store`:

```json
{"error":"Too Many Requests","status":429,"retry_after":42}
```

### One Policy, Two Places

There is one global limit, set in `.env`. Attaching `Tina4::RateLimiterMiddleware` to a route or group uses the same buckets, so a request the dispatcher already counted is never counted twice. A route that needs a limit of its own uses `Tina4::RateLimiter.new(limit:, window:)`, which keeps its own buckets on top of the global ones. Route middleware runs after the auth gate, so it never sees a request the gate refused. To slow down sign-in guessing, rely on the global limiter: it counts every failed attempt.

```ruby
Tina4::Router.post("/api/contact", middleware: [Tina4::RateLimiterMiddleware]) do |request, response|
  response.json({ received: true })
end.no_auth
```

Counts live in memory, per process (`TINA4_RATE_LIMIT_URL=memory://`). Under Puma with several workers, point `TINA4_RATE_LIMIT_URL` at Redis or Valkey (`redis://:password@redis:6379/0`) and every worker will take tokens from one bucket. With the limiter on, `memory://` and `WEB_CONCURRENCY` above 1 stop the boot, and so does a Redis that doesn't answer. If Redis stops answering later, requests are let through, one error is logged a minute, and `Tina4::RateLimiter.degraded?` returns `true` until it's back.

### Built-in RequestLoggerMiddleware

The `RequestLoggerMiddleware` logs every request with its timing. It uses two hooks:

- `before_log` stamps the start time before the handler runs
- `after_log` calculates elapsed time and writes a log entry

Register it globally:

```ruby
Tina4::Middleware.use(Tina4::RequestLoggerMiddleware)
```

The log output looks like:

```
[RequestLogger] GET /api/users -> 200 (12.345ms)
[RequestLogger] POST /api/products -> 201 (45.678ms)
```

### Built-in SecurityHeadersMiddleware

The `SecurityHeadersMiddleware` adds standard security headers to every response. Register it globally:

```ruby
Tina4::Middleware.use(Tina4::SecurityHeadersMiddleware)
```

It sets the following headers by default:

| Header | Default Value |
|--------|---------------|
| `X-Frame-Options` | `SAMEORIGIN` |
| `Content-Security-Policy` | `default-src 'self'`, plus `style-src` and `script-src` limited to `'self'` and a per-request nonce |
| `Strict-Transport-Security` | Not sent. With `TINA4_HSTS` set to a number of seconds: `max-age=<TINA4_HSTS>; includeSubDomains`, on HTTPS requests only |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| `X-Content-Type-Options` | `nosniff` |

Override any header via environment variables in `.env`:

```bash
TINA4_FRAME_OPTIONS=SAMEORIGIN
TINA4_CSP=default-src 'self'; script-src 'self' https://cdn.example.com
TINA4_HSTS=63072000
TINA4_REFERRER_POLICY=no-referrer
TINA4_PERMISSIONS_POLICY=camera=(), microphone=(), geolocation=(self)
```

### Combining All Four Built-In Middleware

A common production setup registers all four globally:

```ruby
Tina4::Middleware.use(Tina4::CorsClassMiddleware)
Tina4::Middleware.use(Tina4::RateLimiterMiddleware)
Tina4::Middleware.use(Tina4::RequestLoggerMiddleware)
Tina4::Middleware.use(Tina4::SecurityHeadersMiddleware)
```

Order matters. CORS handles preflight first. The rate limiter only counts real requests. The logger measures total time including the other middleware. Security headers are added to every response.

---

## 5. Writing Custom Middleware

Custom middleware follows the same pattern. You can write method-based or class-based middleware.

### Request Logging Middleware

```ruby
def log_request(request, response, next_handler)
  start = Process.clock_gettime(Process::CLOCK_MONOTONIC)
  method = request.method
  path = request.path
  ip = request.ip

  $stderr.puts "[#{Time.now.strftime('%Y-%m-%d %H:%M:%S')}] #{method} #{path} from #{ip}"

  result = next_handler.call(request, response)

  duration = ((Process.clock_gettime(Process::CLOCK_MONOTONIC) - start) * 1000).round(2)
  $stderr.puts "  Completed in #{duration}ms"

  result
end
```

### Request Timing Middleware

```ruby
def add_timing(request, response, next_handler)
  start = Process.clock_gettime(Process::CLOCK_MONOTONIC)

  result = next_handler.call(request, response)

  duration = ((Process.clock_gettime(Process::CLOCK_MONOTONIC) - start) * 1000).round(2)
  response.header("X-Response-Time", "#{duration}ms")

  result
end
```

### IP Whitelist Middleware

```ruby
def ip_whitelist(request, response, next_handler)
  allowed_ips = (ENV["ALLOWED_IPS"] || "127.0.0.1").split(",")

  unless allowed_ips.include?(request.ip)
    return response.json({
      error: "Access denied",
      your_ip: request.ip
    }, 403)
  end

  next_handler.call(request, response)
end
```

### Request Validation Middleware

```ruby
def require_json(request, response, next_handler)
  if %w[POST PUT PATCH].include?(request.method)
    content_type = request.headers["Content-Type"] || ""

    unless content_type.include?("application/json")
      return response.json({
        error: "Content-Type must be application/json",
        received: content_type
      }, 415)
    end
  end

  next_handler.call(request, response)
end
```

### Writing Class-Based Middleware

For middleware that needs both before and after hooks, use the class-based pattern:

```ruby
class InputSanitizer
  class << self
    def before_sanitize(request, response)
      if request.body.is_a?(Hash)
        request.body = sanitize_hash(request.body)
      end
      [request, response]
    end

    private

    def sanitize_hash(data)
      data.transform_values do |value|
        case value
        when String
          CGI.escapeHTML(value)
        when Hash
          sanitize_hash(value)
        else
          value
        end
      end
    end
  end
end
```

Register globally or apply to groups:

```ruby
# Global
Tina4::Middleware.use(InputSanitizer)

# On a specific group
Tina4::Router.group("/api", middleware: [InputSanitizer]) do
  # routes here
end
```

### JWT Authentication Middleware (Class-Based)

```ruby
class JwtAuthMiddleware
  class << self
    def before_verify_token(request, response)
      auth_header = request.headers["Authorization"] || ""

      unless auth_header.start_with?("Bearer ")
        response.json({ error: "Authorization header required" }, 401)
        return [request, response]
      end

      token = auth_header[7..]
      payload = Tina4::Auth.valid_token(token)

      unless Tina4::Auth.identity_payload?(payload)
        response.json({ error: "Invalid or expired token" }, 401)
        return [request, response]
      end

      request.user = payload
      [request, response]
    end
  end
end
```

Apply it to protected routes:

```ruby
Tina4::Router.group("/api/protected", middleware: [JwtAuthMiddleware]) do

  get("/profile") do |request, response|
    response.json({ user: request.user })
  end

  post("/settings") do |request, response|
    user_id = request.user["sub"]
    response.json({ updated: true, user_id: user_id })
  end

end
```

---

## 6. Applying Middleware to Individual Routes

Pass middleware as a keyword argument to any route method:

```ruby
Tina4::Router.get("/api/data", middleware: [method(:log_request)]) do |request, response|
  response.json({ data: [1, 2, 3] })
end

Tina4::Router.post("/api/data", middleware: [method(:log_request), method(:require_json)]) do |request, response|
  response.json({ created: true }, 201)
end
```

For a single middleware, pass a string. For multiple, pass an array. Each middleware runs in the order listed.

---

## 7. Route Groups with Shared Middleware

Groups apply middleware to every route inside them:

```ruby
# Public API -- counted by the global rate limiter (CORS comes from the server)
Tina4::Router.group("/api/public", middleware: [Tina4::RateLimiterMiddleware]) do

  get("/products") do |request, response|
    response.json({ products: [] })
  end

  get("/categories") do |request, response|
    response.json({ categories: [] })
  end

end

# Admin API -- auth required, IP restricted, logged
Tina4::Router.group("/api/admin", middleware: [method(:log_request), method(:ip_whitelist), method(:auth_middleware)]) do

  get("/users") do |request, response|
    response.json({ users: [] })
  end

  delete("/users/{id:int}") do |request, response|
    id = request.params["id"]
    response.json({ deleted: id })
  end

end
```

---

## 8. Middleware Execution Order

When you stack middleware, they execute from outer to inner -- like layers of an onion. The first middleware listed runs first on the way in and last on the way out.

Consider this setup:

```ruby
def middleware_a(request, response, next_handler)
  $stderr.puts "A: before"
  result = next_handler.call(request, response)
  $stderr.puts "A: after"
  result
end

def middleware_b(request, response, next_handler)
  $stderr.puts "B: before"
  result = next_handler.call(request, response)
  $stderr.puts "B: after"
  result
end

def middleware_c(request, response, next_handler)
  $stderr.puts "C: before"
  result = next_handler.call(request, response)
  $stderr.puts "C: after"
  result
end
```

```ruby
Tina4::Router.get("/api/test", middleware: [method(:middleware_a), method(:middleware_b), method(:middleware_c)]) do |request, response|
  $stderr.puts "Handler"
  response.json({ ok: true })
end
```

Server log output:

```
A: before
B: before
C: before
Handler
C: after
B: after
A: after
```

The request flows inward: A, B, C, Handler. The response flows outward: C, B, A.

---

## 9. Short-Circuiting

When middleware does not call `next_handler`, the chain stops. No subsequent middleware runs and the route handler is never called.

### Maintenance Mode

```ruby
def maintenance_mode(request, response, next_handler)
  is_maintenance = (ENV["MAINTENANCE_MODE"] || "false") == "true"

  if is_maintenance
    if request.path == "/health"
      return next_handler.call(request, response)
    end

    return response.json({
      error: "Service is undergoing maintenance",
      retry_after: 300
    }, 503)
  end

  next_handler.call(request, response)
end
```

---

## 10. Modifying Requests in Middleware

Middleware can add data to the request before passing it to the handler:

```ruby
def add_request_id(request, response, next_handler)
  request_id = SecureRandom.hex(8)
  request.request_id = request_id

  result = next_handler.call(request, response)

  response.header("X-Request-Id", request_id)

  result
end
```

---

## 11. Real-World Middleware Stack

Here is a realistic middleware setup for a production API:

```ruby
# src/routes/middleware.rb

def add_request_id(request, response, next_handler)
  request.request_id = SecureRandom.hex(8)
  result = next_handler.call(request, response)
  response.header("X-Request-Id", request.request_id)
  result
end

def log_request(request, response, next_handler)
  start = Process.clock_gettime(Process::CLOCK_MONOTONIC)
  $stderr.puts "[#{request.request_id}] #{request.method} #{request.path}"

  result = next_handler.call(request, response)

  duration = ((Process.clock_gettime(Process::CLOCK_MONOTONIC) - start) * 1000).round(2)
  $stderr.puts "[#{request.request_id}] Completed in #{duration}ms"

  result
end

def require_api_key(request, response, next_handler)
  api_key = request.headers["X-API-Key"] || ""
  valid_keys = (ENV["API_KEYS"] || "").split(",")

  unless valid_keys.include?(api_key)
    return response.json({
      error: "Invalid or missing API key",
      request_id: request.request_id
    }, 401)
  end

  next_handler.call(request, response)
end
```

```ruby
# src/routes/api.rb

Tina4::Router.group("/api/v1", middleware: [method(:add_request_id), method(:log_request), method(:require_api_key)]) do

  get("/products") do |request, response|
    response.json({ products: [
      { id: 1, name: "Widget", price: 9.99 },
      { id: 2, name: "Gadget", price: 19.99 }
    ]})
  end

end
```

---

## 12. Exercise: Build an API Key Middleware

Build a middleware called `validate_api_key` that:

1. Checks for an `X-API-Key` header on every request
2. Validates the key against a comma-separated list stored in the `API_KEYS` environment variable
3. If the key is missing, returns `401` with `{"error": "API key required"}`
4. If the key is invalid, returns `403` with `{"error": "Invalid API key"}`
5. If the key is valid, attaches the key to `request.user` (as `request.user["api_key"]`) and continues
6. Apply this middleware to a route group with at least two endpoints

### Setup

Add this to your `.env`:

```bash
API_KEYS=key-alpha-001,key-beta-002,key-gamma-003
```

### Test with:

```bash
# No API key -- should get 401
curl http://localhost:7147/api/partner/data

# Invalid API key -- should get 403
curl http://localhost:7147/api/partner/data \
  -H "X-API-Key: wrong-key"

# Valid API key -- should get 200
curl http://localhost:7147/api/partner/data \
  -H "X-API-Key: key-alpha-001"
```

---

## 13. Solution

Create `src/routes/api_key_middleware.rb`:

```ruby
def validate_api_key(request, response, next_handler)
  api_key = request.headers["X-API-Key"] || ""

  if api_key.empty?
    return response.json({ error: "API key required" }, 401)
  end

  valid_keys = (ENV["API_KEYS"] || "").split(",").map(&:strip)

  unless valid_keys.include?(api_key)
    return response.json({ error: "Invalid API key" }, 403)
  end

  request.user = { "api_key" => api_key }

  next_handler.call(request, response)
end

Tina4::Router.group("/api/partner", middleware: [method(:validate_api_key)]) do

  get("/data") do |request, response|
    response.json({
      authenticated_with: request.user["api_key"],
      data: [
        { id: 1, value: "alpha" },
        { id: 2, value: "beta" }
      ]
    })
  end

  get("/stats") do |request, response|
    response.json({
      authenticated_with: request.user["api_key"],
      stats: {
        total_requests: 1423,
        avg_response_ms: 42
      }
    })
  end

end
```

**Expected output -- no key:**

```json
{"error":"API key required"}
```

(Status: `401 Unauthorized`)

**Expected output -- valid key:**

```json
{
  "authenticated_with": "key-alpha-001",
  "data": [
    {"id": 1, "value": "alpha"},
    {"id": 2, "value": "beta"}
  ]
}
```

---

## 14. Gotchas

### 1. Middleware Must Be a Named Method

**Problem:** You pass an anonymous lambda as middleware and get an error.

**Cause:** Tina4 expects middleware to be referenced by a string name, not as an inline block. The string is resolved to a method at runtime.

**Fix:** Define your middleware as a named method: `def my_middleware(request, response, next_handler) ... end` and pass `"my_middleware"` as a string.

### 2. Forgetting to Return next_handler Result

**Problem:** Your middleware runs but the route handler never executes. The response is empty or a 500 error.

**Cause:** You called `next_handler.call(request, response)` but did not return the result.

**Fix:** Always return the result of `next_handler.call(request, response)`. Without the return, the middleware discards the response from the handler and returns `nil`.

### 3. Middleware Order Matters

**Problem:** Your logging middleware does not see the request ID, even though `add_request_id` is in the middleware list.

**Cause:** `log_request` runs before `add_request_id`. Middleware executes in the order listed.

**Fix:** Put `add_request_id` before `log_request` in the array: `[method(:add_request_id), method(:log_request)]`.

### 4. CORS Preflight Returns 404

**Problem:** The browser's preflight `OPTIONS` request gets a 404, but `GET` and `POST` work fine when tested with curl.

**Cause:** The request is not a real preflight. The server answers every `OPTIONS` that carries `Origin` or `Access-Control-Request-Method` with 204 itself; any other `OPTIONS` goes to the router, which answers 404 for a path it doesn't know.

**Fix:** Check the path exists for some method, and that the browser sends `Origin`. Set `TINA4_CORS_ORIGINS` in `.env` so the preflight is granted.

### 5. Rate Limiter and Preflight Requests

**Problem:** You expect every `POST` from the browser to count twice, once for its `OPTIONS` preflight.

**Cause:** It doesn't. A real CORS preflight (an `OPTIONS` with `Origin` and `Access-Control-Request-Method`) is answered before the global limiter runs, so it never counts. A bare `OPTIONS` without those headers does count.

**Fix:** Nothing to change. Size `TINA4_RATE_LIMIT` for the real requests a client makes.

### 6. Middleware File Not Auto-Loaded

**Problem:** You defined middleware in a file but get "method not found" when referencing it.

**Cause:** The file is not in `src/routes/`. Tina4 auto-loads all `.rb` files in `src/routes/`, but middleware defined outside that directory is not discovered.

**Fix:** Put your middleware methods in a file inside `src/routes/`, such as `src/routes/middleware.rb`.

### 7. Short-Circuiting Skips Cleanup Middleware

**Problem:** Your timing middleware logs the start time but never logs the completion time for blocked requests.

**Cause:** When an inner middleware short-circuits, the outer middleware's code after `next_handler.call` still runs. But if the short-circuiting middleware is listed before the timing middleware, the timing middleware never executes at all.

**Fix:** Put cleanup-dependent middleware (timing, logging) at the outermost layer.

---

## 15. Security

Every route you write is a door. Chapter 8 gave you locks. Chapter 9 gave you session keys. The first half of this chapter gave you guards. This section ties them together into a defence that works without thinking about it.

Tina4 ships secure by default. POST routes require authentication. CSRF tokens protect forms once you turn them on. Security headers harden every response. The framework does the boring security work so you focus on building features. But you need to understand what it does, and why, so you don't accidentally undo it.

---

### 1. Secure-by-Default Routing

Every POST, PUT, PATCH, and DELETE route requires a valid `Authorization: Bearer` token. No configuration needed. No method call to remember. The framework enforces this before your handler runs.

```ruby
Tina4::Router.post "/api/orders" do |request, response|
  # This handler ONLY runs if the request carries a valid Bearer token.
  # Without one, the framework returns 401 before your code executes.
  response.call({ created: true }, 201)
end
```

Test it without a token:

```bash
curl -X POST http://localhost:7147/api/orders \
  -H "Content-Type: application/json" \
  -d '{"product": "widget"}'
# 401 Unauthorized
```

Test it with a valid token:

```bash
curl -X POST http://localhost:7147/api/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9..." \
  -d '{"product": "widget"}'
# 201 Created
```

GET routes are public by default. Anyone can read. Writing requires proof of identity.

#### Making a Write Route Public

Some endpoints need to accept unauthenticated writes, such as webhooks, registration forms, and public contact forms. Chain `.no_auth`:

```ruby
Tina4::Router.post("/api/webhooks/stripe") do |request, response|
  # No token required. Stripe can POST here freely.
  response.call({ received: true })
end.no_auth
```

#### Protecting a GET Route

Admin dashboards, user profiles, account settings: some pages need protection even though they only read data. Chain `.secure`:

```ruby
Tina4::Router.get("/api/admin/users") do |request, response|
  # Requires a valid Bearer token, even though it's a GET.
  response.call({ users: [] })
end.secure
```

#### The Rule

| Method | Default | Override |
|--------|---------|----------|
| GET, HEAD, OPTIONS | Public | `.secure` to protect |
| POST, PUT, PATCH, DELETE | Auth required | `.no_auth` to open |

Two chainable methods. One rule. No surprises.

---

### 2. CSRF Protection

Cross-Site Request Forgery tricks a user's browser into submitting a form to your server. The browser sends cookies automatically, including session cookies. Without CSRF protection, an attacker's page can submit forms as your logged-in user.

Tina4 blocks this with form tokens.

#### How It Works

<div v-pre>

1. Your template renders a hidden token using `{{ form_token() }}`.
2. The browser submits the token with the form data.
3. The `CsrfMiddleware` validates the token before the route handler runs.
4. Invalid or missing tokens receive a `403 Forbidden` response.

</div>

#### The Template

```twig
<form method="POST" action="/api/profile">
    {{ form_token() }}
    <input type="text" name="name" placeholder="Your name">
    <button type="submit">Save</button>
</form>
```

<div v-pre>

The `{{ form_token() }}` call generates a hidden input field containing a signed JWT. The token is bound to the current session, so a token from one session cannot be used in another.

</div>

#### The Middleware

CSRF protection is off by default. Set `TINA4_CSRF=true` to turn it on; from then on every POST, PUT, PATCH, and DELETE request must include a valid form token. The middleware checks two places:

1. **Request body** - `request.body["formToken"]`
2. **Request header** - `X-Form-Token`

If the token is missing or invalid, the middleware returns 403 before your handler runs.

#### AJAX Requests

For JavaScript-driven forms, send the token as a header:

```javascript
// frond.min.js handles this automatically via saveForm()
// For manual AJAX, extract the token from the hidden field:
const token = document.querySelector('input[name="formToken"]').value;

fetch("/api/profile", {
    method: "POST",
    headers: {
        "Content-Type": "application/json",
        "X-Form-Token": token
    },
    body: JSON.stringify({ name: "Alice" })
});
```

#### Tokens in Query Strings: Blocked

Tokens must never appear in URLs. Query strings are logged in server access logs, browser history, and referrer headers. A token in the URL is a token anyone can steal.

Tina4 rejects any request that carries `formToken` in the query string and logs a warning:

```
CSRF token found in query string - rejected for security.
Use POST body or X-Form-Token header instead.
```

#### Skipping CSRF Validation

Three scenarios skip CSRF checks automatically:

1. **GET, HEAD, OPTIONS** - Safe methods don't modify state.
2. **Requests with a valid Bearer token, or the API key as Bearer** - API clients authenticate with a credential on every call, not cookies. CSRF only matters for cookie-based sessions. The scheme is matched in any case (`bearer`, `BEARER`), but the value must be exact: a Bearer value with spaces around it, or a wrong key, earns no exemption, and the form token is still checked.
3. **Routes with `.no_csrf`** - the explicit opt-out for server-to-server endpoints (webhooks, payment callbacks) that carry no browser session and so have no cross-site-forgery surface.

`.no_auth` does **not** skip CSRF. It drops the identity requirement (who), not the origin check (did our own form send this). So a public contact or sign-up form marked `.no_auth` still renders `{{ form_token() }}` and stays protected against cross-site posts - a public form can be both open to anonymous visitors and CSRF-safe. Reach for `.no_csrf` only when there is genuinely no browser form behind the write.

#### Turning CSRF On

CSRF stays off until you turn it on. Turn it on for anything a browser can reach:

```bash
TINA4_CSRF=true
```

The cost is one hidden field per form. The protection is worth it. `TINA4_CSRF=false` turns it off again. Leave it off only for internal microservices behind a firewall, where no browser ever touches the API.

---

### 3. Session-Bound Tokens

A form token alone prevents cross-site forgery. But what if someone steals a token from a form? Session binding stops them.

<div v-pre>

When `{{ form_token() }}` generates a token, it embeds the current session ID in the JWT payload. The CSRF middleware checks that the session ID in the token matches the session ID of the request. A token stolen from one session cannot be replayed in another.

</div>

This happens automatically. No configuration. No extra code.

#### How Stolen Tokens Fail

1. Attacker visits your site, gets a form token for session `abc-123`.
2. Attacker sends that token from their own session `xyz-789`.
3. The middleware compares: `abc-123 != xyz-789`, rejected with 403.

The token is cryptographically valid. But it belongs to the wrong session. The binding catches it.

#### Visitors Without a Session

A first-time visitor on a public contact form has no session yet, and from 3.13.171 Tina4 won't store one just to bind a token. When `form_token()` renders for that visitor, the framework sets a `tina4_csrf` cookie instead: a random value signed with `TINA4_SECRET`, sent `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` on HTTPS, and kept only until the browser closes. The token carries a keyed hash of that value, never the value itself.

When the form posts back, the CSRF middleware checks the cookie's signature and that its value matches the token. A missing cookie, a cookie that's been altered or one belonging to another visitor gets the same 403 `CSRF_INVALID`. Nothing lands in the session store, so a busy public page no longer writes one session per visitor. A visitor who blocks cookies can't submit an anonymous form, just as they couldn't with a session.

If the visitor already has a session, the token stays bound to it and no `tina4_csrf` cookie is sent.

A page that issues that cookie belongs to one visitor, so it's never cached. The response goes out with `Cache-Control: no-store`, replacing any `Cache-Control` the route set, and the response cache refuses to store it even on a cached route. Otherwise the next visitor would get the first visitor's token and a 403 on submit.

---

### 4. Security Headers

Every response from Tina4 carries security headers. The `SecurityHeadersMiddleware` injects them before the response reaches the browser. No opt-in required.

| Header | Default Value | Purpose |
|--------|---------------|---------|
| `X-Frame-Options` | `SAMEORIGIN` | Prevents clickjacking, so your pages cannot be embedded in iframes on other domains. |
| `X-Content-Type-Options` | `nosniff` | Stops browsers from guessing content types. A script is a script, not HTML. |
| `Content-Security-Policy` | `default-src 'self'` | Controls which resources the browser loads. Blocks inline scripts from injected HTML. |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limits referrer data sent to external sites. Protects internal URLs from leaking. |
| `X-XSS-Protection` | `0` | Disabled. Modern CSP replaces this legacy header. Keeping it on can introduce vulnerabilities. |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` | Disables browser APIs your app does not need. |
| `Cross-Origin-Opener-Policy` | `same-origin-allow-popups` | Cuts the window link to a cross-origin opener. Popups the page opens (OAuth, payments) can still post back. Set with `TINA4_COOP`. |

#### HSTS: Enforcing HTTPS

Strict Transport Security tells the browser to always use HTTPS. Disabled by default (it breaks local development on HTTP). Enable it in production:

```bash
TINA4_HSTS=31536000
```

This sets a one-year HSTS policy with `includeSubDomains`. Once a browser sees this header, it refuses to connect over HTTP, even if the user types `http://`.

#### Cross-Origin Isolation - COEP (opt-in)

`SharedArrayBuffer` and WebAssembly threads only switch on in a page the browser treats as cross-origin isolated. Two headers get it there: `Cross-Origin-Opener-Policy: same-origin` and a `Cross-Origin-Embedder-Policy`. Tina4 won't send the second one until you ask, because the browser will then refuse every cross-origin image, script or frame that hasn't agreed to be embedded.

```bash
TINA4_COOP=same-origin
TINA4_COEP=require-corp     # or credentialless
```

| `TINA4_COEP` | What the browser will do |
|---|---|
| _(unset or blank)_ | No header. Cross-origin resources load as they always did. |
| `require-corp` | Load a cross-origin resource only if it sends `Cross-Origin-Resource-Policy` or passes CORS. |
| `credentialless` | Load cross-origin resources without cookies, unless they pass CORS. |
| `unsafe-none` | Sent as written. The browser behaves as if there were no header. |

If the value is anything else, the server sends no header and logs one warning that names the value and the three that work. Every request is still served. A browser reads a value it doesn't recognise as `unsafe-none`, so sending it would only make the page look isolated when it isn't. A route that sets `Cross-Origin-Embedder-Policy` itself keeps its own value.

Open the browser console and check `window.crossOriginIsolated`: it reads `true` once both headers are in place.

#### Customising Headers

Override any header via environment variables:

```bash
TINA4_FRAME_OPTIONS=DENY
TINA4_CSP=default-src 'self'; script-src 'self' https://cdn.example.com
TINA4_REFERRER_POLICY=no-referrer
TINA4_PERMISSIONS_POLICY=camera=(), microphone=(), geolocation=(), payment=()
```

---

### 5. SameSite Cookies

Session cookies control who can send them. The `SameSite` attribute tells the browser when to include the cookie in requests.

| Value | Behaviour |
|-------|-----------|
| `Strict` | Cookie sent only on same-site requests. Even clicking a link from email to your site won't include the cookie. The user must navigate directly. |
| `Lax` | Cookie sent on same-site requests and top-level navigations (clicking a link). Not sent on cross-site AJAX or form POSTs from other domains. |
| `None` | Cookie sent on all requests, including cross-site. Requires `Secure` flag (HTTPS only). |

Tina4 defaults to `Lax`. This blocks cross-site form submissions (CSRF) while allowing normal link navigation. Users click a link to your site from an email and they stay logged in. An attacker's page submits a hidden form, and the cookie is withheld.

For most applications, `Lax` is the right choice. Change it only if you understand the trade-offs.

---

### 6. Login Flow: Complete Example

Authentication, sessions, tokens, and security converge in the login flow. Here is a complete implementation.

#### The Login Route

```ruby
Tina4::Router.post("/api/login") do |request, response|
  email = request.body["email"].to_s.strip
  password = request.body["password"].to_s.strip

  if email.empty? || password.empty?
    next response.call({ error: "Email and password required" }, 400)
  end

  # Look up user (replace with your database query)
  user = db.fetch_one(
    "SELECT id, email, password_hash, role FROM users WHERE email = ?",
    [email]
  )

  if user.nil?
    next response.call({ error: "Invalid credentials" }, 401)
  end

  # Verify password
  unless Tina4::Auth.check_password(password, user["password_hash"])
    next response.call({ error: "Invalid credentials" }, 401)
  end

  # Generate token with user claims
  token = Tina4::Auth.get_token(
    { sub: user["id"], email: user["email"], role: user["role"] }
  )

  # New session id first: the id the browser had before signing in
  # must not open the signed-in session
  request.session.regenerate

  # Store user in session
  request.session["user_id"] = user["id"]
  request.session["email"] = user["email"]
  request.session["role"] = user["role"]
  request.session.save

  response.call({ token: token, user: { id: user["id"], email: user["email"] } })
end.no_auth
```

The `.no_auth` chain opens this route to unauthenticated requests. The handler validates credentials and issues a token. The session stores the user identity for server-side lookups.

#### The Login Form

```twig
{% extends "base.twig" %}
{% block content %}
<div class="container mt-5" style="max-width: 400px;">
    <h2>Login</h2>
    <form id="loginForm">
        {{ form_token() }}
        <div class="mb-3">
            <label for="email">Email</label>
            <input type="email" name="email" id="email" class="form-control"
                   placeholder="you@example.com" required>
        </div>
        <div class="mb-3">
            <label for="password">Password</label>
            <input type="password" name="password" id="password" class="form-control"
                   placeholder="Your password" required>
        </div>
        <button type="button" class="btn btn-primary w-100"
                onclick="saveForm('loginForm', '/api/login', 'loginMsg', handleLogin)">
            Sign In
        </button>
        <div id="loginMsg" class="mt-3"></div>
    </form>
</div>

<script>
function handleLogin(result) {
    if (result.token) {
        localStorage.setItem("token", result.token);
        window.location.href = "/dashboard";
    }
}
</script>
{% endblock %}
```

#### Protected Pages: Checking the Session

```ruby
Tina4::Router.get "/dashboard" do |request, response|
  user_id = request.session["user_id"]

  if user_id.nil?
    next response.redirect("/login")
  end

  response.render("dashboard.twig", {
    email: request.session["email"],
    role: request.session["role"]
  })
end
```

#### Logout: Destroying the Session

```ruby
Tina4::Router.post("/api/logout") do |request, response|
  request.session.destroy
  response.call({ logged_out: true })
end.no_auth
```

---

### 7. Handling Expired Sessions

Sessions expire. Tokens expire. The user clicks a link and finds themselves staring at a broken page or a cryptic error. A good security implementation handles expiry gracefully.

#### The Pattern: Redirect to Login, Then Back

When a session expires mid-use, the user should:

1. See a login page, not an error.
2. Log in again.
3. Land on the page they were trying to reach, not the home page.

```ruby
require "cgi"

Tina4::Router.get "/account/settings" do |request, response|
  user_id = request.session["user_id"]

  if user_id.nil?
    # Remember where they wanted to go
    return_url = CGI.escape(request.url)
    next response.redirect("/login?redirect=#{return_url}")
  end

  response.render("settings.twig", { user_id: user_id })
end
```

The login handler reads the `redirect` parameter after successful authentication:

```ruby
Tina4::Router.post("/api/login") do |request, response|
  # ... validate credentials ...

  redirect_url = request.query["redirect"] || "/dashboard"

  response.call({
    token: token,
    redirect: redirect_url
  })
end.no_auth
```

The login form JavaScript redirects to the saved URL:

```javascript
function handleLogin(result) {
    if (result.token) {
        localStorage.setItem("token", result.token);
        window.location.href = result.redirect || "/dashboard";
    }
}
```

#### Token Refresh

Tokens expire after the configured lifetime: `TINA4_TOKEN_EXPIRES_IN`, then the older `TINA4_TOKEN_LIMIT`, then 60 minutes. When a form token in the body authenticates a request, the response hands back that same token in a `FreshToken` header, with the expiry it arrived with, and `frond.min.js` sends it as `Authorization: Bearer` from then on. It isn't re-signed with a new lifetime: to extend a session, call `Tina4::Auth.refresh_token` from your own route.

For custom AJAX code, read the header yourself:

```javascript
const res = await fetch("/api/data", {
    headers: { "Authorization": "Bearer " + localStorage.getItem("token") }
});

const freshToken = res.headers.get("FreshToken");
if (freshToken) {
    localStorage.setItem("token", freshToken);
}
```

---

### 8. Rate Limiting

Brute-force login attempts. Credential stuffing. API abuse. Rate limiting stops all of them.

Tina4 includes a token-bucket rate limiter that tracks requests per client address. Setting `TINA4_RATE_LIMIT` switches it on at boot:

```bash
TINA4_RATE_LIMIT=100
TINA4_RATE_WINDOW=60
```

A burst of one hundred requests per address, refilled over sixty seconds. Run out and the server returns `429 Too Many Requests` with headers telling the client when to retry:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1767225645
Retry-After: 1
```

`X-RateLimit-Reset` is the Unix time the bucket will be full again. The global limiter runs before route matching and the auth gate, so failed sign-ins count. That makes it the limiter for slowing down password guessing. For login routes, you can add a stricter limit of your own on top:

```ruby
LOGIN_LIMITER = Tina4::RateLimiter.new(limit: 5, window: 60) # 5 attempts per 60 seconds

class LoginRateLimit
  def self.before_rate_check(request, response)
    LOGIN_LIMITER.apply(request.ip, response) # writes the 429 when the bucket is empty
    [request, response]
  end
end

Tina4::Router.post("/api/login") do |request, response|
  # ... login logic ...
end.no_auth.middleware(LoginRateLimit)
```

---

### 9. CORS and Credentials

When your frontend runs on a different origin than your API (common in development), CORS controls whether the browser sends cookies and auth headers.

Tina4 reads the CORS settings once, when the app starts. Credentials are off by default; turning them on needs the exact origins:

```bash
TINA4_CORS_ORIGINS=http://localhost:3000
TINA4_CORS_CREDENTIALS=true
```

Two rules to remember:

1. **`TINA4_CORS_ORIGINS=*` with `TINA4_CORS_CREDENTIALS=true` stops the app at startup.** The Fetch Standard refuses that pair, so Tina4 won't start with it, and the error names both settings. List your actual origins, or leave credentials off.

2. **Cookies need `SameSite=None; Secure`** for true cross-origin requests. If your API is on `api.example.com` and your frontend is on `app.example.com`, the default `Lax` cookie works because they share the same registrable domain. Different domains need `SameSite=None`.

Production CORS:

```bash
TINA4_CORS_ORIGINS=https://app.example.com,https://admin.example.com
TINA4_CORS_CREDENTIALS=true
```

---

### 10. Security Checklist

Before you deploy, verify:

- [ ] `TINA4_SECRET` is set to a long, random string, not the default.
- [ ] `TINA4_DEBUG=false` in production.
- [ ] `TINA4_HSTS=31536000` if serving over HTTPS.
- [ ] `TINA4_CORS_ORIGINS` lists your actual domains, not `*`.
- [ ] `TINA4_CSRF=true` for any browser-facing application (CSRF is off by default).
- [ ] Login route uses `.no_auth` and validates credentials before issuing tokens.
- [ ] Sign-in calls `request.session.regenerate` before storing the user, so the id the browser had before sign-in can't open the signed-in session.
- [ ] Passwords are hashed with `Tina4::Auth.hash_password()`, never stored in plain text.
- [ ] File uploads are validated and size-limited (`TINA4_MAX_UPLOAD_SIZE`).
- [ ] `TINA4_RATE_LIMIT` is set, so the global limiter counts every request, failed sign-ins included. With several Puma workers, `TINA4_RATE_LIMIT_URL` points at Redis or Valkey.
- [ ] Expired sessions redirect to login with a return URL.

---

### Gotchas

#### 1. "My POST route returns 401 but I didn't add auth"

**Cause:** Tina4 requires authentication on all write routes by default.

**Fix:** Chain `.no_auth` onto the route definition if the endpoint should be public. Otherwise, send a valid Bearer token with the request.

#### 2. "CSRF validation fails on AJAX requests"

**Cause:** The form token is not included in the request.

**Fix:** Send the token as an `X-Form-Token` header. If using `frond.min.js`, call `saveForm()`, which handles tokens automatically.

#### 3. "I disabled CSRF but forms still fail"

**Cause:** The route still requires Bearer auth (separate from CSRF). CSRF and auth are independent checks.

**Fix:** Either send a Bearer token or chain `.no_auth` onto the route.

#### 4. "My Content-Security-Policy blocks inline scripts"

**Cause:** The default CSP is `default-src 'self'`, which blocks inline `<script>` tags and `onclick` handlers.

**Fix:** Move scripts to external `.js` files (the right approach) or relax the CSP:

```bash
TINA4_CSP=default-src 'self'; script-src 'self' 'unsafe-inline'
```

Prefer external scripts. Inline scripts are an XSS vector.

#### 5. "User stays logged in after session expires"

**Cause:** The frontend stores a JWT in localStorage. The token is still valid even after the session is destroyed server-side.

**Fix:** Check the session on every page load. If the session is gone, redirect to login regardless of the token. Tokens authenticate API calls; sessions track server-side state. Both must be valid.

---

### Exercise: Secure Contact Form

Build a public contact form that:

1. Does not require login (`.no_auth`).
<div v-pre>

2. Validates CSRF tokens (form includes `{{ form_token() }}`).
3. Rate-limits submissions to 3 per minute per IP.
4. Stores messages in the database.
5. Returns a success message.

</div>

#### Solution

```ruby
# src/routes/contact.rb

Tina4::Router.get "/contact" do |request, response|
  response.render("contact.twig", { title: "Contact Us" })
end

Tina4::Router.post("/api/contact") do |request, response|
  name = request.body["name"].to_s.strip
  email = request.body["email"].to_s.strip
  message = request.body["message"].to_s.strip

  if name.empty? || email.empty? || message.empty?
    next response.call({ error: "All fields are required" }, 400)
  end

  db.insert("contact_messages", {
    name: name,
    email: email,
    message: message
  })

  response.call({ success: true, message: "Thank you for your message" })
end.no_auth
```

```twig
{# src/templates/contact.twig #}
{% extends "base.twig" %}
{% block title %}Contact Us{% endblock %}
{% block content %}
<div class="container mt-5" style="max-width: 500px;">
    <h2>{{ title }}</h2>
    <form id="contactForm">
        {{ form_token() }}
        <div class="mb-3">
            <label for="name">Name</label>
            <input type="text" name="name" id="name" class="form-control"
                   placeholder="Jane Smith" required>
        </div>
        <div class="mb-3">
            <label for="email">Email</label>
            <input type="email" name="email" id="email" class="form-control"
                   placeholder="jane@example.com" required>
        </div>
        <div class="mb-3">
            <label for="message">Message</label>
            <textarea name="message" id="message" class="form-control" rows="4"
                      placeholder="How can we help?" required></textarea>
        </div>
        <button type="button" class="btn btn-primary"
                onclick="saveForm('contactForm', '/api/contact', 'contactMsg')">
            Send Message
        </button>
        <div id="contactMsg" class="mt-3"></div>
    </form>
</div>
{% endblock %}
```

The form is public. The CSRF token is present. The `.no_auth` chain opens the route. The middleware validates the token. The database stores the message. The user sees confirmation.

Five moving parts. Zero security holes. The framework handles the rest.
