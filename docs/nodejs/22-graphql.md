# GraphQL and SOAP

## 1. The Problem GraphQL Solves

Your mobile app needs a list of products. Each product carries a name, price, 20 image URLs, a full description, 15 review objects, and 8 fields you do not need. REST sends all of it -- 50KB of JSON when you needed 2KB. On a mobile connection, that waste stings.

Now your web dashboard needs the same products plus category, stock status, and supplier info. REST forces you to make three requests and stitch them together, or build a custom endpoint with query parameter parsing.

GraphQL ends both problems. The client asks for the fields it needs. The server returns those fields. One endpoint. One request. One response shaped to fit.

Tina4 includes a built-in GraphQL engine. No external packages. No Apollo Server. No graphql-yoga. Part of the framework.

---

## 2. GraphQL vs REST -- A Quick Comparison

| Aspect | REST | GraphQL |
|--------|------|---------|
| Endpoints | One per resource (`/products`, `/users`) | One endpoint (`/graphql`) |
| Data shape | Server decides | Client decides |
| Over-fetching | Common (get all fields) | Never (get only requested fields) |
| Under-fetching | Common (multiple requests needed) | Never (get related data in one query) |
| Versioning | `/api/v1/`, `/api/v2/` | Schema evolves, no versioning needed |
| Caching | HTTP caching works naturally | Requires client-side cache management |
| Learning curve | Low | Moderate |

REST is still great for simple APIs. GraphQL shines when clients have diverse data needs -- mobile apps, dashboards, third-party integrations.

---

## 3. Enabling GraphQL

The engine ships with the framework, but it won't answer a request until you give it a route. Create `src/routes/graphql.ts`:

```typescript
import { GraphQL } from "tina4-nodejs";

export const gql = new GraphQL();
gql.addQuery("hello", {}, "String", () => "Hello from Tina4");
gql.registerRoute();
```

Route discovery only loads method-named files (`get.ts`, `post.ts`, ...), so register the module in `app.ts`, above `startServer()`, the way Chapter 1 does:

```typescript
import "./src/routes/graphql.js";
import { startServer } from "tina4-nodejs";

startServer();
```

`registerRoute()` will mount `POST /graphql`. If you pass a path, it uses that one. If you don't, it reads `TINA4_GRAPHQL_ENDPOINT`, and if that isn't set either, it falls back to `/graphql`:

```typescript
gql.registerRoute("/api/graphql");   // POST /api/graphql
```

The environment variable is read when `registerRoute()` runs. `startServer()` loads `.env`, and the route module was imported before it, so a `TINA4_GRAPHQL_ENDPOINT` line in `.env` comes too late. Pass the path, or set the variable in the shell that starts the server:

```bash
export TINA4_GRAPHQL_ENDPOINT=/api/graphql
```

Start the server and send a query:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ hello }"}'
```

```json
{
  "data": {
    "hello": "Hello from Tina4"
  }
}
```

### What the Route Accepts

When a request reaches the route, it will look at the `Content-Type` header first. It takes the media type - the part before any `;`, trimmed and compared without regard to case - and if that isn't exactly `application/json`, the route answers 415 and no resolver runs:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: text/plain" \
  -d '{"query": "{ hello }"}'
```

```json
{
  "data": null,
  "errors": [
    {"message": "GraphQL requires a Content-Type of application/json"}
  ]
}
```

`application/json; charset=utf-8` and `Application/JSON` both pass. If the media type is right, the route will read `query` and `variables` from the body, run them with a context of `{ request: req }`, and send back the `{ data, errors }` envelope. A body that isn't JSON gets `Invalid JSON in request body`. The route only answers POST: a GET to `/graphql` gets a 405.

The route is public, so a caller doesn't need a token. Section 9 shows how to lock it.

---

## 4. Defining a Schema

A GraphQL schema defines the types of data your API can return and the queries and mutations clients can execute. In Tina4 you declare it in code, on the `gql` object.

The examples read a `products` table like the one from Chapter 5:

```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Uncategorized',
    price REAL NOT NULL DEFAULT 0.00,
    in_stock INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

Declare the type the queries will return:

```typescript
gql.addType("Product", {
    id: { type: "Int" },
    name: { type: "String" },
    category: { type: "String" },
    price: { type: "Float" },
    inStock: { type: "Boolean" },
    createdAt: { type: "String" },
});
```

Each key is a field a client may ask for, and each value carries its GraphQL type. The engine will check every query against these fields before a resolver runs, so a field you leave out here can't be asked for (Section 13).

---

## 5. Writing Resolvers

A query is a name, its arguments, its return type, and the function that resolves it: `addQuery(name, args, returnType, resolver)`. The engine will call the resolver with three arguments: `root` (the parent value, `null` for a top-level field), `args` (the arguments, with variables filled in) and `ctx` (the context, which carries `request` through the built-in route).

Here is `src/routes/graphql.ts` with the products queries:

```typescript
import { GraphQL } from "tina4-nodejs";
import { Database } from "tina4-nodejs/orm";

export const gql = new GraphQL();

/** Shape a products row for the Product type. */
function productOut(row: Record<string, any> | null) {
    if (!row) return null;
    return {
        id: row.id,
        name: row.name,
        category: row.category,
        price: row.price,
        inStock: Boolean(row.in_stock),
        createdAt: row.created_at,
    };
}

gql.addType("Product", {
    id: { type: "Int" },
    name: { type: "String" },
    category: { type: "String" },
    price: { type: "Float" },
    inStock: { type: "Boolean" },
    createdAt: { type: "String" },
});

gql.addQuery("products", {}, "[Product]", async () => {
    const db = await Database.getConnection();
    const rows = await db.fetch("SELECT * FROM products ORDER BY id");
    return rows.toArray().map(productOut);
});

gql.addQuery("product", { id: "Int!" }, "Product", async (root, args) => {
    const db = await Database.getConnection();
    return productOut(await db.fetchOne("SELECT * FROM products WHERE id = ?", [args.id]));
});

gql.registerRoute();
```

`Database.getConnection()` returns the connection the server opened from `TINA4_DATABASE_URL`. Ask for it inside the resolver: the module is imported before `startServer()` opens the database. The engine won't rename or convert anything for you: when a query asks for `inStock`, it will read `inStock` off the object the resolver returned. That's why `productOut()` turns the `in_stock` column into an `inStock` boolean.

Resolvers may be `async`. The engine awaits whatever a resolver returns, so a Promise from the database resolves before the field is sent.

To see the schema you've built, log `gql.schemaSdl()`:

```graphql
type Product {
  id: Int
  name: String
  category: String
  price: Float
  inStock: Boolean
  createdAt: String
}

type Query {
  products: [Product]
  product(id: Int!): Product
}
```

### Testing the Queries

List all products:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ products { id name price inStock } }"}'
```

```json
{
  "data": {
    "products": [
      {"id": 1, "name": "Wireless Keyboard", "price": 79.99, "inStock": true},
      {"id": 2, "name": "USB-C Hub", "price": 49.99, "inStock": true},
      {"id": 3, "name": "Standing Desk", "price": 549.99, "inStock": false}
    ]
  }
}
```

Notice: the response only contains the four fields we asked for (`id`, `name`, `price`, `inStock`), not `category` or `createdAt`. That is GraphQL in action.

Get a single product with all fields:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ product(id: 1) { id name category price inStock createdAt } }"}'
```

```json
{
  "data": {
    "product": {
      "id": 1,
      "name": "Wireless Keyboard",
      "category": "Electronics",
      "price": 79.99,
      "inStock": true,
      "createdAt": "2026-03-22 14:30:00"
    }
  }
}
```

Request a product that does not exist:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ product(id: 999) { id name } }"}'
```

```json
{
  "data": {
    "product": null
  }
}
```

---

## 6. Mutations

Mutations are how clients create, update, or delete data. They're declared next to the queries with `addMutation()`, which takes the same four arguments as `addQuery()`.

Add to `src/routes/graphql.ts`, above the `gql.registerRoute()` line:

```typescript
gql.addType("DeleteResult", { success: { type: "Boolean" }, message: { type: "String" } });

gql.addMutation("createProduct",
    { name: "String!", category: "String", price: "Float!", inStock: "Boolean" },
    "Product",
    async (root, args) => {
        const db = await Database.getConnection();
        const result = await db.insert("products", {
            name: args.name,
            category: args.category ?? "Uncategorized",
            price: Number(args.price),
            in_stock: args.inStock === false ? 0 : 1,
        });
        return productOut(await db.fetchOne("SELECT * FROM products WHERE id = ?", [result.lastId]));
    });

gql.addMutation("updateProduct",
    { id: "Int!", name: "String", category: "String", price: "Float", inStock: "Boolean" },
    "Product",
    async (root, args) => {
        const db = await Database.getConnection();
        const changes: Record<string, unknown> = {};
        if (args.name !== undefined) changes.name = args.name;
        if (args.category !== undefined) changes.category = args.category;
        if (args.price !== undefined) changes.price = Number(args.price);
        if (args.inStock !== undefined) changes.in_stock = args.inStock ? 1 : 0;
        if (Object.keys(changes).length > 0) {
            await db.update("products", changes, { id: args.id });
        }
        return productOut(await db.fetchOne("SELECT * FROM products WHERE id = ?", [args.id]));
    });

gql.addMutation("deleteProduct", { id: "Int!" }, "DeleteResult", async (root, args) => {
    const db = await Database.getConnection();
    const row = await db.fetchOne("SELECT id FROM products WHERE id = ?", [args.id]);
    if (!row) return { success: false, message: "Product not found" };
    await db.delete("products", { id: args.id });
    return { success: true, message: "Product deleted" };
});

gql.addQuery("productsByCategory", { category: "String!" }, "[Product]", async (root, args) => {
    const db = await Database.getConnection();
    const rows = await db.fetch("SELECT * FROM products WHERE category = ? ORDER BY id", [args.category]);
    return rows.toArray().map(productOut);
});
```

Key points:

- A `!` on an argument type makes it required. The engine will refuse the call before the resolver runs if it's missing (Section 13).
- `updateProduct` takes every field as optional, so a client can change one field and leave the rest alone. The resolver only writes the arguments that arrived.
- `db.insert()` hands back the new row's id as `lastId`.
- By convention, mutations are named with verbs: `createProduct`, `updateProduct`, `deleteProduct`.

### Testing Mutations

Create a product:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { createProduct(name: \"Desk Lamp\", category: \"Office\", price: 39.99) { id name price } }"
  }'
```

```json
{
  "data": {
    "createProduct": {
      "id": 4,
      "name": "Desk Lamp",
      "price": 39.99
    }
  }
}
```

Update a product:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { updateProduct(id: 4, price: 44.99, inStock: false) { id name price inStock } }"
  }'
```

```json
{
  "data": {
    "updateProduct": {
      "id": 4,
      "name": "Desk Lamp",
      "price": 44.99,
      "inStock": false
    }
  }
}
```

Delete a product:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation { deleteProduct(id: 4) { success message } }"
  }'
```

```json
{
  "data": {
    "deleteProduct": {
      "success": true,
      "message": "Product deleted"
    }
  }
}
```

---

## 7. Nested Types and Relationships

The real power of GraphQL: traversing relationships in a single query. Authors, posts, comments -- all in one request.

When the engine reaches a nested field such as `author` inside a post, it won't call another resolver. It reads `author` off the post the top-level resolver returned and applies the nested selection to that. A resolver registered with `GraphQL.resolve("Post", "author", ...)` is never called for it. So the resolver returns each post with its relations attached:

```typescript
gql.addType("User", {
    id: { type: "Int" },
    name: { type: "String" },
    email: { type: "String" },
    posts: { type: "[Post]" },
});
gql.addType("Post", {
    id: { type: "Int" },
    title: { type: "String" },
    body: { type: "String" },
    published: { type: "Boolean" },
    author: { type: "User" },
    comments: { type: "[Comment]" },
    commentCount: { type: "Int" },
    createdAt: { type: "String" },
});
gql.addType("Comment", {
    id: { type: "Int" },
    authorName: { type: "String" },
    body: { type: "String" },
    createdAt: { type: "String" },
});

type Row = Record<string, any>;

function userOut(row: Row | null) {
    return row ? { id: row.id, name: row.name, email: row.email } : null;
}

function commentOut(row: Row) {
    return { id: row.id, authorName: row.author_name, body: row.body, createdAt: row.created_at };
}

/** A post with its author and comments attached. */
async function postOut(row: Row | null) {
    if (!row) return null;
    const db = await Database.getConnection();
    const comments = (await db.fetch("SELECT * FROM comments WHERE post_id = ? ORDER BY id", [row.id]))
        .toArray().map(commentOut);
    const author = userOut(await db.fetchOne("SELECT * FROM users WHERE id = ?", [row.user_id]));
    return {
        id: row.id,
        title: row.title,
        body: row.body,
        published: Boolean(row.published),
        author,
        comments,
        commentCount: comments.length,
        createdAt: row.created_at,
    };
}

gql.addQuery("posts", {}, "[Post]", async () => {
    const db = await Database.getConnection();
    const rows = await db.fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id");
    return Promise.all(rows.toArray().map(postOut));
});
```

The `users`, `posts` and `comments` tables are in the Solution (Section 12). Now clients can query across relationships in a single request:

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "{ posts { id title author { name email } comments { authorName body } commentCount } }"
  }'
```

```json
{
  "data": {
    "posts": [
      {
        "id": 1,
        "title": "My First Post",
        "author": {
          "name": "Alice",
          "email": "alice@example.com"
        },
        "comments": [
          {"authorName": "Bob", "body": "Great post!"}
        ],
        "commentCount": 1
      }
    ]
  }
}
```

One request. Exactly the fields the client needs. No over-fetching. No under-fetching.

---

## 8. Auto-Generating Schema from ORM Models

`gql.fromOrm()` will read an ORM model and write the type, two queries and three mutations for it. Given the `Product` model in `src/models/Product.ts`:

```typescript
import { BaseModel } from "tina4-nodejs/orm";

export default class Product extends BaseModel {
    static tableName = "products";
    static fields = {
        id:       { type: "integer" as const, primaryKey: true, autoIncrement: true },
        name:     { type: "string" as const, required: true },
        category: { type: "string" as const, default: "Uncategorized" },
        price:    { type: "number" as const, default: 0 },
        in_stock: { type: "boolean" as const, default: true },
    };
}
```

`fromOrm()` runs its SQL through the database adapter you hand it, and the adapter only exists once `startServer()` has opened the database. So call it in `app.ts`, after the server starts:

```typescript
import { gql } from "./src/routes/graphql.js";
import { startServer } from "tina4-nodejs";
import { getAdapter } from "tina4-nodejs/orm";
import Product from "./src/models/Product.js";

await startServer();
gql.fromOrm(Product, getAdapter());
```

`src/routes/graphql.ts` here is just the engine and its route:

```typescript
import { GraphQL } from "tina4-nodejs";

export const gql = new GraphQL();
gql.registerRoute();
```

`gql.schemaSdl()` shows what it built:

```graphql
type Product {
  id: ID
  name: String
  category: String
  price: Float
  in_stock: Boolean
}

type Query {
  product(id: ID!): Product
  products(limit: Int, offset: Int): [Product]
}

type Mutation {
  createProduct(name: String, category: String, price: String, in_stock: String): Product
  updateProduct(id: ID!, name: String, category: String, price: String, in_stock: String): Product
  deleteProduct(id: ID!): Boolean
}
```

- The field names are the model's own, so `in_stock` stays snake_case.
- The query names come from the class name with its first letter in lower case: `product` and `products`. `products` returns 10 rows unless the client passes `limit`.
- The generated resolvers send the rows as the database returns them, so a SQLite boolean column comes back as `1` or `0`.
- The mutation arguments are all `String`, and `deleteProduct` returns `true` or `false`.
- The generated resolvers call the adapter's synchronous `query()`, which only the SQLite adapter has. On PostgreSQL, MySQL, MSSQL and Firebird they fail, so write the resolvers yourself there.

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ products(limit: 2) { id name price in_stock } }"}'
```

```json
{
  "data": {
    "products": [
      {"id": 1, "name": "Wireless Keyboard", "price": 79.99, "in_stock": 1},
      {"id": 2, "name": "USB-C Hub", "price": 49.99, "in_stock": 1}
    ]
  }
}
```

Anything you add with `addQuery()` or `addMutation()` under the same name afterwards replaces the generated one.

---

## 9. Securing the Endpoint

The built-in route is public: a POST with no token reaches the engine. A resolver that needs to know who's calling can read the request from `ctx.request`.

To require a bearer token on every GraphQL request, chain `.secure()` onto the route `registerRoute()` returns:

```typescript
gql.registerRoute().secure();
```

Now a request without a token gets a 401 before the engine sees it, and a request with `Authorization: Bearer <token>` goes through. Between `.secure()` and `.noAuth()`, the last call wins.

Two more checks sit in front of the engine:

- **Cross-Site Request Forgery (CSRF)** - the route doesn't opt out of the CSRF middleware. With `TINA4_CSRF=true` in `.env`, a POST that carries neither a form token nor a bearer token gets a 403 with `"code": "CSRF_INVALID"`.
- **The media type** - the 415 from Section 3. A browser will send a cross-site POST without asking the server first (a Cross-Origin Resource Sharing (CORS) preflight) only as `text/plain`, a form, or multipart. A JSON request always triggers the preflight, so a form on somebody else's site can't reach a resolver.

---

## 10. Query Variables

For production use, clients should send query variables separately from the query string. This prevents injection and allows query caching.

```bash
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{
    "query": "query GetProduct($id: Int!) { product(id: $id) { id name price } }",
    "variables": {"id": 1}
  }'
```

```json
{
  "data": {
    "product": {
      "id": 1,
      "name": "Wireless Keyboard",
      "price": 79.99
    }
  }
}
```

The query uses `$id` as a placeholder, and the actual value comes from the `variables` object. This is safer and more efficient than string interpolation.

---

## 11. Exercise: Build a GraphQL API for a Blog

Build a complete GraphQL API for a blog with posts, authors, and comments.

### Requirements

1. **Types** -- Declare `User`, `Post`, and `Comment` with the following fields:

   - `User`: id, name, email, posts (nested)
   - `Post`: id, title, body, published, author (nested), comments (nested), commentCount (computed), createdAt
   - `Comment`: id, authorName, body, createdAt

2. **Queries**:
   - `posts` -- List all published posts
   - `post(id: Int!)` -- Get a single post by ID
   - `user(id: Int!)` -- Get a user with their posts

3. **Mutations**:
   - `createPost(userId: Int!, title: String!, body: String!, published: Boolean)` -- Create a new post
   - `addComment(postId: Int!, authorName: String!, body: String!)` -- Add a comment to a post

4. Serve it with `gql.registerRoute()`.

### Test with these queries:

```bash
# List published posts with author names
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ posts { id title author { name } commentCount } }"}'

# Get a specific post with all comments
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ post(id: 1) { title body author { name email } comments { authorName body } } }"}'

# Create a post
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "mutation { createPost(userId: 1, title: \"GraphQL is great\", body: \"Here is why...\", published: true) { id title } }"}'

# Add a comment
curl -X POST http://localhost:7148/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "mutation { addComment(postId: 1, authorName: \"Carol\", body: \"Nice article!\") { id authorName } }"}'
```

---

## 12. Solution

### Tables

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    author_name TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

### Schema and Resolvers

Create `src/routes/graphql.ts`:

```typescript
import { GraphQL } from "tina4-nodejs";
import { Database } from "tina4-nodejs/orm";

export const gql = new GraphQL();

gql.addType("User", {
    id: { type: "Int" },
    name: { type: "String" },
    email: { type: "String" },
    posts: { type: "[Post]" },
});
gql.addType("Post", {
    id: { type: "Int" },
    title: { type: "String" },
    body: { type: "String" },
    published: { type: "Boolean" },
    author: { type: "User" },
    comments: { type: "[Comment]" },
    commentCount: { type: "Int" },
    createdAt: { type: "String" },
});
gql.addType("Comment", {
    id: { type: "Int" },
    authorName: { type: "String" },
    body: { type: "String" },
    createdAt: { type: "String" },
});

type Row = Record<string, any>;

function userOut(row: Row | null) {
    return row ? { id: row.id, name: row.name, email: row.email } : null;
}

function commentOut(row: Row) {
    return { id: row.id, authorName: row.author_name, body: row.body, createdAt: row.created_at };
}

/** A post with its author and comments attached. */
async function postOut(row: Row | null) {
    if (!row) return null;
    const db = await Database.getConnection();
    const comments = (await db.fetch("SELECT * FROM comments WHERE post_id = ? ORDER BY id", [row.id]))
        .toArray().map(commentOut);
    const author = userOut(await db.fetchOne("SELECT * FROM users WHERE id = ?", [row.user_id]));
    return {
        id: row.id,
        title: row.title,
        body: row.body,
        published: Boolean(row.published),
        author,
        comments,
        commentCount: comments.length,
        createdAt: row.created_at,
    };
}

gql.addQuery("posts", {}, "[Post]", async () => {
    const db = await Database.getConnection();
    const rows = await db.fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id");
    return Promise.all(rows.toArray().map(postOut));
});

gql.addQuery("post", { id: "Int!" }, "Post", async (root, args) => {
    const db = await Database.getConnection();
    return postOut(await db.fetchOne("SELECT * FROM posts WHERE id = ?", [args.id]));
});

gql.addQuery("user", { id: "Int!" }, "User", async (root, args) => {
    const db = await Database.getConnection();
    const user = userOut(await db.fetchOne("SELECT * FROM users WHERE id = ?", [args.id]));
    if (!user) return null;
    const rows = await db.fetch("SELECT * FROM posts WHERE user_id = ? ORDER BY id", [args.id]);
    return { ...user, posts: await Promise.all(rows.toArray().map(postOut)) };
});

gql.addMutation("createPost",
    { userId: "Int!", title: "String!", body: "String!", published: "Boolean" },
    "Post",
    async (root, args) => {
        const db = await Database.getConnection();
        if (!(await db.fetchOne("SELECT id FROM users WHERE id = ?", [args.userId]))) {
            throw new Error("User not found");
        }
        const result = await db.insert("posts", {
            user_id: args.userId,
            title: args.title,
            body: args.body,
            published: args.published ? 1 : 0,
        });
        return postOut(await db.fetchOne("SELECT * FROM posts WHERE id = ?", [result.lastId]));
    });

gql.addMutation("addComment",
    { postId: "Int!", authorName: "String!", body: "String!" },
    "Comment",
    async (root, args) => {
        const db = await Database.getConnection();
        if (!(await db.fetchOne("SELECT id FROM posts WHERE id = ?", [args.postId]))) {
            throw new Error("Post not found");
        }
        const result = await db.insert("comments", {
            post_id: args.postId,
            author_name: args.authorName,
            body: args.body,
        });
        const row = await db.fetchOne("SELECT * FROM comments WHERE id = ?", [result.lastId]);
        return row ? commentOut(row) : null;
    });

gql.registerRoute();
```

**Expected output for `{ posts { id title author { name } commentCount } }`** after the `createPost` call, with one comment on the first post:

```json
{
  "data": {
    "posts": [
      {
        "id": 1,
        "title": "My First Post",
        "author": {"name": "Alice"},
        "commentCount": 1
      },
      {
        "id": 2,
        "title": "GraphQL is great",
        "author": {"name": "Alice"},
        "commentCount": 0
      }
    ]
  }
}
```

---

## 13. Validation

The engine checks a query against the schema before any resolver runs. If a check fails, no resolver is called and the client gets a clean error.

### Arguments

- **Non-null enforcement**: `Int!` means the argument cannot be missing, null or empty
- **Scalar type checking**: `Int` must be numeric, `Boolean` must be a boolean, `String` must be a scalar
- **Type coercion**: the string `"123"` passes an `Int` check and `"true"` passes a `Boolean` check. The resolver still receives them as strings
- **List item validation**: `[Int!]` checks each item in the list

Query with a missing required argument:

```graphql
{ product { id name } }
```

Response:

```json
{
  "data": { "product": null },
  "errors": [
    { "message": "Argument 'id' on field 'product' is required (type: Int!)", "path": ["product"] }
  ]
}
```

### Fields

Two rules hold for every selection, at every depth:

- A field must be declared on its type. Asking `Product` for a field `addType()` didn't declare gets `Cannot query field "x" on type "T".`
- A field whose type is an object type needs its own selection of fields. Asking for `product` with no `{ ... }` gets `Field "x" of type "T" must have a selection of subfields.`

```graphql
{ products { id secret } }
```

```json
{
  "data": null,
  "errors": [
    { "message": "Cannot query field \"secret\" on type \"Product\"." }
  ]
}
```

```graphql
{ product(id: 1) }
```

```json
{
  "data": null,
  "errors": [
    { "message": "Field \"product\" of type \"Product\" must have a selection of subfields." }
  ]
}
```

So the response only ever holds fields the type declares, whatever the resolver returned. A resolver can return a whole row from `SELECT *`, and the columns the type leaves out stay on the server.

---

## 14. Field-Level Auth Directives

Control access to individual fields using directives. No middleware setup, no wrapper functions: add a directive to the query and Tina4 checks the context.

### Available Directives

| Directive | Meaning |
|-----------|---------|
| `@auth` | Field requires any authenticated user |
| `@role(role: "admin")` | Field requires a specific role |
| `@guest` | Field is only accessible to unauthenticated users |

### Passing Auth Context

The directives read `user` from the context. The built-in route only puts `request` there, so serve the queries that use directives from a route of your own that adds the user. Add to `src/routes/graphql.ts`, with `Router` added to the import from `tina4-nodejs`:

```typescript
gql.addType("Employee", { name: { type: "String" }, salary: { type: "Float" } });
gql.addQuery("employees", {}, "[Employee]", () => [{ name: "Alice", salary: 52000 }]);
gql.addQuery("profile", {}, "String", () => "your profile");
gql.addQuery("registrationBanner", {}, "String", () => "Sign up today");

Router.post("/api/graphql", async (req, res) => {
    const body = (req.body ?? {}) as { query?: string; variables?: Record<string, unknown> };
    const context = { request: req, user: req.user };
    return res.json(await gql.execute(body.query ?? "", body.variables ?? {}, context));
});
```

Node secures a POST route by default, so this one answers 401 without a bearer token. With a valid token, `req.user` holds the token's payload, and `@role` compares its `role` key.

### Using Directives in Queries

```graphql
# Only authenticated users can see this field
{ profile @auth }

# Only admins can see salary
{ employees { name salary @role(role: "admin") } }

# Only guests see the registration prompt
{ registrationBanner @guest }
```

When a directive check fails, the field is left out of the response. No error is added; the field simply doesn't appear, as if it doesn't exist for that user. With a token whose payload has `"role": "staff"`, `{ profile @auth employees { name salary @role(role: "admin") } }` returns:

```json
{
  "data": {
    "profile": "your profile",
    "employees": [{"name": "Alice"}]
  }
}
```

---

## 15. Gotchas

### 1. 415 Unsupported Media Type

**Problem:** Every request comes back 415 with `GraphQL requires a Content-Type of application/json`.

**Cause:** The client sent the query as `text/plain`, a form, or with no `Content-Type` at all.

**Fix:** Send `Content-Type: application/json` and a JSON body. A `; charset=utf-8` after it is fine.

### 2. Cannot Query Field

**Problem:** A query fails with `Cannot query field "x" on type "T".`

**Cause:** The field isn't in the type's `addType()` declaration, or its name is spelt differently. GraphQL is case-sensitive.

**Fix:** Add the field to the type, or correct the query. Returning the value from the resolver isn't enough - the type decides what a client may ask for.

### 3. Must Have a Selection of Subfields

**Problem:** A query fails with `Field "x" of type "T" must have a selection of subfields.`

**Cause:** The field returns an object type, and the query didn't say which of its fields to send.

**Fix:** Name the fields: `{ product(id: 1) { id name } }`, not `{ product(id: 1) }`.

### 4. A Field Comes Back Null

**Problem:** A declared field is always `null`, even though the data exists.

**Cause:** The engine reads the field by its exact name off the value the resolver returned. A row with an `in_stock` column has no `inStock` key.

**Fix:** Shape the row in the resolver, the way `productOut()` does, so its keys match the type's field names.

### 5. TINA4_GRAPHQL_ENDPOINT in .env Is Ignored

**Problem:** `.env` sets `TINA4_GRAPHQL_ENDPOINT=/api/graphql`, but the route still answers at `/graphql`.

**Cause:** `registerRoute()` reads the variable when it runs, and `app.ts` imports the route module before `startServer()` loads `.env`.

**Fix:** Pass the path to `registerRoute("/api/graphql")`, or set the variable in the real environment.

### 6. N+1 Query Problem

**Problem:** Loading 50 posts with their authors generates 101 database queries (1 for the posts, plus an author and a comments query per post).

**Cause:** `postOut()` loads the relations one post at a time.

**Fix:** Load the relations for all the posts in one query each (`WHERE post_id IN (...)`) and attach them in the resolver. The engine also puts the field's sub-selection in `ctx.__selections`, so a resolver can skip loading a relation the client didn't ask for.

### 7. 401 After Securing the Route

**Problem:** Requests that worked now get a 401.

**Cause:** `registerRoute().secure()` requires a bearer token on every request.

**Fix:** Send `Authorization: Bearer <token>`, or drop `.secure()` and check the caller in the resolvers that need it.

### 8. Errors Say "Internal server error"

**Problem:** A resolver throws `new Error("User not found")`, but the client sees `Internal server error`.

**Cause:** Outside debug mode the engine logs the real message and sends the client a generic one, so a database error can't leak through a resolver.

**Fix:** That's the intended behaviour in production. With `TINA4_DEBUG=true` the client sees the resolver's own message. To send a message on purpose, return it as data - the way `deleteProduct` returns `{ success: false, message: "Product not found" }`.

### 9. Type Mismatch Between Schema and Resolver

**Problem:** A field declared as `Int` receives a string from the resolver.

**Cause:** The engine checks argument types, not the values a resolver returns, so whatever the resolver hands back is what the client gets.

**Fix:** Cast in the resolver, the way `productOut()` turns the `in_stock` column into `Boolean(row.in_stock)`.

---

## 16. SOAP / WSDL Services

### What is SOAP?

SOAP (Simple Object Access Protocol) is an XML-based messaging protocol for exchanging structured data between systems. It predates REST and GraphQL, but remains common in enterprise integrations -- banking, healthcare, government, and ERP systems all rely on SOAP services.

A WSDL (Web Services Description Language) file describes a SOAP service: what operations are available, what parameters they accept, and what they return. Clients use the WSDL to auto-generate code for calling the service.

Tina4 includes a built-in SOAP 1.1 / WSDL 1.1 engine. Zero external dependencies -- XML parsing uses simple string matching.

---

### Defining a SOAP Service

Create a class that extends `WSDLService`. Each method you want to expose gets the `@WSDLOp` decorator with `input` and `output` type maps.

```typescript
import { WSDLService, WSDLOp } from "tina4-nodejs";

class Calculator extends WSDLService {
  serviceName = "Calculator";
  serviceUrl = "/api/calculator";

  @WSDLOp({
    description: "Add two numbers",
    input: { a: "int", b: "int" },
    output: { Result: "int" },
  })
  async Add(a: number, b: number): Promise<Record<string, unknown>> {
    return { Result: a + b };
  }

  @WSDLOp({
    description: "Multiply two numbers",
    input: { x: "float", y: "float" },
    output: { Product: "double" },
  })
  async Multiply(x: number, y: number): Promise<Record<string, unknown>> {
    return { Product: x * y };
  }
}
```

Key points:

- `serviceName` -- appears in the WSDL `<service>` element.
- `serviceUrl` -- the URL path for both WSDL and SOAP requests.
- `input` -- maps parameter names to type strings.
- `output` -- maps return field names to type strings.
- The method receives parameters in the order declared in `input` and returns a plain object matching `output`.

---

### Registering the Service

Call `register()` with your router to wire up two routes:

```typescript
const calc = new Calculator();
calc.register(router);
```

This creates:

| Method | URL | Purpose |
|--------|-----|---------|
| GET | `/api/calculator?wsdl` | Returns the auto-generated WSDL XML |
| POST | `/api/calculator` | Accepts SOAP XML requests |

---

### Auto-Generated WSDL

Fetch the WSDL document:

```bash
curl http://localhost:7148/api/calculator?wsdl
```

Tina4 generates a complete WSDL 1.1 document containing `<types>`, `<message>`, `<portType>`, `<binding>`, and `<service>` sections. The endpoint URL is inferred from the request's `Host` header.

---

### Type Mappings

The `input` and `output` maps use short type names that are converted to XSD types:

| Tina4 Type | XSD Type |
|------------|----------|
| `int`, `integer` | `xsd:int` |
| `float` | `xsd:float` |
| `double`, `number`, `numeric` | `xsd:double` |
| `string` | `xsd:string` |
| `bool`, `boolean` | `xsd:boolean` |

Unknown types default to `xsd:string`.

---

### Lifecycle Hooks

Override `onRequest` and `onResult` to add validation, logging, or transformation around every operation call.

```typescript
import { WSDLService, WSDLOp } from "tina4-nodejs";

class AuditedService extends WSDLService {
  serviceName = "AuditedService";
  serviceUrl = "/api/audited";

  onRequest(request: any): void {
    console.log(`SOAP request from ${request.headers["x-forwarded-for"] ?? "unknown"}`);
  }

  onResult(result: Record<string, unknown>): Record<string, unknown> {
    result["Timestamp"] = new Date().toISOString();
    return result;
  }

  @WSDLOp({
    description: "Health check",
    input: {},
    output: { Status: "string", Timestamp: "string" },
  })
  async Ping(): Promise<Record<string, unknown>> {
    return { Status: "ok" };
  }
}
```

---

### Testing with curl

Fetch the WSDL definition:

```bash
curl http://localhost:7148/api/calculator?wsdl
```

Send a SOAP request to the `Add` operation:

```bash
curl -X POST http://localhost:7148/api/calculator \
  -H "Content-Type: text/xml" \
  -d '<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <Add>
      <a>5</a>
      <b>3</b>
    </Add>
  </soap:Body>
</soap:Envelope>'
```

Response:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <AddResponse>
      <Result>8</Result>
    </AddResponse>
  </soap:Body>
</soap:Envelope>
```

If the operation name is wrong or the XML is malformed, the service returns a SOAP fault:

```xml
<soap:Fault>
  <faultcode>Client</faultcode>
  <faultstring>Unknown operation: Subtract</faultstring>
</soap:Fault>
```

---

### A More Complete Example

A user lookup service with multiple operations:

```typescript
import { WSDLService, WSDLOp } from "tina4-nodejs";

class UserService extends WSDLService {
  serviceName = "UserService";
  serviceUrl = "/api/users/soap";

  @WSDLOp({
    description: "Look up a user by ID",
    input: { userId: "int" },
    output: { Name: "string", Email: "string", Active: "boolean" },
  })
  async GetUser(userId: number): Promise<Record<string, unknown>> {
    // Replace with real database lookup
    return { Name: "Alice", Email: "alice@example.com", Active: true };
  }

  @WSDLOp({
    description: "Search users by name",
    input: { query: "string" },
    output: { Count: "int", Names: "string" },
  })
  async SearchUsers(query: string): Promise<Record<string, unknown>> {
    return { Count: 1, Names: "Alice" };
  }
}
```

---

### SOAP Gotchas

1. **Content-Type must be `text/xml`** -- SOAP requests are XML, not JSON.
2. **Operation name must match** -- the element name inside `<Body>` must match your method name (case-sensitive).
3. **Parameter order matters** -- values are extracted in the order declared in `input`.
4. **Namespace prefixes are handled** -- Tina4 strips namespace prefixes when matching element names, so `<ns1:Add>` works the same as `<Add>`.

---

### When to Use SOAP vs REST vs GraphQL

| Scenario | Use |
|----------|-----|
| New API for web/mobile clients | REST or GraphQL |
| Integrating with legacy enterprise systems (SAP, banks, government) | SOAP |
| Clients require a machine-readable service contract | SOAP (WSDL) |
| Simple internal microservices | REST |
| Clients with diverse data needs | GraphQL |

SOAP is rarely the right choice for new APIs, but when you need to expose a service that legacy systems can consume, Tina4 makes it straightforward -- define a class, annotate your types, and the framework handles the XML.
