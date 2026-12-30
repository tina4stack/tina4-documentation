# GraphQL

## 1. The Problem GraphQL Solves

Your mobile app needs a list of products. Each product has a name, price, 20 image URLs, a full description, 15 review objects, and 8 other fields you do not need right now. REST sends all of it. 50KB of JSON when you needed 2KB. On a spotty mobile connection, that wasted bandwidth matters.

Now your web dashboard needs the same products plus the category, stock status, and supplier info. REST forces you into three requests (products, categories, suppliers) stitched together on the client, or a custom endpoint with query parameter parsing on the server.

GraphQL solves both problems. The client asks for the fields it needs. The server returns those fields. One endpoint. One request. One response with the right shape.

Tina4 includes a built-in GraphQL engine. No external packages. No Apollo Server. No `graphql-php` library. Part of the framework.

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

The engine ships with the framework, but it won't answer a request until you give it a route. Create `src/routes/graphql.php`:

```php
<?php
use Tina4\GraphQL;

$gql = new GraphQL();
$gql->addQuery("hello", [], "String", fn($root, $args, $ctx) => "Hello from Tina4");
$gql->register();
```

Every file in `src/routes/` loads at startup, so the route is there the moment the server comes up. `register()` will mount `POST /graphql`. If you pass a path, it uses that one. If you don't, it reads `TINA4_GRAPHQL_ENDPOINT` from `.env`, and if that isn't set either, it falls back to `/graphql`:

```php
$gql->register("/api/graphql");   // POST /api/graphql
```

```bash
TINA4_GRAPHQL_ENDPOINT=/api/graphql
```

Start the server and send a query:

```bash
curl -X POST http://localhost:7145/graphql \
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
curl -X POST http://localhost:7145/graphql \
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

`application/json; charset=utf-8` and `Application/JSON` both pass. If the media type is right, the route will read `query` and `variables` from the body, run them with a context of `["request" => $request]`, and send back the `{"data": ..., "errors": [...]}` envelope. It only answers POST: a GET to `/graphql` gets a 405.

The route is public, so a caller doesn't need a token. Section 9 shows how to lock it.

---

## 4. Defining a Schema

A GraphQL schema defines the types of data your API can return and the queries and mutations clients can execute. In Tina4 you declare it in code, on the `GraphQL` object.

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

```php
$gql->addType("Product", [
    "id" => "Int",
    "name" => "String",
    "category" => "String",
    "price" => "Float",
    "inStock" => "Boolean",
    "createdAt" => "String",
]);
```

Each key is a field a client may ask for, and each value is its GraphQL type. The engine will check every query against these fields before a resolver runs, so a field you leave out here can't be asked for (Section 13).

---

## 5. Writing Resolvers

A query is a name, its arguments, its return type, and the function that resolves it: `addQuery($name, $args, $returnType, $resolver)`. The engine will call the resolver with three arguments: `$root` (the parent value, `null` for a top-level field), `$args` (the arguments, with variables filled in) and `$ctx` (the context, which carries `request` through the built-in route).

Here is `src/routes/graphql.php` with the products queries:

```php
<?php
use Tina4\Database\Database;
use Tina4\GraphQL;

$db = Database::getConnection();
$gql = new GraphQL();

// Shape a products row for the Product type.
$productOut = function (?array $row): ?array {
    if ($row === null) {
        return null;
    }
    return [
        "id" => (int) $row["id"],
        "name" => $row["name"],
        "category" => $row["category"],
        "price" => (float) $row["price"],
        "inStock" => (bool) $row["in_stock"],
        "createdAt" => $row["created_at"],
    ];
};

$gql->addType("Product", [
    "id" => "Int",
    "name" => "String",
    "category" => "String",
    "price" => "Float",
    "inStock" => "Boolean",
    "createdAt" => "String",
]);

$gql->addQuery("products", [], "[Product]", function ($root, $args, $ctx) use ($db, $productOut) {
    $rows = $db->fetch("SELECT * FROM products ORDER BY id");
    return array_map($productOut, $rows->toArray());
});

$gql->addQuery("product", ["id" => "Int!"], "Product", function ($root, $args, $ctx) use ($db, $productOut) {
    return $productOut($db->fetchOne("SELECT * FROM products WHERE id = ?", [$args["id"]]));
});

$gql->register();
```

`Database::getConnection()` reads `TINA4_DATABASE_URL` from `.env`. The engine won't rename or convert anything for you: when a query asks for `inStock`, it will read `inStock` off the array the resolver returned. That's why `$productOut` turns the `in_stock` column into an `inStock` boolean.

A resolver is an ordinary closure, so it only sees the outer variables its `use (...)` list names. Leave `$db` out of it and the resolver fails with `Undefined variable $db`.

To see the schema you've built, echo `$gql->schemaSdl()`:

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
curl -X POST http://localhost:7145/graphql \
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
curl -X POST http://localhost:7145/graphql \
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
curl -X POST http://localhost:7145/graphql \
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

Add to `src/routes/graphql.php`, above the `$gql->register();` line:

```php
$gql->addType("DeleteResult", ["success" => "Boolean", "message" => "String"]);

$gql->addMutation("createProduct",
    ["name" => "String!", "category" => "String", "price" => "Float!", "inStock" => "Boolean"],
    "Product",
    function ($root, $args, $ctx) use ($db, $productOut) {
        $result = $db->insert("products", [
            "name" => $args["name"],
            "category" => $args["category"] ?? "Uncategorized",
            "price" => (float) $args["price"],
            "in_stock" => ($args["inStock"] ?? true) ? 1 : 0,
        ]);
        return $productOut($db->fetchOne("SELECT * FROM products WHERE id = ?", [$result->lastId]));
    });

$gql->addMutation("updateProduct",
    ["id" => "Int!", "name" => "String", "category" => "String", "price" => "Float", "inStock" => "Boolean"],
    "Product",
    function ($root, $args, $ctx) use ($db, $productOut) {
        $changes = [];
        foreach (["name" => "name", "category" => "category"] as $arg => $column) {
            if (array_key_exists($arg, $args)) {
                $changes[$column] = $args[$arg];
            }
        }
        if (array_key_exists("price", $args)) {
            $changes["price"] = (float) $args["price"];
        }
        if (array_key_exists("inStock", $args)) {
            $changes["in_stock"] = $args["inStock"] ? 1 : 0;
        }
        if ($changes) {
            $db->update("products", $changes, "id = ?", [$args["id"]]);
        }
        return $productOut($db->fetchOne("SELECT * FROM products WHERE id = ?", [$args["id"]]));
    });

$gql->addMutation("deleteProduct", ["id" => "Int!"], "DeleteResult", function ($root, $args, $ctx) use ($db) {
    if ($db->fetchOne("SELECT id FROM products WHERE id = ?", [$args["id"]]) === null) {
        return ["success" => false, "message" => "Product not found"];
    }
    $db->delete("products", "id = ?", [$args["id"]]);
    return ["success" => true, "message" => "Product deleted"];
});

$gql->addQuery("productsByCategory", ["category" => "String!"], "[Product]",
    function ($root, $args, $ctx) use ($db, $productOut) {
        $rows = $db->fetch("SELECT * FROM products WHERE category = ? ORDER BY id", [$args["category"]]);
        return array_map($productOut, $rows->toArray());
    });
```

Key points:

- A `!` on an argument type makes it required. The engine will refuse the call before the resolver runs if it's missing (Section 13).
- `updateProduct` takes every field as optional, so a client can change one field and leave the rest alone. The resolver only writes the arguments that arrived.
- Each write commits on its own, because Tina4 opens connections with autocommit on.
- By convention, mutations are named with verbs: `createProduct`, `updateProduct`, `deleteProduct`.

### Testing Mutations

Create a product:

```bash
curl -X POST http://localhost:7145/graphql \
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
curl -X POST http://localhost:7145/graphql \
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
curl -X POST http://localhost:7145/graphql \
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

```php
$gql->addType("User", ["id" => "Int", "name" => "String", "email" => "String", "posts" => "[Post]"]);
$gql->addType("Post", [
    "id" => "Int",
    "title" => "String",
    "body" => "String",
    "published" => "Boolean",
    "author" => "User",
    "comments" => "[Comment]",
    "commentCount" => "Int",
    "createdAt" => "String",
]);
$gql->addType("Comment", ["id" => "Int", "authorName" => "String", "body" => "String", "createdAt" => "String"]);

$userOut = fn(?array $row): ?array => $row === null ? null
    : ["id" => (int) $row["id"], "name" => $row["name"], "email" => $row["email"]];

$commentOut = fn(array $row): array => [
    "id" => (int) $row["id"],
    "authorName" => $row["author_name"],
    "body" => $row["body"],
    "createdAt" => $row["created_at"],
];

// A post with its author and comments attached.
$postOut = function (?array $row) use ($db, $userOut, $commentOut): ?array {
    if ($row === null) {
        return null;
    }
    $comments = array_map($commentOut, $db->fetch(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id", [$row["id"]])->toArray());
    return [
        "id" => (int) $row["id"],
        "title" => $row["title"],
        "body" => $row["body"],
        "published" => (bool) $row["published"],
        "author" => $userOut($db->fetchOne("SELECT * FROM users WHERE id = ?", [$row["user_id"]])),
        "comments" => $comments,
        "commentCount" => count($comments),
        "createdAt" => $row["created_at"],
    ];
};

$gql->addQuery("posts", [], "[Post]", function ($root, $args, $ctx) use ($db, $postOut) {
    $rows = $db->fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id");
    return array_map($postOut, $rows->toArray());
});
```

The `users`, `posts` and `comments` tables are in the Solution (Section 12). Now clients can query across relationships in a single request:

```bash
curl -X POST http://localhost:7145/graphql \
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

`$gql->fromOrm()` will take an ORM model, read its table's columns, and write the type, two queries and three mutations for it. Given the `Product` model in `src/orm/Product.php`:

```php
<?php
use Tina4\ORM;

class Product extends ORM
{
    public string $tableName = "products";
    public string $primaryKey = "id";

    public ?int $id = null;
    public string $name = "";
    public string $category = "Uncategorized";
    public float $price = 0.0;
    public int $inStock = 1;
}
```

```php
<?php
use Tina4\GraphQL;

$gql = new GraphQL();
$gql->fromOrm(new Product());
$gql->register();
```

`$gql->schemaSdl()` shows what it built:

```graphql
type Product {
  id: ID
  name: String
  category: String
  price: Float
  in_stock: Int
  created_at: String
}

type Query {
  product(id: ID!): Product
  products(limit: Int, offset: Int): [Product]
}

type Mutation {
  createProduct(name: String, category: String, price: String, in_stock: String, created_at: String): Product
  updateProduct(id: ID!, name: String, category: String, price: String, in_stock: String, created_at: String): Product
  deleteProduct(id: ID!): Boolean
}
```

- The fields are the table's columns, so `in_stock` and `created_at` stay snake_case, and an `INTEGER` column is an `Int`.
- The query names come from the class name with a lower-case first letter: `product` and `products`. `products` returns 10 rows unless the client passes `limit`.
- The mutation arguments are all `String`, and `deleteProduct` returns `true` or `false`.

```bash
curl -X POST http://localhost:7145/graphql \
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

With `TINA4_GRAPHQL_AUTO_SCHEMA=false` in `.env`, `fromOrm()` adds nothing. Anything you add with `addQuery()` or `addMutation()` under the same name afterwards replaces the generated one.

---

## 9. Securing the Endpoint

The built-in route is public: a POST with no token reaches the engine. A resolver that needs to know who's calling can read the request from `$ctx["request"]`.

To require a bearer token on every GraphQL request, chain `->secure()` onto the route `register()` returns:

```php
$gql->register()->secure();
```

Now a request without a token gets a 401 before the engine sees it, and a request with `Authorization: Bearer <token>` goes through. Between `->secure()` and `->noAuth()`, the last call wins. Chain it straight onto `register()`: the modifier applies to the route registered last.

Two more checks sit in front of the engine:

- **Cross-Site Request Forgery (CSRF)** - the route doesn't opt out of the CSRF middleware. With `TINA4_CSRF=true` in `.env`, a POST that carries neither a form token nor a bearer token gets a 403 with `"code": "CSRF_INVALID"`.
- **The media type** - the 415 from Section 3. A browser will send a cross-site POST without asking the server first (a Cross-Origin Resource Sharing (CORS) preflight) only as `text/plain`, a form, or multipart. A JSON request always triggers the preflight, so a form on somebody else's site can't reach a resolver.

---

## 10. Query Variables

For production use, clients should send query variables separately from the query string. This prevents injection and allows query caching.

```bash
curl -X POST http://localhost:7145/graphql \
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

4. Serve it with `$gql->register()`.

### Test with these queries:

```bash
# List published posts with author names
curl -X POST http://localhost:7145/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ posts { id title author { name } commentCount } }"}'

# Get a specific post with all comments
curl -X POST http://localhost:7145/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "{ post(id: 1) { title body author { name email } comments { authorName body } } }"}'

# Create a post
curl -X POST http://localhost:7145/graphql \
  -H "Content-Type: application/json" \
  -d '{"query": "mutation { createPost(userId: 1, title: \"GraphQL is great\", body: \"Here is why...\", published: true) { id title } }"}'

# Add a comment
curl -X POST http://localhost:7145/graphql \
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

Create `src/routes/graphql.php`:

```php
<?php
use Tina4\Database\Database;
use Tina4\GraphQL;

$db = Database::getConnection();
$gql = new GraphQL();

$gql->addType("User", ["id" => "Int", "name" => "String", "email" => "String", "posts" => "[Post]"]);
$gql->addType("Post", [
    "id" => "Int",
    "title" => "String",
    "body" => "String",
    "published" => "Boolean",
    "author" => "User",
    "comments" => "[Comment]",
    "commentCount" => "Int",
    "createdAt" => "String",
]);
$gql->addType("Comment", ["id" => "Int", "authorName" => "String", "body" => "String", "createdAt" => "String"]);

$userOut = fn(?array $row): ?array => $row === null ? null
    : ["id" => (int) $row["id"], "name" => $row["name"], "email" => $row["email"]];

$commentOut = fn(array $row): array => [
    "id" => (int) $row["id"],
    "authorName" => $row["author_name"],
    "body" => $row["body"],
    "createdAt" => $row["created_at"],
];

// A post with its author and comments attached.
$postOut = function (?array $row) use ($db, $userOut, $commentOut): ?array {
    if ($row === null) {
        return null;
    }
    $comments = array_map($commentOut, $db->fetch(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id", [$row["id"]])->toArray());
    return [
        "id" => (int) $row["id"],
        "title" => $row["title"],
        "body" => $row["body"],
        "published" => (bool) $row["published"],
        "author" => $userOut($db->fetchOne("SELECT * FROM users WHERE id = ?", [$row["user_id"]])),
        "comments" => $comments,
        "commentCount" => count($comments),
        "createdAt" => $row["created_at"],
    ];
};

$gql->addQuery("posts", [], "[Post]", function ($root, $args, $ctx) use ($db, $postOut) {
    $rows = $db->fetch("SELECT * FROM posts WHERE published = 1 ORDER BY id");
    return array_map($postOut, $rows->toArray());
});

$gql->addQuery("post", ["id" => "Int!"], "Post", function ($root, $args, $ctx) use ($db, $postOut) {
    return $postOut($db->fetchOne("SELECT * FROM posts WHERE id = ?", [$args["id"]]));
});

$gql->addQuery("user", ["id" => "Int!"], "User", function ($root, $args, $ctx) use ($db, $userOut, $postOut) {
    $user = $userOut($db->fetchOne("SELECT * FROM users WHERE id = ?", [$args["id"]]));
    if ($user !== null) {
        $rows = $db->fetch("SELECT * FROM posts WHERE user_id = ? ORDER BY id", [$args["id"]]);
        $user["posts"] = array_map($postOut, $rows->toArray());
    }
    return $user;
});

$gql->addMutation("createPost",
    ["userId" => "Int!", "title" => "String!", "body" => "String!", "published" => "Boolean"],
    "Post",
    function ($root, $args, $ctx) use ($db, $postOut) {
        if ($db->fetchOne("SELECT id FROM users WHERE id = ?", [$args["userId"]]) === null) {
            throw new \RuntimeException("User not found");
        }
        $result = $db->insert("posts", [
            "user_id" => $args["userId"],
            "title" => $args["title"],
            "body" => $args["body"],
            "published" => !empty($args["published"]) ? 1 : 0,
        ]);
        return $postOut($db->fetchOne("SELECT * FROM posts WHERE id = ?", [$result->lastId]));
    });

$gql->addMutation("addComment",
    ["postId" => "Int!", "authorName" => "String!", "body" => "String!"],
    "Comment",
    function ($root, $args, $ctx) use ($db, $commentOut) {
        if ($db->fetchOne("SELECT id FROM posts WHERE id = ?", [$args["postId"]]) === null) {
            throw new \RuntimeException("Post not found");
        }
        $result = $db->insert("comments", [
            "post_id" => $args["postId"],
            "author_name" => $args["authorName"],
            "body" => $args["body"],
        ]);
        return $commentOut($db->fetchOne("SELECT * FROM comments WHERE id = ?", [$result->lastId]));
    });

$gql->register();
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
| `@auth` | Field requires any authenticated user (`$ctx["user"]` is set) |
| `@role(role: "admin")` | Field requires a specific role (`$ctx["user"]["role"]` matches) |
| `@guest` | Field is only accessible to unauthenticated users |

### Passing Auth Context

The directives read `user` from the context. The built-in route only puts `request` there, so serve the queries that use directives from a route of your own that adds the user:

```php
$gql->addType("Employee", ["name" => "String", "salary" => "Float"]);
$gql->addQuery("employees", [], "[Employee]", fn($root, $args, $ctx) => [["name" => "Alice", "salary" => 52000.0]]);
$gql->addQuery("profile", [], "String", fn($root, $args, $ctx) => "your profile");
$gql->addQuery("registrationBanner", [], "String", fn($root, $args, $ctx) => "Sign up today");

\Tina4\Router::post("/api/graphql", function (\Tina4\Request $request, \Tina4\Response $response) use ($gql) {
    $body = is_array($request->body) ? $request->body : [];
    $context = ["request" => $request, "user" => $request->user];
    $result = $gql->execute((string) ($body["query"] ?? ""), $body["variables"] ?? [], $context);
    return $response->json($result);
});
```

PHP secures a POST route by default, so this one answers 401 without a bearer token. With a valid token, `$request->user` holds the token's payload, and `@role` compares its `role` key.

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

**Fix:** Shape the row in the resolver, the way `$productOut` does, so its keys match the type's field names.

### 5. Undefined Variable in a Resolver

**Problem:** A resolver fails, and with `TINA4_DEBUG=true` the error reads `Undefined variable $db`.

**Cause:** A PHP closure doesn't see the variables around it unless its `use (...)` list names them.

**Fix:** Add the variable to the closure: `function ($root, $args, $ctx) use ($db) { ... }`.

### 6. N+1 Query Problem

**Problem:** Loading 50 posts with their authors generates 101 database queries (1 for the posts, plus an author and a comments query per post).

**Cause:** `$postOut` loads the relations one post at a time.

**Fix:** Load the relations for all the posts in one query each (`WHERE post_id IN (...)`) and attach them in PHP. The engine also puts the field's sub-selection in `$ctx["__selections"]`, so a resolver can skip loading a relation the client didn't ask for.

### 7. 401 After Securing the Route

**Problem:** Requests that worked now get a 401.

**Cause:** `$gql->register()->secure()` requires a bearer token on every request.

**Fix:** Send `Authorization: Bearer <token>`, or drop `->secure()` and check the caller in the resolvers that need it.

### 8. Errors Say "Internal server error"

**Problem:** A resolver throws `new \RuntimeException("User not found")`, but the client sees `Internal server error`.

**Cause:** Outside debug mode the engine logs the real message and sends the client a generic one, so a database error can't leak through a resolver.

**Fix:** That's the intended behaviour in production. With `TINA4_DEBUG=true` the client sees the resolver's own message. To send a message on purpose, return it as data - the way `deleteProduct` returns `["success" => false, "message" => "Product not found"]`.

### 9. Type Mismatch Between Schema and Resolver

**Problem:** A field declared as `Int` receives a string from the resolver.

**Cause:** A database driver may hand a number back as a string, and the engine checks argument types, not the values a resolver returns.

**Fix:** Cast in the resolver, the way `$productOut` uses `(int)`, `(float)` and `(bool)`.
