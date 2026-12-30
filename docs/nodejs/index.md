# Tina4 Node.js - Quick Reference

::: tip 🔥 Hot Tips

* Routes go in `src/routes/`, templates in `src/templates/`, static files in `src/public/`
* GET routes are public by default; POST/PUT/PATCH/DELETE require a token
* Return an object from `res.json()` and the framework sets `application/json`
* Use `tina4 serve` to launch the dev server on port 7148
* Node.js 22+ required (uses built-in `node:sqlite`)
:::

[Installation](index.md#installation) • [Static Websites](index.md#static-websites) • [Routing](index.md#basic-routing) • [Middleware](index.md#middleware) • [Templates](index.md#templates) • [Sessions](index.md#session-handling) • [SCSS](index.md#scss-stylesheets) • [Environments](index.md#environments) • [Authentication](index.md#authentication) • [Forms & Tokens](index.md#html-forms-and-tokens) • [AJAX](index.md#ajax) • [OpenAPI](index.md#swagger) • [Databases](index.md#databases) • [Database Results](index.md#database-results) • [Graph](index.md#graph) • [Migrations](index.md#migrations) • [ORM](index.md#orm) • [CRUD](index.md#crud) • [REST Client](index.md#consuming-rest-apis) • [Testing](index.md#inline-testing) • [Services](index.md#services) • [Websockets](index.md#websockets) • [Queues](index.md#queues) • [WSDL](index.md#wsdl) • [GraphQL](index.md#graphql) • [Localization](index.md#localization) • [HTML Builder](index.md#html-builder) • [Events](index.md#events) • [Logging](index.md#logging) • [Cache](index.md#response-cache) • [Health](index.md#health) • [DI Container](index.md#container) • [Error Overlay](index.md#error-overlay) • [Dev Admin](index.md#dev-admin) • [CLI](index.md#cli) • [MCP Server](index.md#mcp) • [FakeData](index.md#fakedata)

### Installation <a href="#installation" id="installation"></a>

The server starts and your browser shows the result.

```bash
# Install the tina4 CLI once. Windows: irm https://tina4.com/install.ps1 | iex
curl -fsSL https://tina4.com/install.sh | sh

tina4 init nodejs my-app
cd my-app
tina4 serve
```

The dev server runs at `http://localhost:7148`. One dependency. No `node-gyp`. No native binaries. SQLite uses Node's built-in `node:sqlite` module.

### Static Websites <a href="#static-websites" id="static-websites"></a>

Put `.html` files in `src/templates/` and assets in `src/public/`. The framework serves them without additional configuration.

```html
<!-- src/templates/index.html -->
<h1>Hello Static World</h1>
```

```typescript
import { Router } from "tina4-nodejs";

Router.get("/", async (req, res) => {
    return res.html("index.html");
});
```

[More details](04-templates.md) on static website routing.

### Basic Routing <a href="#basic-routing" id="basic-routing"></a>

The `Router` class maps requests to your code. Define a path. Write a handler. The framework does the rest.

```typescript
import { Router } from "tina4-nodejs";

Router.get("/hello", async (req, res) => {
    return res.json({ message: "Hello, World!" });
});

Router.post("/products", async (req, res) => {
    return res.status(201).json({ name: req.body.name });
});
```

Path parameters use curly braces. Add a type to enforce validation:

```typescript
Router.get("/products/{id:int}", async (req, res) => {
    const id = req.params.id; // number, not string
    return res.json({ product_id: id });
});
```

Group routes that share a prefix. The framework prepends the path:

```typescript
Router.group("/api/v1", (group) => {
    group.get("/users", async (req, res) => {
        return res.json({ users: [] });
    });
    group.post("/users", async (req, res) => {
        return res.status(201).json({ created: true });
    });
});
```

Redirect after a POST:

```typescript
Router.post("/register", async (req, res) => {
    return res.redirect("/welcome");
});
```

### Middleware <a href="#middleware" id="middleware"></a>

Middleware sits between the request and your handler. It runs before, after, or both.

Function-based middleware receives `req`, `res`, and `next`. Call `next()` to continue. Skip it to block the request.

```typescript
import { Router } from "tina4-nodejs";

function requireApiKey(req, res, next) {
    const key = req.headers["x-api-key"] ?? "";
    if (key !== "my-secret-key") {
        return res.status(401).json({ error: "Invalid API key" });
    }
    next();
}

Router.get("/api/secret", async (req, res) => {
    return res.json({ secret: "The answer is 42" });
}, [requireApiKey]);
```

Class-based middleware uses naming conventions. Methods starting with `before` run before the handler. Methods starting with `after` run after it. Register them with `Router.use()`:

```typescript
import { Router, CorsMiddleware, RequestLogger } from "tina4-nodejs";

Router.use(CorsMiddleware);
Router.use(RequestLogger);
```

Apply middleware to a group and every route inside inherits it:

```typescript
Router.group("/api/admin", (group) => {
    group.get("/dashboard", async (req, res) => {
        return res.json({ page: "admin dashboard" });
    });
}, [requireAuth]);
```

### Template Rendering <a href="#templates" id="templates"></a>

Place `.html` files in `src/templates/` and static assets in `src/public/`. The Frond engine reads your template, fills in the variables, and delivers clean HTML.

```html
<!-- src/templates/welcome.html -->
<h1>Hello, {{ name }}!</h1>
```

```typescript
import { Router } from "tina4-nodejs";

Router.get("/welcome", async (req, res) => {
    return res.html("welcome.html", { name: "Alice" });
});
```

Frond supports Twig-compatible syntax: loops, conditionals, extends, blocks, includes, and filters. Zero dependencies. Built from scratch.

### Sessions <a href="#session-handling" id="session-handling"></a>

The default session handler stores data on the file system. Override `TINA4_SESSION_BACKEND` in `.env` to switch backends.

The value is the backend name, not a class name, and it is normalised: leading or
trailing spaces and capitals are fine, so `` Redis `` resolves.

An unrecognised value RAISES at startup, naming the bad value and the valid ones.
It used to fall back to the file backend silently, which meant a typo produced a
running app writing sessions to local disk while you believed they were in Redis:
nothing logged, nothing failed, and the symptom only surfaced later as users being
logged out whenever a request landed on another instance. Leaving
`TINA4_SESSION_BACKEND` unset, or setting it to an empty value, still gives you the
file default.

| Value            | Backend     | Connection settings            |
| ---------------- | ----------- | ------------------------------ |
| `file` (default) | File system | No extra config                |
| `redis`          | Redis       | `TINA4_SESSION_REDIS_HOST`     |
| `valkey`         | Valkey      | `TINA4_SESSION_VALKEY_HOST`    |
| `mongodb`        | MongoDB     | `TINA4_SESSION_MONGO_URI`      |
| `database`       | Your ORM DB | `TINA4_DATABASE_URL`           |

```bash
TINA4_SESSION_BACKEND=redis
TINA4_SESSION_REDIS_HOST=localhost
TINA4_SESSION_REDIS_PORT=6379
```

A MongoDB server that needs a login only takes credentials through the official driver: `npm install mongodb`. Sign-in routes call `req.session.regenerate()` before storing who the user is, and `req.session.destroy()` signs them out. `TINA4_SESSION_TTL` (default 3600 seconds) counts from the last request; `0` never expires.

```typescript
import { Router } from "tina4-nodejs";

Router.get("/session/set", async (req, res) => {
    req.session.set("name", "Joe");
    req.session.set("info", { items: ["one", "two", "three"] });
    return res.json({ message: "Session set!" });
});

Router.get("/session/get", async (req, res) => {
    const name = req.session.get("name");
    const info = req.session.get("info");
    return res.json({ name, info });
});

Router.get("/session/clear", async (req, res) => {
    req.session.delete("name");
    return res.json({ message: "Session key removed!" });
});
```

### SCSS Stylesheets <a href="#scss-stylesheets" id="scss-stylesheets"></a>

Drop `.scss` files in `src/scss/`. The framework compiles them to `src/public/css/` automatically.

```scss
// src/scss/main.scss
$primary: #2c3e50;
body {
  background: $primary;
  color: white;
}
```

Reference the compiled file from your templates:

```html
<link rel="stylesheet" href="/css/main.css">
```

[More details](17-frontend.md) on CSS and SCSS.

### Environments <a href="#environments" id="environments"></a>

The `.env` file holds your project configuration. The framework reads it at startup.

```bash
TINA4_DEBUG=true
TINA4_PORT=7148
TINA4_DATABASE_URL=sqlite:///data/app.db
TINA4_LOG_LEVEL=ALL
TINA4_API_KEY=ABC1234
```

```typescript
const apiKey = process.env.TINA4_API_KEY ?? "ABC1234";
```

Access env vars programmatically:

```typescript
import { loadEnv, getEnv, hasEnv, requireEnv, isTruthy } from "tina4-nodejs";

loadEnv();                           // Load .env file (auto on server start)
getEnv("TINA4_DATABASE_URL");              // Get value or undefined
getEnv("PORT", "7148");              // Get value with default
hasEnv("TINA4_DEBUG");               // true if set
requireEnv("TINA4_DATABASE_URL");          // Throws if missing
isTruthy(getEnv("TINA4_DEBUG"));     // true for "true", "1", "yes"
```

### Authentication <a href="#authentication" id="authentication"></a>

POST, PUT, PATCH, and DELETE routes require a bearer token by default. GET routes are public unless you mark them otherwise.

Use JSDoc annotations to control access. `@noauth` makes any route public. `@secured` protects a GET route:

```typescript
import { Router } from "tina4-nodejs";

/**
 * @noauth
 */
Router.post("/api/login", async (req, res) => {
    const token = Auth.getToken({ user_id: 42 }, secret);
    return res.json({ token });
});

/**
 * @secured
 */
Router.get("/api/profile", async (req, res) => {
    return res.json({ user: req.user });
});
```

Chain `.secure()` on any route for inline protection. Chain `.cache()` to cache responses:

```typescript
Router.get("/api/account", async (req, res) => {
    return res.json({ account: req.user });
}).secure().cache();
```

Guard a route by role or permission with the chainable `.role()` and `.can()`. Both read the verified `roles` and `permissions` claims from the signed token. A missing token returns 401, a valid token without the role or permission returns 403.

```typescript
Router.get("/admin/stats", async (req, res) => {
    return res.json({ active_users: 42 });
}).role("admin");

Router.delete("/api/posts/:id", async (req, res) => {
    return res.json({ deleted: true });
}).can("posts.delete");
```

A guard keeps working when the route is also marked `.noAuth()`, in either order. With `TINA4_API_KEY` set, a server-to-server client can send `Authorization: Bearer <key>`: secured routes open to it with no user attached, and `.role()`/`.can()` routes answer 403. A Bearer token that fails verification is a 401, even when the session would have signed the request in.

### HTML Forms and Tokens <a href="#html-forms-and-tokens" id="html-forms-and-tokens"></a>

Tina4 embeds a CSRF form token into every POST form. The framework validates it on submission.

```html
<!-- src/templates/register.html -->
<form method="POST" action="/register">
    {{ form_token("Register" ~ random()) }}
    <input name="email" type="email">
    <button>Save</button>
</form>
```

```typescript
import { Router } from "tina4-nodejs";

/**
 * @noauth
 */
Router.post("/register", async (req, res) => {
    const email = req.body.email;
    // token validated automatically - proceed with form data
    return res.redirect("/welcome");
});
```

[More details](03-request-response.md) on form tokens, file uploads, error handling, and disabling auth.

### AJAX and frond.js <a href="#ajax" id="ajax"></a>

Tina4 ships with frond.js, a small zero-dependency JavaScript library for AJAX calls, form submissions, and real-time WebSocket connections.

```html
<script src="/frond.js"></script>

<script>
frond.get("/api/users", (data) => {
    console.log(data);
});

frond.post("/api/save", { name: "Alice" }, (data) => {
    console.log(data);
});
</script>
```

[More details](https://github.com/tina4stack/tina4-documentation/blob/main/general/frond.md) on available features.

### OpenAPI and Swagger UI <a href="#swagger" id="swagger"></a>

Add JSDoc annotations to your routes. Visit `http://localhost:7148/swagger`. Your API documentation appears, interactive and ready to share.

```typescript
import { Router } from "tina4-nodejs";

/**
 * List all products
 * @description Returns all products in the catalog
 * @tags Products
 */
Router.get("/api/products", async (req, res) => {
    return res.json({ products: [] });
});
```

Swagger runs when `TINA4_DEBUG=true`. Set `TINA4_SWAGGER_ENABLED=true` in `.env` to expose it in production. The raw spec lives at `/swagger/openapi.json`, standard OpenAPI 3.0, compatible with every tool in the OpenAPI world.

### Databases <a href="#databases" id="databases"></a>

Tina4 defaults to SQLite at `data/app.db`. Set `TINA4_DATABASE_URL` in `.env` to switch engines. The API stays identical across SQLite, PostgreSQL, MySQL, SQL Server, and Firebird.

```bash
# PostgreSQL
TINA4_DATABASE_URL=postgres://localhost:5432/myapp
# MySQL
TINA4_DATABASE_URL=mysql://localhost:3306/myapp
```

Access the connection from any route. The database speaks whichever dialect the engine understands:

```typescript
import { Database } from "tina4-nodejs";

const db = await Database.getConnection();
const result = await db.fetch("SELECT * FROM users LIMIT 10");
```

Follow the links for more on [Available Connections](05-database.md), [Core Methods](05-database.md), [Usage](05-database.md) and [Full transaction control](05-database.md).

### Database Results <a href="#database-results" id="database-results"></a>

```typescript
import { Database } from "tina4-nodejs";

const db = await Database.getConnection();
const result = await db.fetch("SELECT * FROM test_record ORDER BY id", 3, 1);

const array     = result.toArray();
const paginated = result.toPaginate();
const csvData   = result.toCsv();
const jsonData  = result.toJson();
```

Looking at detailed [Usage](05-database.md) will deepen your understanding.

### Graph <a href="#graph" id="graph"></a>

Graph engines work exactly like databases: one URL-selected factory, one portable node and edge surface, and a driver that loads only when you use it. The scheme picks the engine (Ultipa, Neo4j, Memgraph, or ArangoDB). Every call is async.

```typescript
import { GraphDatabase } from "tina4-nodejs/orm";

const graph = await GraphDatabase.create("ultipa://localhost:60061/mygraph");

const alice = await graph.addNode("Person", { name: "Alice" });
const bob = await graph.addNode("Person", { name: "Bob" });
await graph.addEdge(alice.id, bob.id, "KNOWS", { since: 2020 });
```

Follow the link for more on the [Graph data layer](graph-databases.md).

### Migrations <a href="#migrations" id="migrations"></a>

Generate a timestamped migration file. Write your SQL. Run it. The framework tracks what has run.

```bash
tina4 generate migration create_users_table
```

```sql
-- UP
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

-- DOWN
DROP TABLE users;
```

```bash
tina4 migrate
```

Roll back with `tina4 migrate:rollback`. Check status with `tina4 migrate:status`. Each migration has UP and DOWN sections, so every change is reversible.

### ORM <a href="#orm" id="orm"></a>

ORM models live in `src/orm/`. Each file maps a class to a table. Define fields, types, and constraints. The ORM handles the rest.

```typescript
import { BaseModel } from "tina4-nodejs/orm";

export class User extends BaseModel {
    static tableName = "users";
    static fields = {
        id:    { type: "integer", primaryKey: true, autoIncrement: true },
        name:  { type: "string", required: true },
        email: { type: "string", required: true },
    };

    id!: number;
    name!: string;
    email!: string;
}
```

Property names are `camelCase`. Column names are `snake_case`. Tina4 converts between them automatically.

```typescript
// Create
const user = new User();
user.name  = "Alice";
user.email = "alice@example.com";
await user.save();

// Read
const found = await User.findById(1);

// Delete
await found.delete();
```

ORM covers more ground than this snippet shows. Study the [Advanced Detail](06-orm.md) to get the full value.

### CRUD <a href="#crud" id="crud"></a>

The CLI generates a full CRUD route file from your model. One command wires up all five REST endpoints:

```bash
tina4 generate crud User
```

This creates the model and migration plus an admin page route at `src/routes/admin/users/get.ts` (`user` is a SQL reserved word, so the table is `users`), which registers the AutoCrud REST routes for the model. Route discovery loads files named after an HTTP method (`get.ts`, `post.ts`, ...), so the generated file needs no import. Model, routes, and migration, all connected, ready to serve.

```typescript
Router.get("/users/dashboard", async (req, res) => {
    const users = await User.select("id, name, email");
    return res.html("users/dashboard.html", { crud: users.toCrud(req) });
});
```

[More details](19-scaffolding.md) on how CRUD generates its files and where they live.

### Consuming REST APIs <a href="#consuming-rest-apis" id="consuming-rest-apis"></a>

```typescript
import { Api } from "tina4-nodejs";

const api = new Api("https://api.example.com", { authHeader: "Bearer xyz" });
const result = await api.get("/users/42");
console.log(result.body);

// POST with a payload
const created = await api.post("/users", { name: "Alice" });
console.log(created.body);
```

[More details](21-api-client.md) on sending POST data, authorization headers, and other controls for outbound API requests.

### Inline Testing <a href="#inline-testing" id="inline-testing"></a>

```typescript
import { tests, expectEqual, expectRaises } from "tina4-nodejs";

@tests(
    expectEqual([7, 7], 1),
    expectEqual([-1, 1], -1),
    expectRaises(Error, [5, 0]),
)
function divide(a: number, b: number): number {
    if (b === 0) throw new Error("division by zero");
    return a / b;
}
```

Run: `tina4 test`

### Services <a href="#services" id="services"></a>

Services are long-running background processes that start with your application. Define a class that extends `Service` and implement the `run()` method.

```typescript
import { Service } from "tina4-nodejs";

export class CleanupService extends Service {
    async run(): Promise<void> {
        setInterval(async () => {
            await db.execute("DELETE FROM sessions WHERE expires_at < NOW()");
        }, 60_000);
    }
}
```

Register it in your app entry point:

```typescript
import { App } from "tina4-nodejs";
import { CleanupService } from "./services/CleanupService";

App.register(CleanupService);
```

### Websockets <a href="#websockets" id="websockets"></a>

Define a WebSocket handler the same way you define an HTTP route. The connection is persistent and bi-directional. No `ws` or `socket.io` required.

```typescript
import { Router } from "tina4-nodejs";

Router.websocket("/ws/chat", (connection, event, data) => {
    if (event === "open") {
        connection.send("Welcome to chat!");
    }
    if (event === "message") {
        connection.send(`Echo: ${data}`);
    }
    if (event === "close") {
        console.log("Client disconnected");
    }
});
```

The callback receives three arguments: `connection` (send messages through it), `event` (`"open"`, `"message"`, or `"close"`), and `data` (the message text). WebSocket runs alongside your HTTP server on the same port.

Have a look at the PubSub example under [WebSockets](23-websocket.md).

### Queues <a href="#queues" id="queues"></a>

Push slow work to the background. The user gets a response in milliseconds. The work still happens, just not during the request.

```typescript
import { Router, Queue } from "tina4-nodejs";

const queue = new Queue({ topic: "emails" });

Router.post("/api/register", async (req, res) => {
    queue.push({
        to: req.body.email,
        subject: "Welcome!"
    });
    return res.status(201).json({ message: "Registered" });
});
```

Consume jobs with the generator. Each job must be completed or failed:

```typescript
for (const job of queue.consume("emails")) {
    try {
        await sendEmail(job.payload.to, job.payload.subject);
        job.complete();
    } catch (e) {
        job.fail(e.message);
    }
}
```

No Redis. No RabbitMQ. The file-based backend works out of the box.

### WSDL <a href="#wsdl" id="wsdl"></a>

```typescript
import { WSDL, wsdlOperation, wsdlRoute } from "tina4-nodejs";

class Calculator extends WSDL {
    static serviceUrl = "http://localhost:7148/calculator";

    Add(a: number, b: number): object {
        return { Result: a + b };
    }

    SumList(Numbers: number[]): object {
        return {
            Numbers,
            Total: Numbers.reduce((s, n) => s + n, 0),
            Error: null,
        };
    }
}

@wsdlRoute("/calculator")
Router.post("/calculator", async (req, res) => {
    return res.wsdl(new Calculator(req));
});
```

[More Details](25-wsdl-soap.md) on WSDL configuration and usage.

### GraphQL <a href="#graphql" id="graphql"></a>

Tina4 ships a GraphQL engine with its own route. Declare the types and queries in `src/routes/graphql.ts`, and `registerRoute()` will mount them at `POST /graphql`:

```typescript
import { GraphQL } from "tina4-nodejs";
import { Database } from "tina4-nodejs/orm";

export const gql = new GraphQL();

gql.addType("User", {
    id: { type: "Int" },
    name: { type: "String" },
    email: { type: "String" },
});

gql.addQuery("user", { id: "Int!" }, "User", async (root, args) => {
    const db = await Database.getConnection();
    return db.fetchOne("SELECT * FROM users WHERE id = ?", [args.id]);
});

gql.addQuery("users", {}, "[User]", async () => {
    const db = await Database.getConnection();
    return db.fetch("SELECT * FROM users ORDER BY id");
});

gql.registerRoute();   // POST /graphql
```

Import the module in `app.ts` above `startServer()`, then POST a JSON query to `http://localhost:7148/graphql`:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ users { id name } }"}'
```

The route is public and takes only `application/json` - any other media type gets a 415. A client can only ask for the fields `User` declares, so the rest of the row stays on the server. Chain `.secure()` onto `registerRoute()` to require a bearer token.

[More details](22-graphql.md) on mutations, nested types, validation and directives.

[Back to top](index.md)

### HTML Builder <a href="#html-builder" id="html-builder"></a>

```typescript
import { HtmlElement, addHtmlHelpers } from "tina4-nodejs";

const el = new HtmlElement("div", { class: "card" }, ["Hello"]);
el.toString(); // '<div class="card">Hello</div>'

// Nesting
const card = new HtmlElement("div")(
  new HtmlElement("h2")("Title"),
  new HtmlElement("p")("Content"),
);

// Helper functions
const h: Record<string, any> = {};
addHtmlHelpers(h);
const html = h._div({ class: "card" }, h._h1("Title"), h._p("Description"));
```

### Events <a href="#events" id="events"></a>

Tina4 ships a built-in event bus. Emit from anywhere. Listen from anywhere. No third-party library required.

```typescript
import { Events } from "tina4-nodejs";

// Subscribe - runs every time the event fires
Events.on("user.registered", (payload) => {
    console.log("New user:", payload.email);
});

// Subscribe once - unsubscribes automatically after the first fire
Events.once("app.ready", () => {
    console.log("App is up. One-time setup done.");
});

// Emit - synchronous fan-out to all listeners
Events.emit("user.registered", { email: "alice@example.com" });
```

Use events to decouple modules. A route emits. A service listens. Neither knows the other exists.

### Logging <a href="#logging" id="logging"></a>

```typescript
import { Log } from "tina4-nodejs";

Log.info("Server started on port 7148");
Log.debug("Query result:", result);
Log.warn("Cache miss - falling back to database");
Log.error("Payment gateway timeout", err);
```

Set the minimum level in `.env`:

```bash
TINA4_LOG_LEVEL=ALL    # DEBUG | INFO | WARN | ERROR | ALL
```

Output goes to `stdout` in development and to `logs/app.log` in production. Each line is timestamped and tagged with the level. `Log.debug()` is suppressed when `TINA4_DEBUG=false`.

### Response Cache <a href="#response-cache" id="response-cache"></a>

Chain `.cache()` onto any route to cache the full response. Repeat requests skip the handler entirely.

```typescript
import { Router } from "tina4-nodejs";

// Cache with default TTL (60 seconds)
Router.get("/api/products", async (req, res) => {
    const products = await db.fetch("SELECT * FROM products");
    return res.json(products.toArray());
}).cache();

// Custom TTL in seconds
Router.get("/api/categories", async (req, res) => {
    return res.json({ categories: await Category.select("*") });
}).cache(300);

// Combine with auth
Router.get("/api/dashboard", async (req, res) => {
    return res.json({ stats: await buildStats() });
}).secure().cache(120);
```

The cache key is the full request path. The store is in-memory by default. Set `TINA4_CACHE_BACKEND=redis` and `TINA4_CACHE_URL` to share cache across instances.

### Health Endpoint <a href="#health" id="health"></a>

Built in at `/__health` (set `TINA4_HEALTH_PATH` to move it), with `/health` always registered
too. No setup needed.

```bash
curl http://localhost:7148/health
```

```json
{"status": "ok", "uptime": 142.37, "framework": "tina4-nodejs"}
```

That is the production body. With `TINA4_DEBUG=true` it also carries `"version"`; production
leaves the exact release out so it cannot be matched to published vulnerabilities. It is a
liveness probe: `200` whenever the process can answer, with no database, cache or queue check,
so a dependency outage never restarts the container. For a readiness check that withdraws
traffic while a dependency is down, add your own route on another path, such as `/ready`,
that returns `503` on failure.

### DI Container <a href="#container" id="container"></a>

The built-in dependency injection container wires up services without manual instantiation.

```typescript
import { Container } from "tina4-nodejs";

// Transient - new instance per request
Container.register("mailer", () => new Mailer(process.env.TINA4_MAIL_HOST));

// Singleton - one instance for the lifetime of the process
Container.singleton("config", () => new AppConfig());

// Resolve anywhere
const mailer = Container.get<Mailer>("mailer");
await mailer.send({ to: "alice@example.com", subject: "Hi" });
```

Services registered before `App.start()` are available in every route, middleware, and service. Circular dependencies throw at registration time, not at runtime.

### Error Overlay <a href="#error-overlay" id="error-overlay"></a>

When `TINA4_DEBUG=true`, unhandled errors render a full-screen overlay in the browser instead of a blank page or a plain `500` response.

The overlay shows:

* The error message and stack trace
* The source file and line number
* The incoming request path and method

No configuration needed. Set `TINA4_DEBUG=false` in production and the overlay disappears. The framework returns a plain `500` JSON response instead.

```bash
TINA4_DEBUG=true   # enables overlay in browser
```

### Dev Admin <a href="#dev-admin" id="dev-admin"></a>

The `/__dev` dashboard is available when `TINA4_DEBUG=true`. It gives a live view of your running application.

```
http://localhost:7148/__dev
```

The dashboard shows:

* All registered routes with their methods, paths, and middleware
* Active sessions and their keys
* Queue depths per topic
* Recent log entries
* Environment variables (values redacted for secrets)

No setup required. The dashboard disappears in production when `TINA4_DEBUG=false`.

### CLI Commands <a href="#cli" id="cli"></a>

```bash
# Scaffold a new project
tina4 init my-project

# Start the dev server (hot-reload, port 7148)
tina4 serve

# Run inline tests
tina4 test

# Generate a migration file
tina4 generate migration create_orders_table

# Run pending migrations
tina4 migrate

# Roll back the last migration
tina4 migrate:rollback

# Show migration status
tina4 migrate:status

# Generate a full CRUD route file from a model
tina4 generate crud Order

# Build for production
tina4 build
```

All commands run from the project root. `tina4 --help` lists every command with a short description.

### MCP Server <a href="#mcp" id="mcp"></a>

Tina4 starts a Model Context Protocol server automatically when `TINA4_DEBUG=true`. AI tools (Cursor, Claude Code, VS Code Copilot) connect to it and gain live awareness of your running application.

```bash
TINA4_DEBUG=true          # MCP server starts on port 7149
TINA4_MCP_PORT=7149       # override the default port
```

The MCP server exposes:

* Route registry: every path, method, and handler location
* ORM schema: all models and their field definitions
* Migration history: applied and pending migrations
* Log stream: live tail of the application log

Connect your AI tool to `http://localhost:7149/mcp` and it reads your codebase in context. No plugin. No extra install.

### FakeData <a href="#fakedata" id="fakedata"></a>

`FakeData` generates realistic test data. Use it in tests, seeders, and fixtures. Zero external dependencies.

```typescript
import { FakeData } from "tina4-nodejs";

const fake = new FakeData();

fake.name();          // "Alice Hartley"
fake.email();         // "alice.hartley@example.com"
fake.phone();         // "+27 82 555 0123"
fake.address();       // "14 Oak Street, Cape Town, 8001"
fake.company();       // "Hartley & Sons Ltd"
fake.sentence();      // "The quick brown fox jumps over the lazy dog."
fake.number(1, 100);  // 42
fake.uuid();          // "f47ac10b-58cc-4372-a567-0e02b2c3d479"
fake.date("Y-m-d");   // "2025-11-03"
fake.bool();          // true
```

Seed a table in one loop:

```typescript
for (let i = 0; i < 50; i++) {
    await db.execute(
        "INSERT INTO users (name, email) VALUES (?, ?)",
        [fake.name(), fake.email()]
    );
}
```

### Localization (i18n) {#localization}

Set `TINA4_LOCALE` in `.env` to change the framework language. Supported: `en`, `fr`, `af`.

```bash
TINA4_LOCALE=af
```

```typescript
import { localize } from "tina4-nodejs";

const _ = localize();
console.log(_("Server stopped.")); // "Bediener gestop." (af)
```

Translations fall back to English for unsupported languages.

```typescript
import { AVAILABLE_LANGUAGES } from "tina4-nodejs";
// ["en", "fr", "af"]
```

### OpenID Connect SSO <a href="#sso" id="sso"></a>

Configure any standard OIDC issuer, then use the normal secured-route gate and
Tina4 Session. See [OpenID Connect SSO](./40-sso.md) for the complete client API.

### GIS and PostGIS <a href="#gis" id="gis"></a>

Declare a Point field, query metres, and return GeoJSON. Coordinates are
longitude then latitude. See [GIS and PostGIS](./41-gis.md).

### IoT and MQTT <a href="#iot-mqtt" id="iot-mqtt"></a>

Use the MQTT 3.1.1 client for QoS 0/1 telemetry, retained state, Last Will, and
verified TLS. See [IoT and MQTT](./42-iot-mqtt.md).

***

## 📕 Download the book

[**Tina4 for Node.js Developers** (PDF)](/pdfs/Tina4-for-Nodejs-Developers.pdf): full reference, printable, with clickable table of contents and PDF outline. Regenerated with every release.
