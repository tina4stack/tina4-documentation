# Deployment

## 1. From Development to Production

The app works on `localhost:7147`. Now it needs to run around the clock on a real server. Handle thousands of concurrent users. Survive restarts. Hold steady on memory. The gap between "works on my machine" and "works in production" is where projects stumble.

This chapter covers everything for a production deployment: environment configuration, the production server, Docker packaging, health checks, graceful shutdown, SSL/TLS, scaling, and monitoring.

When you run `tina4 init`, the framework generates a production-ready `Dockerfile` and `.dockerignore` in your project root. The Dockerfile uses a multi-stage build: the first stage installs gem dependencies and the second stage copies only the runtime artifacts into a slim image. You do not need to write a Dockerfile from scratch -- the generated one is a solid starting point.

---

## 2. Production .env Configuration

Development defaults optimize for debugging. Production defaults optimize for performance and security. The first deployment step: configure `.env` for production.

Create a production `.env`:

```bash
# Core
TINA4_DEBUG=false
TINA4_LOG_LEVEL=WARNING
TINA4_PORT=7147

# Database
TINA4_DATABASE_URL=sqlite:///data/app.db

# Security
TINA4_CORS_ORIGINS=https://yourdomain.com
TINA4_SECRET=your-long-random-secret-at-least-32-characters
TINA4_RATE_LIMIT=120
TINA4_TRUSTED_PROXIES=127.0.0.1

# Performance
TINA4_TEMPLATE_CACHE_TTL=true

```

### Key Differences from Development

| Setting | Development | Production | Why |
|---------|------------|------------|-----|
| `TINA4_DEBUG` | `true` | `false` | Hides stack traces, disables toolbar |
| `TINA4_LOG_LEVEL` | `ALL` | `WARNING` | Reduces log noise |
| `TINA4_CORS_ORIGINS` | Your dev front end (for example `http://localhost:3000`), or empty | Your domain | Only listed origins can call the API from a browser |

### Sensitive Values

Production secrets never go into version control. The `.env` file is gitignored by default. For deployment, use environment variables from your hosting platform, CI/CD secrets, or a secrets manager.

```bash
# Docker: pass env vars at runtime
docker run -e TINA4_SECRET=your-secret -e TINA4_DATABASE_URL=sqlite:///data/app.db my-app

# Fly.io: set secrets
fly secrets set TINA4_SECRET=your-secret

# Railway: use the dashboard or CLI
railway variables set TINA4_SECRET=your-secret
```

---

## 3. The Production Server

Tina4 Ruby serves HTTP itself. `tina4 serve --production` boots the same built-in server you used in development, with debug switched off, so there's no server gem to install and nothing to configure before the first deploy.

Follow one request through it. The server will accept the connection on its own thread and read the request head. If the head grows past `TINA4_MAX_REQUEST_HEADER` bytes before the blank line turns up, the server will answer 431 and hang up. If the head declares a `Content-Length` over `TINA4_MAX_UPLOAD_SIZE`, it will answer 413 before a single body byte is read, and a chunked body will be counted as it streams in and cut off the moment it passes the cap. If the client goes quiet halfway through for `TINA4_REQUEST_TIMEOUT` seconds, it will get 408. Everything else will be handed to your routes, and the connection will stay open for the browser's next request.

| Variable | Default | What it bounds |
|----------|---------|----------------|
| `TINA4_MAX_REQUEST_HEADER` | `65536` | Bytes in the request head |
| `TINA4_MAX_UPLOAD_SIZE` | `10485760` | Bytes in the request body, declared or streamed |
| `TINA4_REQUEST_TIMEOUT` | `30` | Seconds a client may stay silent mid-request (`0` switches it off) |
| `TINA4_SHUTDOWN_TIMEOUT` | `30` | Seconds a graceful shutdown waits for requests in flight |

Every refusal is a small JSON body such as `{"error":"Invalid Content-Length"}`, sent with the usual security headers and `Connection: close`. A response header carrying a carriage return, a line feed or a NUL byte is never written: `response.header` raises `ArgumentError` when you set it, and the server answers 500 rather than put it on the wire.

### Running Puma Instead

Puma isn't a Tina4 dependency. If you want it, add it to your own `Gemfile`:

```ruby
gem "puma"
```

After `bundle install`, `tina4 serve --production` will find it and hand the app over. `TINA4_SHUTDOWN_TIMEOUT` is wired into Puma's own shutdown, and Tina4 still closes your database connections and WebSocket clients on the way out. Set `TINA4_DEFAULT_WEBSERVER=true` to keep the built-in server even when Puma is installed.

To run Puma with its own settings, such as several worker processes, give it a `config.ru`:

```ruby
# config.ru
require "tina4"
Tina4.initialize!(__dir__)
run Tina4::RackApp.new(root_dir: __dir__)
```

Then create `config/puma.rb`:

```ruby
# Port
port ENV.fetch("TINA4_PORT", 7147)

# Workers (processes) -- set to number of CPU cores
workers ENV.fetch("WEB_CONCURRENCY", 2)

# Threads per worker - Puma's own config var, not a Tina4 setting.
threads_count = ENV.fetch("PUMA_MAX_THREADS", 5)
threads threads_count, threads_count

# Environment
environment ENV.fetch("RACK_ENV", "production")

# Preload app for faster worker boot
preload_app!

# PID file
pidfile ENV.fetch("PIDFILE", "tmp/pids/server.pid")

# Logging
stdout_redirect "logs/puma.stdout.log", "logs/puma.stderr.log", true

# Worker timeout
worker_timeout 60

# Graceful shutdown
on_worker_boot do
  # Re-establish the database connection after fork: close the inherited
  # connection and rebind a fresh one from TINA4_DATABASE_URL.
  Tina4.database&.close
  Tina4.bind_database(Tina4::Database.from_env)
end
```

Start it with:

```bash
TINA4_OVERRIDE_CLIENT=true bundle exec puma -C config/puma.rb
```

### How Many Workers?

Start with `(2 * CPU cores) + 1`:

| CPU Cores | Workers | Use Case |
|-----------|---------|----------|
| 1 | 3 | Small VPS, hobbyist |
| 2 | 5 | Small production app |
| 4 | 9 | Medium production app |
| 8 | 17 | High-traffic app |

The worker count only applies to Puma. The built-in server runs one process and serves each connection on its own thread.

---

## 4. Docker Deployment

Docker is the most portable deployment path. Your app runs the same way on your laptop, in CI, and on the production server.

### Dockerfile

```dockerfile
FROM ruby:4.0-slim

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libsqlite3-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install gems (copy lock file for better layer caching)
COPY Gemfile Gemfile.lock ./
RUN bundle install --without development test

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p data logs secrets tmp/pids

# Expose port
EXPOSE 7147

# No tina4 CLI supervises a container, so allow the direct start
ENV TINA4_OVERRIDE_CLIENT=true

# Health check
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:7147/health || exit 1

# Production mode: Puma if the Gemfile has it, otherwise the built-in server
CMD ["bundle", "exec", "tina4ruby", "start", "-p", "7147", "-h", "0.0.0.0", "--production"]
```

### .dockerignore

```
.git
.env
*.gem
.bundle
tmp
log
data/*.db
logs/*.log
.claude
node_modules
spec
```

### Docker Compose

For a complete setup with supporting services:

```yaml
services:
  app:
    build: .
    ports:
      - "7147:7147"
    environment:
      - TINA4_DEBUG=false
      - TINA4_LOG_LEVEL=WARNING
      - TINA4_SECRET=${TINA4_SECRET}
      - TINA4_DATABASE_URL=sqlite:///data/app.db
      - TINA4_CACHE_BACKEND=redis
      - TINA4_CACHE_URL=redis://redis:6379
    volumes:
      - app-data:/app/data
      - app-logs:/app/logs
    depends_on:
      - redis
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:7147/health"]
      interval: 30s
      timeout: 5s
      retries: 3

  worker:
    build: .
    command: tina4 queue work
    environment:
      - TINA4_DATABASE_URL=sqlite:///data/app.db
    volumes:
      - app-data:/app/data
    depends_on:
      - app
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    restart: unless-stopped

volumes:
  app-data:
  app-logs:
  redis-data:
```

### Building and Running

```bash
# Build the image
docker compose build

# Start everything
docker compose up -d

# View logs
docker compose logs -f app

# Stop everything
docker compose down
```

---

## 5. Health Checks

Tina4 registers a liveness endpoint for you, so there is no route to write. It answers at
`/__health` (move it with `TINA4_HEALTH_PATH`) and always at `/health` as well, so a probe
written for either path keeps working.

```bash
curl http://localhost:7147/health
```

In production (`TINA4_DEBUG=false`) the body is exactly:

```json
{"status": "ok", "uptime": 3600.25, "framework": "tina4-ruby"}
```

With `TINA4_DEBUG=true` it also carries `"version"`, the exact framework release. Production
leaves it out because a version string only helps an attacker match your instance to published
vulnerabilities. To check which release a container runs, ask the framework inside it (`my-app`
is the container name):

```bash
docker exec my-app bundle exec ruby -e 'require "tina4/version"; puts Tina4::VERSION'
```

It is a **liveness** probe. It answers `200` whenever the process can serve and checks no
database, cache or queue. That is deliberate: a failing liveness probe restarts the container,
and a restart cannot fix a database outage. Docker, Kubernetes and load balancers read only the
status code, never the body.

Use it for:

- **Docker `HEALTHCHECK`** and Compose `healthcheck:`
- **Kubernetes liveness probes**
- **Load balancer health checks** (AWS ALB, nginx upstream, HAProxy)
- **Uptime monitors** (Uptime Robot, Pingdom, custom scripts)

### A Readiness Route of Your Own

A built-in readiness endpoint is not shipped yet. When you want traffic withdrawn while a
dependency is down, add your own route on a separate path and point readiness probes at it:

```ruby
Tina4::Router.get("/ready") do |request, response|
  begin
    Tina4.database.fetch_one("SELECT 1")
    response.json({ status: "ok" })
  rescue StandardError
    response.json({ status: "unavailable", database: "disconnected" }, 503)
  end
end
```

It answers `503` while the database is unreachable, so the load balancer stops routing to the
instance without restarting it. Keep the version out of this body as well.

---

## 6. Graceful Shutdown

Deploy a new version. The old process must stop. Graceful shutdown finishes active requests before terminating.

Tina4 handles this when it receives a `SIGTERM` signal (the standard shutdown signal from Docker, Kubernetes, and systemd):

1. Stop accepting new connections
2. Wait for active requests to complete (up to 30 seconds)
3. Close database connections
4. Flush logs
5. Exit

### Configuring Shutdown Timeout

```bash
TINA4_SHUTDOWN_TIMEOUT=30
```

### Docker Stop Grace Period

Docker sends `SIGTERM`, waits for the grace period, then sends `SIGKILL`. Match the Docker grace period to your shutdown timeout:

```yaml
services:
  app:
    stop_grace_period: 30s
```

### Graceful Restart Pattern

```bash
# Take this instance out of the load balancer first. The built-in /health is a
# liveness probe and never reports 503, so draining is the load balancer's job.

# Restart the application: SIGTERM drains in-flight requests before exit
sudo systemctl restart tina4-app

# Put the instance back into the load balancer once /health answers 200
curl -f http://localhost:7147/health
```

---

## 7. Log Rotation

In production, logs grow without limit unless rotated. Tina4 writes logs to `logs/app.log` and `logs/error.log`.

### Using logrotate (Linux)

Create `/etc/logrotate.d/tina4`:

```
/app/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 deploy deploy
    postrotate
        kill -USR1 $(cat /app/tmp/pids/server.pid) 2>/dev/null || true
    endscript
}
```

This rotates logs daily, keeps 14 days of history, and compresses old logs. The `USR1` signal tells Puma to reopen its log files after rotation. Tina4's built-in server logs to stdout, so under it you'd rotate whatever captures that stream instead.

### Docker Logging

Docker captures stdout/stderr automatically. Configure log rotation in the compose file:

```yaml
services:
  app:
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "5"
```

This keeps at most 50MB of logs (5 files of 10MB each).

---

## 8. Reverse Proxy with Nginx

In production, Tina4 runs behind Nginx. Nginx handles:

- SSL/TLS termination (HTTPS)
- Static file serving (faster than Ruby)
- Request buffering
- Rate limiting
- WebSocket proxying

Create `/etc/nginx/sites-available/my-app`:

```nginx
upstream tina4_app {
    server 127.0.0.1:7147;
}

server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Static files (served by Nginx, faster than Ruby)
    location /css/ {
        alias /app/src/public/css/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /js/ {
        alias /app/src/public/js/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /images/ {
        alias /app/src/public/images/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # WebSocket upgrade
    location /ws/ {
        proxy_pass http://tina4_app;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }

    # Application
    location / {
        proxy_pass http://tina4_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Nginx ends TLS, so the request reaches Tina4 over plain HTTP from `127.0.0.1`. Tina4 believes the `X-Forwarded-For`, `X-Forwarded-Proto` and `X-Forwarded-Host` headers only from a peer listed in `TINA4_TRUSTED_PROXIES`, so list Nginx there:

```bash
TINA4_TRUSTED_PROXIES=127.0.0.1
```

Without it, every client looks like `127.0.0.1` to the rate limiter, the session cookie loses its `Secure` flag, and HSTS (with `TINA4_HSTS` set) isn't sent. If you can't list the proxy, `TINA4_SESSION_SECURE=true` keeps the cookie `Secure` regardless.

---

## 9. SSL/TLS with Let's Encrypt

HTTPS is non-negotiable in production. Let's Encrypt provides free SSL certificates with automatic renewal.

### With Nginx and Certbot

Install Certbot:

```bash
sudo apt install certbot python3-certbot-nginx
```

Obtain a certificate:

```bash
sudo certbot --nginx -d yourdomain.com
```

Certbot modifies your Nginx configuration to include SSL settings and sets up automatic renewal. Verify auto-renewal works:

```bash
sudo certbot renew --dry-run
```

Certbot renews certificates 30 days before expiry. The renewal runs via a systemd timer or cron job that Certbot creates during installation.

### With Docker (Using Traefik as Reverse Proxy)

Traefik handles SSL termination and automatic certificate provisioning. Add it to your Docker Compose setup:

```yaml
services:
  reverse-proxy:
    image: traefik:v3.0
    command:
      - "--providers.docker=true"
      - "--entrypoints.web.address=:80"
      - "--entrypoints.websecure.address=:443"
      - "--certificatesresolvers.letsencrypt.acme.tlschallenge=true"
      - "--certificatesresolvers.letsencrypt.acme.email=you@example.com"
      - "--certificatesresolvers.letsencrypt.acme.storage=/letsencrypt/acme.json"
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - letsencrypt:/letsencrypt

  app:
    build: .
    labels:
      - "traefik.http.routers.app.rule=Host(`yourdomain.com`)"
      - "traefik.http.routers.app.tls=true"
      - "traefik.http.routers.app.tls.certresolver=letsencrypt"
    environment:
      - TINA4_DEBUG=false
      - TINA4_SECRET=${TINA4_SECRET}

volumes:
  letsencrypt:
```

Traefik detects your app container through Docker labels, provisions a certificate from Let's Encrypt, and handles all HTTPS traffic. No Nginx configuration needed.

### Certificate Monitoring

Certificates expire. Even with auto-renewal, things go wrong. Set up monitoring:

```bash
# Check certificate expiry manually
echo | openssl s_client -connect yourdomain.com:443 2>/dev/null | openssl x509 -noout -dates

# Verify Certbot timer is active
sudo systemctl list-timers | grep certbot
```

Use an external monitoring service (Uptime Robot, Better Uptime) that checks certificate expiry and alerts you 14 days before it expires.

---

## 10. Process Management with systemd

Create `/etc/systemd/system/tina4-app.service`:

```ini
[Unit]
Description=Tina4 Ruby Application
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/app
ExecStart=/usr/local/bin/bundle exec tina4ruby start -p 7147 --production
Restart=always
RestartSec=5
Environment=TINA4_OVERRIDE_CLIENT=true

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/tina4-worker.service`:

```ini
[Unit]
Description=Tina4 Queue Worker
After=network.target tina4-app.service

[Service]
Type=simple
User=deploy
WorkingDirectory=/app
ExecStart=/usr/local/bin/tina4 queue work
Restart=always
RestartSec=5
Environment=RACK_ENV=production

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable tina4-app tina4-worker
sudo systemctl start tina4-app tina4-worker
sudo systemctl status tina4-app
```

---

## 11. Scaling

A single server handles many applications. When traffic outgrows one server, you scale.

### Multiple Workers

The built-in server is one process. To use more cores, run several instances behind a load balancer (below), or add Puma and configure its worker count in `config/puma.rb`:

```ruby
workers ENV.fetch("WEB_CONCURRENCY", 4)
threads 5, 5
```

Start with the number of CPU cores on your server. For I/O-heavy applications (database queries, external API calls), double the core count. CPU-bound work benefits less from extra workers.

### Load Balancing with Nginx

When you run multiple Tina4 instances, Nginx distributes traffic across them:

```nginx
upstream tina4_backend {
    server 127.0.0.1:7147;
    server 127.0.0.1:7247;
    server 127.0.0.1:7347;
    server 127.0.0.1:7447;
}

server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://tina4_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Start four instances on different ports. Ruby's framework default is `7147`; use any free ports for the additional instances. Set `TINA4_OVERRIDE_CLIENT=true` so each one can start without going through `tina4 serve`:

```bash
TINA4_OVERRIDE_CLIENT=true bundle exec tina4ruby start -p 7147 --production &
TINA4_OVERRIDE_CLIENT=true bundle exec tina4ruby start -p 7247 --production &
TINA4_OVERRIDE_CLIENT=true bundle exec tina4ruby start -p 7347 --production &
TINA4_OVERRIDE_CLIENT=true bundle exec tina4ruby start -p 7447 --production &
```

### Docker Scaling

With Docker Compose, scale horizontally:

```bash
docker compose up -d --scale app=4
```

### Scaling Considerations

Scaling introduces shared-state problems. When four instances serve requests, each must agree on the state of the world.

**Sessions:** Store sessions in Redis, not in-memory. Otherwise, a user who logs in on instance 1 appears logged out on instance 2.

**Database:** SQLite handles one writer at a time. Under high load with multiple instances, switch to PostgreSQL or MySQL. If you must use SQLite, enable WAL mode.

**File uploads:** Store uploaded files in shared storage (S3, a mounted volume) -- not the local filesystem of a single container.

**Cache:** Use Redis as the cache backend so all instances share the same cache.

**Rate limiting:** With `TINA4_RATE_LIMIT` on, point `TINA4_RATE_LIMIT_URL` at Redis or Valkey (`redis://redis:6379/0`) so every Puma worker and every instance takes tokens from one bucket. Tina4 learns the worker count from `WEB_CONCURRENCY`: with `memory://` and a value above 1 the boot stops instead of quietly multiplying the limit. Set `WEB_CONCURRENCY` explicitly, since the `config/puma.rb` above falls back to 2 workers when it's unset and Tina4 would count one. Separate instances can't be counted at all, so they need the shared URL too.

---

## 12. Monitoring

Your app runs in production. You need to know when it breaks, slows down, or runs out of resources.

### Log Aggregation

Switch to JSON-formatted logs for production. Structured logs feed into aggregation services:

```bash
TINA4_LOG_FORMAT=json
```

Example JSON log entry:

```json
{
  "timestamp": "2026-03-22T14:30:00.123Z",
  "level": "WARNING",
  "message": "Rate limit exceeded",
  "request_id": "req-abc123",
  "ip": "203.0.113.42",
  "path": "/api/products",
  "method": "GET"
}
```

Services that ingest JSON logs:

| Service | Strengths |
|---------|-----------|
| Grafana Loki | Open source, pairs with Grafana dashboards |
| Elastic Stack (ELK) | Full-text search across logs |
| Datadog | Managed service, correlates logs with metrics |
| AWS CloudWatch | Native for AWS deployments |

### Prometheus Metrics

Enable metrics in `.env`:

```bash
```

Metrics are available at `/metrics` in Prometheus format:

```bash
curl http://localhost:7147/metrics
```

### Uptime Monitoring

Point an external monitoring service at your health endpoint:

```
https://yourdomain.com/health
```

Services like Uptime Robot, Pingdom, or Better Uptime ping this endpoint every 30-60 seconds. When it stops responding or returns a non-200 status, you receive an alert.

### Application Performance Monitoring (APM)

Uptime monitoring tells you the app is running. APM tells you how well it performs. APM agents track:

- Request latency (average, p95, p99)
- Database query performance (slow queries, connection pool usage)
- Error rates (which endpoints fail, how often)
- Memory and CPU usage over time

A basic monitoring stack for a small team: Uptime Robot for availability alerts (free tier covers it), JSON logs shipped to Grafana Loki for debugging, and `docker stats` for resource usage. Add APM when your application serves enough traffic to warrant the cost.

---

## 13. Exercise: Docker Deploy

Deploy a Tina4 Ruby application using Docker.

### Requirements

1. Create a `Dockerfile` that:
   - Uses `ruby:4.0-slim` as the base image
   - Installs dependencies with `bundle`
   - Copies the application code
   - Exposes port 7147
   - Includes a health check
   - Runs the app with `tina4ruby start --production`

2. Create a `docker-compose.yml` that:
   - Builds and runs the app
   - Starts a Redis container for caching
   - Starts a queue worker
   - Mounts volumes for data persistence
   - Sets environment variables for production

3. Add a `/ready` readiness route that checks database connectivity (section 5)

4. Build, run, and verify:

```bash
# Build
docker compose build

# Start
docker compose up -d

# Test liveness and readiness
curl http://localhost:7147/health
curl http://localhost:7147/ready

# Test the app
curl http://localhost:7147/api/products

# View logs
docker compose logs -f app

# Stop
docker compose down
```

---

## 14. Solution

The server settings and the Dockerfile are shown in sections 3 and 4. The readiness route is shown in section 5. Combine them in your project, then:

```bash
docker compose up -d --build
```

```
[+] Building 18.4s
[+] Running 3/3
  Container redis     Started
  Container my-app    Started
  Container worker    Started
```

```bash
curl http://localhost:7147/health
curl http://localhost:7147/ready
```

```json
{"status": "ok", "uptime": 9.40, "framework": "tina4-ruby"}
```

```json
{"status": "ok"}
```

The app runs in production mode with Redis caching, persistent data volumes, a queue worker, automatic restarts, and health monitoring.

---

## 15. Gotchas

### 1. .env Not Loaded in Docker

**Problem:** Environment variables from `.env` are not available in the container.

**Cause:** Docker does not read `.env` files automatically. The `.env` file belongs in `.dockerignore` (never ship secrets in the image).

**Fix:** Pass environment variables via `docker run -e`, the `environment` section in `docker-compose.yml`, or an `env_file` directive. For secrets, use Docker secrets or your platform's secret management.

### 2. SQLite Database Lost on Container Restart

**Problem:** All data disappears when the container restarts.

**Cause:** The SQLite database file sits inside the container. When the container is recreated, the file is gone.

**Fix:** Mount a volume for the data directory: `-v $(pwd)/data:/app/data`. In Docker Compose, use a named volume: `volumes: [app-data:/app/data]`.

### 3. WebSocket Connections Drop Behind Nginx

**Problem:** WebSocket connections fail or drop behind Nginx.

**Cause:** Nginx does not proxy WebSocket by default. It treats the upgrade request as a regular HTTP request.

**Fix:** Add WebSocket proxy headers in your Nginx config:

```nginx
proxy_http_version 1.1;
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection "upgrade";
proxy_read_timeout 86400;
```

### 4. Puma Workers Not Reconnecting to Database

**Problem:** Database errors after Puma forks worker processes.

**Cause:** Puma forks the master process to create workers. The forked processes inherit the parent's database connection, which is invalid after fork.

**Fix:** Use `on_worker_boot` in Puma config to re-establish the connection: close the inherited one and rebind a fresh `Tina4::Database` from the environment:

```ruby
on_worker_boot do
  Tina4.database&.close
  Tina4.bind_database(Tina4::Database.from_env)
end
```

### 5. Uploads Refused with 413

**Problem:** A large upload fails with `{"error":"Request body (... bytes) exceeds TINA4_MAX_UPLOAD_SIZE (... bytes)"}`.

**Cause:** The server checks the declared `Content-Length` against `TINA4_MAX_UPLOAD_SIZE` before it reads the body, and counts a chunked body as it arrives. The default is 10MB.

**Fix:** Raise `TINA4_MAX_UPLOAD_SIZE` in `.env` to the largest upload you mean to accept.

### 6. Static Files Slow

**Problem:** CSS, JS, and images load slowly in production.

**Cause:** Ruby serves static files. Every static file request goes through the Ruby process.

**Fix:** Serve static files from Nginx (see the Nginx config in section 8). Nginx serves static files from memory-mapped files, orders of magnitude faster than Ruby.

### 7. Memory Usage Grows Over Time

**Problem:** The container's memory usage climbs until it crashes with OOM (out of memory).

**Cause:** Memory leaks -- unclosed database connections, growing caches without TTL, accumulating data in global variables.

**Fix:** Set TTLs on all cache entries. Close database connections. Avoid storing request data in module-level variables. Use `docker stats` to monitor memory. Set memory limits in Docker Compose: `deploy: {resources: {limits: {memory: 512M}}}`. Set Puma's `worker_timeout` and consider periodic worker restarts.

### 8. SSL Certificate Not Renewing

**Problem:** Your HTTPS certificate expires and the site goes down.

**Cause:** The auto-renewal process failed. Common reasons: DNS changes, firewall blocking port 80 for ACME challenges, or the renewal service crashed.

**Fix:** Monitor certificate expiry with an external service. Check renewal logs:

```bash
sudo certbot renew --dry-run
sudo systemctl list-timers | grep certbot
```

### 9. Scaled Instances Have Different State

**Problem:** Users see inconsistent data across requests when running multiple app instances.

**Cause:** In-memory sessions and cache are not shared between instances. A user who logs in on instance 1 appears logged out when the load balancer routes the next request to instance 2.

**Fix:** Store sessions in Redis. Use Redis as the cache backend. Store uploaded files in shared storage (S3 or a mounted volume). All instances must read from and write to the same data stores.

### 10. Queue Worker Stops Processing

**Problem:** The queue worker stops processing jobs without error messages.

**Cause:** The worker process crashed or was killed by OOM.

**Fix:** Use `Restart=always` in systemd. Monitor the worker with health checks. Set up alerting on dead letter queue growth.
