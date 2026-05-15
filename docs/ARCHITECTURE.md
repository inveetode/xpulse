# XPulse — Architecture

## Goals

- **Local-first** — all data lives on the user's machine; no Anthropic/X intermediary.
- **Async at the core** — FastAPI + asyncio + tenacity retries; one process can sustain hundreds of in-flight requests via the rate-limited X client.
- **Modular** — every concern (parsing, AI, queue, exports, scheduler) is a separate module that can be swapped or extended.
- **Cross-platform** — pure Python + Node.js, runs on Windows / macOS / Linux. Single Docker stack for one-command deploy.

## Process model

```
┌────────────────────────────────────────────────────────────────────┐
│  uvicorn (1 process)                                               │
│   └─ FastAPI app (lifespan)                                        │
│        ├─ HTTP API routers (auth, search, posts, …)                │
│        ├─ WebSocket /ws/feed (ConnectionManager)                   │
│        ├─ JobQueue  (asyncio.Queue + N workers)                    │
│        ├─ APScheduler (preset cron jobs)                           │
│        ├─ Cache (memory or redis)                                  │
│        ├─ X source facade   ─►  X API v2  /  snscrape fallback     │
│        ├─ Proxy pool                                               │
│        └─ AI pipeline (sentiment, classifier, embeddings, …)       │
└────────────────────────────────────────────────────────────────────┘
                            │
                            ▼
                    SQLite / PostgreSQL
```

A search task takes this path:

```
HTTP POST /api/search          ─►  api.search.start_search
                                       └─ creates Task(status=pending)
                                       └─ enqueues run_search → JobQueue
                                              │
                                              ▼
                       services.parser.run_search (in worker)
                            │
                            ├─ x_source.search(filters) (async-iterator)
                            │      ├─ XApiClient (preferred)
                            │      └─ XScrapeClient (fallback)
                            │
                            ├─ post-fetch filter (regex, bio, geo)
                            ├─ AI enrich (sentiment, topic, embedding, bot)
                            ├─ persist Author + Post
                            └─ ws_manager.broadcast({type: post, …})
```

## Database

Tables (all Alembic-managed):

| Table          | Purpose |
|----------------|---------|
| `users`        | Local interface users (JWT) |
| `x_accounts`   | Bearer tokens / OAuth keys for X API rotation |
| `proxies`      | Proxy pool + score / failures / latency |
| `presets`      | Saved filter sets, optional cron schedule |
| `tasks`        | Parsing jobs (status, progress, params) |
| `authors`      | Snapshot of an X user (denormalised) |
| `posts`        | Captured posts + engagement + AI fields + embedding |
| `logs`         | System log entries (read-only audit trail) |

### Posts ⇄ Authors

```
authors (1) ──< (N) posts
```

`posts.embedding` stores raw `float32` bytes — fast to load with `numpy.frombuffer`. Fine for 100k+ rows.
For multi-million scale switch to PostgreSQL + `pgvector` (a migration is provided in the
roadmap).

## Async / concurrency

- All I/O paths use `asyncio` — `httpx.AsyncClient`, `asyncpg`, `aiosqlite`.
- CPU-bound libs (transformers, snscrape, hdbscan) are wrapped with `asyncio.to_thread` to keep the event loop responsive.
- The custom `RateLimiter` is a **token-bucket** per key, safe under `gather()`.
- The `JobQueue` is a small wrapper over `asyncio.Queue` + worker tasks. For a multi-process / cross-host deployment you can swap it for Celery or Arq without touching `parser.py`.

## Anti-ban / safety

- `tenacity` exponential retries on `httpx.HTTPStatusError` & transport errors.
- Honour `x-rate-limit-reset` on 429.
- `ProxyPool` rotates proxies, scores them by success / latency, expells repeatedly failing ones.
- `User-Agent` rotation via `fake-useragent` for the scraping fallback.

## AI pipeline

Each module exposes an async function and degrades gracefully:

| Module             | Heavy mode                                      | Lite fallback                  |
|--------------------|-------------------------------------------------|--------------------------------|
| `sentiment`        | XLM-Roberta sentiment (HF)                      | Multilingual lexicon scoring   |
| `classifier`       | mDeBERTa-v3 zero-shot                           | TF-IDF / keyword categories    |
| `embeddings`       | `sentence-transformers/all-MiniLM-L6-v2`        | SHA-256 hash pseudo-embedding  |
| `summarizer`       | mT5-XLSum                                       | Top-engagement extractive      |
| `bot_detector`     | Heuristic + classifier (planned)                | Heuristic only                 |
| `clustering`       | HDBSCAN                                         | KMeans                         |
| `trends`           | Temporal Z-score + TF-IDF dynamics              | Pure counts                    |

Toggle with `AI_LITE_MODE=true` in `.env` for low-resource deployments.

## WebSocket protocol

| Server → Client | Payload |
|---|---|
| `hello`  | `{ user }` — emitted once on connect |
| `post`   | `{ id, x_post_id, text, author, likes, retweets, sentiment, created_at }` |
| `task`   | `{ id, progress, posts_found, status }` |
| `stats`  | dashboard counters |
| `match`  | `{ preset, post_id }` — alert from a preset |
| `log`    | `{ level, message }` |
| `pong`   | `{}` — reply to client `ping` |

| Client → Server | Payload |
|---|---|
| `ping`        | `{}` |
| `subscribe`   | `{ channels: ["feed", "stats", "tasks"] }` |
| `filter`      | `{ preset_id }` |

Auth is a single query param `?token=<JWT>`. Server keeps connection open as long as the access-token is valid; on expiry the next message attempt closes the socket and the client reconnects after refreshing.

## Frontend architecture

```
src/
  pages/                 # 1:1 with sidebar items (route = page)
  components/            # composable building blocks
    ui/                  # shadcn-style primitives (Button, Input, Card, …)
    Sidebar / TopBar     # global chrome
    CommandPalette       # ⌘K
    PostCard             # the workhorse — used in 4+ pages
    FilterPanel          # full search-filter form
    StatsCard, ActivityChart
  lib/                   # api client, ws client, utils
  stores/                # Zustand stores (auth, feed buffer)
```

Patterns:

- **TanStack Query** for all REST reads — automatic caching, refetch on focus, polling for live data.
- **Zustand** for global state we want to persist (JWT) or share (live feed buffer).
- **CSS variables + Tailwind** for theming. Switch between light/dark by toggling `.dark` on `<html>`.
- **Glassmorphism utility** — `.glass`, `.glass-strong`, `.panel` keep dozens of cards consistent.
- **CommandPalette** uses `cmdk` primitives for blazing-fast fuzzy search through navigation.

## Scaling beyond a single user

The current design comfortably handles 1 user + a handful of long-running tasks on a laptop.
For team / heavier deployments:

1. Swap `JobQueue` for **Arq** or **Celery** (Redis broker already in compose).
2. Move SQLite → PostgreSQL (`DATABASE_URL` env switch).
3. Add a separate `worker` service to compose; backend becomes pure HTTP.
4. Front Vite dev server with **Nginx** in production (build → static).
5. Put behind reverse proxy with TLS (Caddy / Traefik).
