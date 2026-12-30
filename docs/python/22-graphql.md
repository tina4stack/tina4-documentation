# GraphQL and SOAP

## 1. The Problem GraphQL Solves

Your mobile app needs a list of products. Each product carries a name, price, 20 image URLs, a full description, 15 review objects, and 8 fields you do not need. REST sends all of it -- 50KB of JSON when you needed 2KB. On a mobile connection, that waste stings.

Now your web dashboard needs the same products plus category, stock status, and supplier info. REST forces you to make three requests and stitch them together, or build a custom endpoint with query parameter parsing.

GraphQL ends both problems. The client asks for the fields it needs. The server returns those fields. One endpoint. One request. One response shaped to fit.

Tina4 includes a built-in GraphQL engine. No external packages. No Strawberry. No Ariadne. Part of the framework.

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

The engine ships with the framework, but it won't answer a request until you give it a route. Create `src/routes/graphql.py`:

```python
from tina4_python.graphql import GraphQL

gql = GraphQL()
gql.schema.add_query("hello", {}, "String", lambda root, args, ctx: "Hello from Tina4")
gql.register_route()
```

Every file in `src/routes/` loads at startup, so the route is there the moment the server comes up. `register_route()` will mount `POST /graphql`. If you pass a path, it uses that one. If you don't, it reads `TINA4_GRAPHQL_ENDPOINT` from `.env`, and if that isn't set either, it falls back to `/graphql`:

```python
gql.register_route("/api/graphql")   # POST /api/graphql
```

```bash
TINA4_GRAPHQL_ENDPOINT=/api/graphql
```

Start the server and send a query:

```bash
curl -X POST http://localhost:7146/graphql \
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
curl -X POST http://localhost:7146/graphql \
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

`application/json; charset=utf-8` and `Application/JSON` both pass. If the media type is right, the route will read `query` and `variables` from the body, run them with a context of `{"request": request}`, and send back the `{"data": ..., "errors": [...]}` envelope. It only answers POST: a GET to `/graphql` gets a 405.

The route is public, so a caller doesn't need a token. Section 9 shows how to lock it.

---

## 4. Defining a Schema

A GraphQL schema defines the types of data your API can return and the queries and mutations clients can execute. In Tina4 you declare it in code, on `gql.schema`.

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

```python
gql.schema.add_type("Product", {
    "id": "Int",
    "name": "String",
    "category": "String",
    "price": "Float",
    "inStock": "Boolean",
    "createdAt": "String",
})
```

Each key is a field a client may ask for, and each value is its GraphQL type. The engine will check every query against these fields before a resolver runs, so a field you leave out here can't be asked for (Section 13).

---

## 5. Writing Resolvers

A query is a name, its arguments, its return type, and the function that resolves it: `add_query(name, args, return_type, resolver)`. The engine will call the resolver with three arguments: `root` (the parent value, `None` for a top-level field), `args` (the arguments, with variables filled in) and `ctx` (the context, which carries `request` through the built-in route).

Here is `src/routes/graphql.py` with the products queries:

```python
from tina4_python.database import Database
from tina4_python.graphql import GraphQL

db = Database()
gql = GraphQL()


def product_out(row):
    """Shape a products row for the Product type."""
    if row is None:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "price": row["price"],
        "inStock": bool(row["in_stock"]),
        "createdAt": row["created_at"],
    }


gql.schema.add_type("Product", {
    "id": "Int",
    "name": "String",
    "category": "String",
    "price": "Float",
    "inStock": "Boolean",
    "createdAt": "String",
})


def resolve_products(root, args, ctx):
    rows = db.fetch("SELECT * FROM products ORDER BY id")
    return [product_out(row) for row in rows]


def resolve_product(root, args, ctx):
    row = db.fetch_one("SELECT * FROM products WHERE id = ?", [args["id"]])
    return product_out(row)


gql.schema.add_query("products", {}, "[Product]", resolve_products)
gql.schema.add_query("product", {"id": "Int!"}, "Product", resolve_product)

gql.register_route()
```

`Database()` reads `TINA4_DATABASE_URL` from `.env`. The engine won't rename or convert anything for you: when a query asks for `inStock`, it will read `inStock` off the dict the resolver returned. That's why `product_out()` turns the `in_stock` column into an `inStock` boolean.

Resolvers are plain functions. The engine calls them without awaiting, so an `async def` resolver would hand back an unawaited coroutine instead of data.

To see the schema you've built, print `gql.schema_sdl()`:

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
curl -X POST http://localhost:7146/graphql \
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
curl -X POST http://localhost:7146/graphql \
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
curl -X POST http://localhost:7146/graphql \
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

Mutations are how clients create, update, or delete data. They're declared next to the queries with `add_mutation()`, which takes the same four arguments as `add_query()`.

Add to `src/routes/graphql.py`, above the `gql.register_route()` line:

```python
gql.schema.add_type("DeleteResult", {"success": "Boolean", "message": "String"})


def resolve_create_product(root, args, ctx):
    result = db.insert("products", {
        "name": args["name"],
        "category": args.get("category") or "Uncategorized",
        "price": float(args["price"]),
        "in_stock": 1 if args.get("inStock", True) else 0,
    })
    db.commit()
    row = db.fetch_one("SELECT * FROM products WHERE id = ?", [result.last_id])
    return product_out(row)


def resolve_update_product(root, args, ctx):
    changes = {}
    if "name" in args:
        changes["name"] = args["name"]
    if "category" in args:
        changes["category"] = args["category"]
    if "price" in args:
        changes["price"] = float(args["price"])
    if "inStock" in args:
        changes["in_stock"] = 1 if args["inStock"] else 0
    if changes:
        db.update("products", changes, "id = ?", [args["id"]])
        db.commit()
    row = db.fetch_one("SELECT * FROM products WHERE id = ?", [args["id"]])
    return product_out(row)


def resolve_delete_product(root, args, ctx):
    row = db.fetch_one("SELECT id FROM products WHERE id = ?", [args["id"]])
    if row is None:
        return {"success": False, "message": "Product not found"}
    db.delete("products", "id = ?", [args["id"]])
    db.commit()
    return {"success": True, "message": "Product deleted"}


def resolve_products_by_category(root, args, ctx):
    rows = db.fetch("SELECT * FROM products WHERE category = ? ORDER BY id", [args["category"]])
    return [product_out(row) for row in rows]


gql.schema.add_mutation("createProduct",
                        {"name": "String!", "category": "String", "price": "Float!", "inStock": "Boolean"},
                        "Product", resolve_create_product)
gql.schema.add_mutation("updateProduct",
                        {"id": "Int!", "name": "String", "category": "String", "price": "Float", "inStock": "Boolean"},
                        "Product", resolve_update_product)
gql.schema.add_mutation("deleteProduct", {"id": "Int!"}, "DeleteResult", resolve_delete_product)
gql.schema.add_query("productsByCategory", {"category": "String!"}, "[Product]", resolve_products_by_category)
```

Key points:

- A `!` on an argument type makes it required. The engine will refuse the call before the resolver runs if it's missing (Section 13).
- `updateProduct` takes every field as optional, so a client can change one field and leave the rest alone. The resolver only writes the arguments that arrived.
- By convention, mutations are named with verbs: `createProduct`, `updateProduct`, `deleteProduct`.

### Testing Mutations

Create a product:

```bash
curl -X POST http://localhost:7146/graphql \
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
curl -X POST http://localhost:7146/graphql \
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
curl -X POST http://localhost:7146/graphql \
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

When the engine reaches a nested field such as `author` inside a post, it won't call another resolver. It reads `author` off the post the top-level resolver returned and applies the nested selection to that. So the resolver returns each post with its relations attached:

```python
gql.schema.add_type("User", {"id": "Int", "name": "String", "email": "String", "posts": "[Post]"})
gql.schema.add_type("Post", {
    "id": "Int",
    "title": "String",
    "body": "String",
    "published": "Boolean",
    "author": "User",
    "comments": "[Comment]",
    "commentCount": "Int",
    "createdAt": "String",
})
gql.schema.add_type("Comment", {"id": "Int", "authorName": "String", "body": "String", "createdAt": "String"})


def user_out(row):
    return {"id": row["id"], "name": row["name"], "email": row["email"]} if row else None


def comment_out(row):
    return {
        "id": row["id"],
        "authorName": row["author_name"],
        "body": row["body"],
        "createdAt": row["created_at"],
    }


def post_out(row):
    """A post with its author and comments attached."""
    if row is None:
        return None
    comments = [comment_out(c) for c in db.fetch(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id", [row["id"]])]
    author = user_out(db.fetch_one("SELECT * FROM users WHERE id = ?", [row["user_id"]]))
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "published": bool(row["published"]),
        "author": author,
        "comments": comments,
        "commentCount": len(comments),
        "createdAt": row["created_at"],
    }


def resolve_posts(root, args, ctx):
    rows = db.fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id")
    return [post_out(row) for row in rows]


gql.schema.add_query("posts", {}, "[Post]", resolve_posts)
```

The `users`, `posts` and `comments` tables are in the Solution (Section 12). Now clients can query across relationships in a single request:

```bash
curl -X POST http://localhost:7146/graphql \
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

`gql.schema.from_orm()` will read an ORM class and write the type, two queries and three mutations for it. Given the `Product` model:

```python
from tina4_python.orm import ORM, IntegerField, StringField, NumericField, BooleanField

class Product(ORM):
    table_name = "products"

    id = IntegerField(primary_key=True, auto_increment=True)
    name = StringField(required=True)
    category = StringField(default="Uncategorized")
    price = NumericField(default=0.0)
    in_stock = BooleanField(default=True)
```

```python
from tina4_python.graphql import GraphQL
from src.orm.product import Product

gql = GraphQL()
gql.schema.from_orm(Product)
gql.register_route()
```

`gql.schema_sdl()` shows what it built:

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
- The query names come from the class name in lower case: `product` and `products`. `products` returns 10 rows unless the client passes `limit`.
- The mutation arguments are all `String`, and `deleteProduct` returns `true` or `false`.

```bash
curl -X POST http://localhost:7146/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ products(limit: 2) { id name price in_stock } }"}'
```

```json
{
  "data": {
    "products": [
      {"id": 1, "name": "Wireless Keyboard", "price": 79.99, "in_stock": true},
      {"id": 2, "name": "USB-C Hub", "price": 49.99, "in_stock": true}
    ]
  }
}
```

`gql.auto_register(Product, Category)` does the same for each class it's given, unless `TINA4_GRAPHQL_AUTO_SCHEMA=false` is set in `.env` - then it registers nothing and returns 0. Anything you add with `add_query()` or `add_mutation()` under the same name afterwards replaces the generated one.

---

## 9. Securing the Endpoint

The built-in route is public: a POST with no token reaches the engine. A resolver that needs to know who's calling can read the request from `ctx["request"]`.

To require a bearer token on every GraphQL request, chain `.secure()` onto the route `register_route()` returns:

```python
gql.register_route().secure()
```

Now a request without a token gets a 401 before the engine sees it, and a request with `Authorization: Bearer <token>` goes through. Between `.secure()` and `.no_auth()`, the last call wins.

Two more checks sit in front of the engine:

- **Cross-Site Request Forgery (CSRF)** - the route doesn't opt out of the CSRF middleware. With `TINA4_CSRF=true` in `.env`, a POST that carries neither a form token nor a bearer token gets a 403 with `"code": "CSRF_INVALID"`.
- **The media type** - the 415 from Section 3. A browser will send a cross-site POST without asking the server first (a Cross-Origin Resource Sharing (CORS) preflight) only as `text/plain`, a form, or multipart. A JSON request always triggers the preflight, so a form on somebody else's site can't reach a resolver.

---

## 10. Query Variables

For production use, clients should send query variables separately from the query string. This prevents injection and allows query caching.

```bash
curl -X POST http://localhost:7146/graphql \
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

4. Serve it with `gql.register_route()`.

### Test with these queries:

```bash
# List published posts with author names
curl -X POST http://localhost:7146/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ posts { id title author { name } commentCount } }"}'

# Get a specific post with all comments
curl -X POST http://localhost:7146/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ post(id: 1) { title body author { name email } comments { authorName body } } }"}'

# Create a post
curl -X POST http://localhost:7146/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "mutation { createPost(userId: 1, title: \"GraphQL is great\", body: \"Here is why...\", published: true) { id title } }"}'

# Add a comment
curl -X POST http://localhost:7146/graphql \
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

Create `src/routes/graphql.py`:

```python
from tina4_python.database import Database
from tina4_python.graphql import GraphQL

db = Database()
gql = GraphQL()

gql.schema.add_type("User", {"id": "Int", "name": "String", "email": "String", "posts": "[Post]"})
gql.schema.add_type("Post", {
    "id": "Int",
    "title": "String",
    "body": "String",
    "published": "Boolean",
    "author": "User",
    "comments": "[Comment]",
    "commentCount": "Int",
    "createdAt": "String",
})
gql.schema.add_type("Comment", {"id": "Int", "authorName": "String", "body": "String", "createdAt": "String"})


def user_out(row):
    return {"id": row["id"], "name": row["name"], "email": row["email"]} if row else None


def comment_out(row):
    return {
        "id": row["id"],
        "authorName": row["author_name"],
        "body": row["body"],
        "createdAt": row["created_at"],
    }


def post_out(row):
    """A post with its author and comments attached."""
    if row is None:
        return None
    comments = [comment_out(c) for c in db.fetch(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id", [row["id"]])]
    author = user_out(db.fetch_one("SELECT * FROM users WHERE id = ?", [row["user_id"]]))
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "published": bool(row["published"]),
        "author": author,
        "comments": comments,
        "commentCount": len(comments),
        "createdAt": row["created_at"],
    }


def resolve_posts(root, args, ctx):
    rows = db.fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id")
    return [post_out(row) for row in rows]


def resolve_post(root, args, ctx):
    return post_out(db.fetch_one("SELECT * FROM posts WHERE id = ?", [args["id"]]))


def resolve_user(root, args, ctx):
    user = user_out(db.fetch_one("SELECT * FROM users WHERE id = ?", [args["id"]]))
    if user is not None:
        rows = db.fetch("SELECT * FROM posts WHERE user_id = ? ORDER BY id", [args["id"]])
        user["posts"] = [post_out(row) for row in rows]
    return user


def resolve_create_post(root, args, ctx):
    if db.fetch_one("SELECT id FROM users WHERE id = ?", [args["userId"]]) is None:
        raise ValueError("User not found")
    result = db.insert("posts", {
        "user_id": args["userId"],
        "title": args["title"],
        "body": args["body"],
        "published": 1 if args.get("published") else 0,
    })
    db.commit()
    return post_out(db.fetch_one("SELECT * FROM posts WHERE id = ?", [result.last_id]))


def resolve_add_comment(root, args, ctx):
    if db.fetch_one("SELECT id FROM posts WHERE id = ?", [args["postId"]]) is None:
        raise ValueError("Post not found")
    result = db.insert("comments", {
        "post_id": args["postId"],
        "author_name": args["authorName"],
        "body": args["body"],
    })
    db.commit()
    return comment_out(db.fetch_one("SELECT * FROM comments WHERE id = ?", [result.last_id]))


gql.schema.add_query("posts", {}, "[Post]", resolve_posts)
gql.schema.add_query("post", {"id": "Int!"}, "Post", resolve_post)
gql.schema.add_query("user", {"id": "Int!"}, "User", resolve_user)
gql.schema.add_mutation("createPost",
                        {"userId": "Int!", "title": "String!", "body": "String!", "published": "Boolean"},
                        "Post", resolve_create_post)
gql.schema.add_mutation("addComment",
                        {"postId": "Int!", "authorName": "String!", "body": "String!"},
                        "Comment", resolve_add_comment)

gql.register_route()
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
- **Scalar type checking**: `Int` must be numeric, `Boolean` must be bool, `String` must be scalar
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

- A field must be declared on its type. Asking `Product` for a field `add_type()` didn't declare gets `Cannot query field "x" on type "T".`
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

The directives read `user` from the context. The built-in route only puts `request` there, so serve the queries that use directives from a route of your own that adds the user:

```python
from tina4_python.core.router import post

gql.schema.add_type("Employee", {"name": "String", "salary": "Float"})
gql.schema.add_query("employees", {}, "[Employee]",
                     lambda root, args, ctx: [{"name": "Alice", "salary": 52000.0}])
gql.schema.add_query("profile", {}, "String", lambda root, args, ctx: "your profile")
gql.schema.add_query("registrationBanner", {}, "String", lambda root, args, ctx: "Sign up today")


@post("/api/graphql")
async def graphql_with_user(request, response):
    body = request.body or {}
    context = {"request": request, "user": request.user}
    result = gql.execute(body.get("query", ""), body.get("variables") or {}, context)
    return response(result)
```

Python secures a POST route by default, so this one answers 401 without a bearer token. With a valid token, `request.user` holds the token's payload, and `@role` compares its `role` key.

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

**Cause:** The field isn't in the type's `add_type()` declaration, or its name is spelt differently. GraphQL is case-sensitive.

**Fix:** Add the field to the type, or correct the query. Returning the value from the resolver isn't enough - the type decides what a client may ask for.

### 3. Must Have a Selection of Subfields

**Problem:** A query fails with `Field "x" of type "T" must have a selection of subfields.`

**Cause:** The field returns an object type, and the query didn't say which of its fields to send.

**Fix:** Name the fields: `{ product(id: 1) { id name } }`, not `{ product(id: 1) }`.

### 4. A Field Comes Back Null

**Problem:** A declared field is always `null`, even though the data exists.

**Cause:** The engine reads the field by its exact name off the value the resolver returned. A row with an `in_stock` column has no `inStock` key.

**Fix:** Shape the row in the resolver, the way `product_out()` does, so its keys match the type's field names.

### 5. An Async Resolver Returns Nothing Useful

**Problem:** A field holds a coroutine instead of data, and Python warns that a coroutine was never awaited.

**Cause:** The resolver is an `async def`. The engine calls resolvers without awaiting them.

**Fix:** Write resolvers as plain `def` functions.

### 6. N+1 Query Problem

**Problem:** Loading 50 posts with their authors generates 101 database queries (1 for the posts, plus an author and a comments query per post).

**Cause:** `post_out()` loads the relations one post at a time.

**Fix:** Load the relations for all the posts in one query each (`WHERE post_id IN (...)`) and attach them in Python. The engine also puts the field's sub-selection in `ctx["__selections"]`, so a resolver can skip loading a relation the client didn't ask for.

### 7. 401 After Securing the Route

**Problem:** Requests that worked now get a 401.

**Cause:** `register_route().secure()` requires a bearer token on every request.

**Fix:** Send `Authorization: Bearer <token>`, or drop `.secure()` and check the caller in the resolvers that need it.

### 8. Errors Say "Internal server error"

**Problem:** A resolver raises `ValueError("User not found")`, but the client sees `Internal server error`.

**Cause:** Outside debug mode the engine logs the real message and sends the client a generic one, so a database error can't leak through a resolver.

**Fix:** That's the intended behaviour in production. With `TINA4_DEBUG=true` the client sees the resolver's own message. To send a message on purpose, return it as data - the way `deleteProduct` returns `{"success": False, "message": "Product not found"}`.

### 9. Type Mismatch Between Schema and Resolver

**Problem:** A field declared as `Int` receives a string from the resolver.

**Cause:** Python's dynamic typing means your resolver might return `"42"` (a string) for an `Int` field. The engine checks argument types, not the values a resolver returns.

**Fix:** Cast in the resolver, the way `product_out()` turns the `in_stock` column into `bool(row["in_stock"])`.

---

## 16. SOAP / WSDL Services

### What is SOAP?

SOAP (Simple Object Access Protocol) is an XML-based messaging protocol for exchanging structured data between systems. It predates REST and GraphQL, but remains common in enterprise integrations -- banking, healthcare, government, and ERP systems all rely on SOAP services.

A WSDL (Web Services Description Language) file describes a SOAP service: what operations are available, what parameters they accept, and what they return. Clients use the WSDL to auto-generate code for calling the service.

Tina4 includes a zero-dependency SOAP 1.1 server that generates WSDL definitions automatically from Python classes and type annotations. No XML authoring required.

---

### Defining a SOAP Service

Create a class that extends `WSDL`. Each method decorated with `@wsdl_operation` becomes a SOAP operation. The decorator takes a dict describing the response fields and their types.

```python
from tina4_python.wsdl import WSDL, wsdl_operation
from tina4_python.core.router import get, post

class Calculator(WSDL):
    @wsdl_operation({"Result": int})
    def Add(self, a: int, b: int):
        return {"Result": a + b}

    @wsdl_operation({"Result": int})
    def Multiply(self, a: int, b: int):
        return {"Result": a * b}

@get("/calculator")
@post("/calculator")
async def calculator_endpoint(request, response):
    service = Calculator(request)
    return response(service.handle())
```

That is the entire service. The `handle()` method inspects the request:

- **GET** (or `?wsdl` query parameter) -- returns the auto-generated WSDL definition
- **POST** with SOAP XML body -- parses the XML, finds the operation, converts parameters, calls the method, and returns a SOAP XML response

### Type Annotations Map to XSD

Python type annotations on method parameters control how incoming XML values are converted. The WSDL generator also uses them to produce correct XSD type declarations.

| Python type | XSD type |
|-------------|----------|
| `str` | `xsd:string` |
| `int` | `xsd:int` |
| `float` | `xsd:double` |
| `bool` | `xsd:boolean` |
| `bytes` | `xsd:base64Binary` |
| `List[T]` | Element of type T (repeated) |
| `Optional[T]` | Type T (nillable) |

### A More Complete Example

```python
from typing import List, Optional
from tina4_python.wsdl import WSDL, wsdl_operation
from tina4_python.core.router import get, post

class UserService(WSDL):
    @wsdl_operation({"Name": str, "Email": str, "Active": bool})
    def GetUser(self, user_id: int):
        user = User.find(user_id)
        if user:
            return {
                "Name": user.name,
                "Email": user.email,
                "Active": bool(user.active),
            }
        return {"Name": "", "Email": "", "Active": False}

    @wsdl_operation({"Total": int, "Average": float, "Error": Optional[str]})
    def SumList(self, Numbers: List[int]):
        if not Numbers:
            return {"Total": 0, "Average": 0.0, "Error": "Empty list"}
        return {
            "Total": sum(Numbers),
            "Average": sum(Numbers) / len(Numbers),
            "Error": None,
        }

@get("/api/users/soap")
@post("/api/users/soap")
async def user_soap(request, response):
    service = UserService(request)
    return response(service.handle())
```

### Lifecycle Hooks

Override `on_request` and `on_result` to add validation, logging, or transformation around every operation call.

```python
class AuditedService(WSDL):
    def on_request(self, request):
        print(f"SOAP request from {request.headers.get('x-forwarded-for', 'unknown')}")

    def on_result(self, result):
        result["Timestamp"] = datetime.now().isoformat()
        return result

    @wsdl_operation({"Status": str, "Timestamp": str})
    def Ping(self):
        return {"Status": "ok"}
```

### Testing with curl

Fetch the WSDL definition:

```bash
curl http://localhost:7146/calculator?wsdl
```

Call the Add operation with a SOAP request:

```bash
curl -X POST http://localhost:7146/calculator \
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

### When to Use SOAP vs REST vs GraphQL

| Scenario | Use |
|----------|-----|
| New API for web/mobile clients | REST or GraphQL |
| Integrating with legacy enterprise systems (SAP, banks, government) | SOAP |
| Clients require a machine-readable service contract | SOAP (WSDL) |
| Simple internal microservices | REST |
| Clients with diverse data needs | GraphQL |

SOAP is rarely the right choice for new APIs, but when you need to expose a service that legacy systems can consume, Tina4 makes it straightforward -- define a class, annotate your types, and the framework handles the XML.
