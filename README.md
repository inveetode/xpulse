# XPulse — X (Twitter) OSINT & Analytics Terminal

> Локальное приложение для глубокого парсинга, фильтрации и AI-анализа постов из социальной сети X.
> Стек: **FastAPI** (async) + **React 18 + Vite + TailwindCSS + shadcn/ui** + **SQLite/PostgreSQL** + **WebSocket** + **Docker**.

Визуально — гибрид трейдингового терминала, OSINT-дашборда и cyberpunk-monitoring tool: тёмная тема, glassmorphism, плавные анимации, real-time поток постов, мощная аналитика.

---

## 🧭 Содержание

1. [Особенности](#особенности)
2. [Архитектура](#архитектура)
3. [Быстрый старт](#быстрый-старт)
4. [Структура проекта](#структура-проекта)
5. [Источники данных](#источники-данных-x-api--scraping)
6. [Схема БД](#схема-бд)
7. [REST API](#rest-api)
8. [WebSocket](#websocket-канал)
9. [AI-модуль](#ai-модуль)
10. [Frontend](#frontend)
11. [Docker](#docker-deploy)
12. [Roadmap](#roadmap)

---

## ✨ Особенности

| Категория | Возможности |
|---|---|
| **Парсинг** | X API v2 (primary) + snscrape fallback, async-очередь задач, прокси-ротация, retry/backoff, rate-limit handling |
| **Фильтры** | Ключевые слова, фразы, исключения, хэштеги, упоминания, язык, лайки/ретвиты/просмотры, дата, гео, верификация, подписчики, тип контента, sentiment, regex, bio-поиск |
| **AI** | Sentiment (RU/EN), классификация тем, embeddings + semantic search, суммаризация, выявление ботов, кластеризация, анализ трендов и вирусности |
| **Аналитика** | Активность по времени, топ-хэштеги/слова, виральный score, аномалии, графики Recharts |
| **Real-time** | WebSocket live-feed, push-уведомления о совпадениях, streaming-обновление dashboard |
| **Экспорт** | CSV, JSON, XLSX, TXT, SQLite dump |
| **Управление** | Пресеты фильтров, планировщик (APScheduler), несколько X-аккаунтов, пул прокси, JWT-авторизация |
| **UI** | Тёмная тема, glassmorphism, sidebar nav, ⌘K command palette, drag&drop фильтры, адаптив |

---

## 🏗️ Архитектура

```
┌────────────────────────────────────────────────────────────────────┐
│                          BROWSER (localhost)                        │
│  React + Vite + Tailwind + shadcn/ui  ──  Zustand  ──  React Query  │
└──────────────┬───────────────────────────────────┬─────────────────┘
               │ REST  /api/*                      │ WS /ws/feed
               ▼                                   ▼
┌────────────────────────────────────────────────────────────────────┐
│                          FastAPI (uvicorn)                          │
│                                                                     │
│  ┌────────┐  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐  │
│  │ Auth   │  │ Search  │  │ Tasks    │  │ Presets  │  │ Exports │  │
│  │ /JWT   │  │ /Filters│  │ /Queue   │  │ /Accounts│  │ /Files  │  │
│  └────────┘  └────┬────┘  └────┬─────┘  └──────────┘  └─────────┘  │
│                   │            │                                    │
│         ┌─────────▼────────────▼─────────┐                          │
│         │     Async Job Queue            │                          │
│         │     (asyncio + APScheduler)    │                          │
│         └─────────┬──────────────────────┘                          │
│                   │                                                 │
│   ┌───────────────┼──────────────────────┐                          │
│   ▼               ▼                      ▼                          │
│  X API v2     snscrape fallback     Proxy Pool                      │
│   (tweepy)    (scraping)            (rotation + health)             │
│                                                                     │
│  ┌──────────────────────── AI Pipeline ───────────────────────┐     │
│  │ sentiment │ classifier │ embeddings │ summarizer │ bots   │     │
│  └────────────────────────────────────────────────────────────┘     │
└──────────────────┬──────────────────────────────────────────────────┘
                   ▼
            ┌──────────────┐
            │   SQLite /   │
            │   Postgres   │
            │  (SQLAlchemy)│
            └──────────────┘
```

Подробное описание архитектуры — в [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 🚀 Быстрый старт

### Вариант 1 — Docker (Recommended)

```bash
git clone <repo> xpulse && cd xpulse
cp .env.example .env
# отредактируй .env: добавь X_BEARER_TOKEN, при желании смени JWT_SECRET
docker compose up -d --build
```

Открой: **http://localhost:5173**
Backend API: **http://localhost:8000/docs** (Swagger)

### Вариант 2 — Локально

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000

# Frontend (в отдельном терминале)
cd frontend
npm install
npm run dev    # http://localhost:5173
```

**Default credentials** (см. `.env`): `admin / admin` — смени сразу после первого входа.

---

## 📁 Структура проекта

```
xpulse/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry, CORS, routers
│   │   ├── config.py                # Pydantic Settings (env)
│   │   ├── database.py              # SQLAlchemy async engine
│   │   ├── api/                     # REST routers
│   │   │   ├── auth.py
│   │   │   ├── search.py
│   │   │   ├── posts.py
│   │   │   ├── tasks.py
│   │   │   ├── presets.py
│   │   │   ├── analytics.py
│   │   │   ├── accounts.py
│   │   │   ├── proxies.py
│   │   │   ├── exports.py
│   │   │   └── websocket.py
│   │   ├── core/
│   │   │   ├── security.py          # JWT, password hashing
│   │   │   ├── logging.py
│   │   │   └── cache.py             # In-memory + optional Redis
│   │   ├── models/                  # SQLAlchemy ORM
│   │   ├── schemas/                 # Pydantic schemas
│   │   ├── services/
│   │   │   ├── x_client.py          # X API v2 + scraping fallback
│   │   │   ├── parser.py            # Core parsing pipeline
│   │   │   ├── queue.py             # Async job queue
│   │   │   ├── proxy_pool.py
│   │   │   ├── rate_limiter.py
│   │   │   ├── exporter.py
│   │   │   └── scheduler.py         # APScheduler integration
│   │   ├── ai/
│   │   │   ├── sentiment.py
│   │   │   ├── classifier.py
│   │   │   ├── embeddings.py
│   │   │   ├── summarizer.py
│   │   │   ├── bot_detector.py
│   │   │   ├── trends.py
│   │   │   └── clustering.py
│   │   └── ws/manager.py            # Connection manager
│   ├── alembic/                     # Миграции
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/                   # Login, Dashboard, Search, LiveFeed, Analytics, SavedPosts, Presets, Accounts, ProxyManager, Settings, Logs
│   │   ├── components/
│   │   │   ├── ui/                  # shadcn/ui primitives
│   │   │   ├── Sidebar.tsx
│   │   │   ├── CommandPalette.tsx
│   │   │   ├── FilterPanel.tsx
│   │   │   ├── PostCard.tsx
│   │   │   ├── StatsCard.tsx
│   │   │   ├── ActivityChart.tsx
│   │   │   └── TopBar.tsx
│   │   ├── lib/                     # api.ts, ws.ts, utils.ts
│   │   ├── stores/                  # Zustand
│   │   ├── hooks/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── Dockerfile
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── UI_MOCKUPS.md
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🛰️ Источники данных (X API + scraping)

### Primary: X API v2

Используется через `tweepy` v4 (async-обёртка). Требуется **Bearer Token** (Basic-план $200/мес или выше).

Параметры в `.env`:

```dotenv
X_BEARER_TOKEN=...
X_API_KEY=...
X_API_SECRET=...
X_ACCESS_TOKEN=...
X_ACCESS_SECRET=...
```

Поддерживаемые операции:
- `GET /2/tweets/search/recent` — поиск за 7 дней
- `GET /2/tweets/search/all` — полный архив (Academic / Pro)
- `GET /2/users/by/username/:username`
- streaming через `GET /2/tweets/search/stream` (для Live Feed)

### Fallback: scraping через snscrape

Активируется автоматически, если API недоступен / квота исчерпана / источник помечен `mode=scrape`.
Поддерживается прокси-ротация, exponential backoff, User-Agent rotation, anti-ban логика.

> ⚠️ Соблюдай ToS и применимое законодательство. Использование scraping-fallback — на собственный риск.

---

## 🗃️ Схема БД

Ключевые таблицы (полная DDL — в `backend/alembic/versions/`):

```
users          — JWT-юзеры локального UI
x_accounts     — X-аккаунты (Bearer + OAuth тулзы)
proxies        — пул прокси (http/socks5, score, last_check)
presets        — сохранённые фильтры
tasks          — задачи парсинга (status, progress, params)
posts          — найденные посты (FK author)
authors        — X-аккаунты-авторы (denormalized snapshot)
post_metrics   — счётчики лайков/ретвитов/просмотров (history)
post_embeddings — pgvector / blob для semantic search
ai_runs        — лог запусков AI-пайплайнов
logs           — system logs
```

ER-диаграмма и DDL: [`docs/ARCHITECTURE.md#database`](docs/ARCHITECTURE.md).

---

## 🌐 REST API

Полная спецификация — Swagger UI на `http://localhost:8000/docs`.

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/api/auth/login` | JWT-логин |
| `POST` | `/api/auth/refresh` | Refresh token |
| `POST` | `/api/search` | Запустить парсинг (возвращает task_id) |
| `GET` | `/api/posts` | Список постов (filters, pagination, sort) |
| `GET` | `/api/posts/{id}` | Деталь поста |
| `POST` | `/api/posts/{id}/save` | Сохранить в избранное |
| `GET` | `/api/tasks` | Список задач |
| `POST` | `/api/tasks` | Создать задачу |
| `DELETE` | `/api/tasks/{id}` | Остановить задачу |
| `GET` | `/api/presets` / `POST` / `PUT` / `DELETE` | CRUD пресетов |
| `GET` | `/api/analytics/dashboard` | Метрики для главной |
| `GET` | `/api/analytics/timeseries` | Активность по времени |
| `GET` | `/api/analytics/top` | Топ хэштегов / слов |
| `GET` | `/api/analytics/trends` | AI-тренды |
| `GET` | `/api/accounts` / `POST` / `DELETE` | Управление X-аккаунтами |
| `GET` | `/api/proxies` / `POST` / `DELETE` / `POST /test` | Прокси |
| `POST` | `/api/export` | Экспорт (csv/json/xlsx/txt/dump) |
| `GET` | `/api/logs` | Системные логи |
| `WS` | `/ws/feed?token=...` | Live-поток постов |

Примеры запросов — в [`docs/API.md`](docs/API.md).

---

## 📡 WebSocket-канал

```
ws://localhost:8000/ws/feed?token=<JWT>
```

Сервер шлёт сообщения формата:

```json
{ "type": "post",  "data": { ...PostSchema... } }
{ "type": "stats", "data": { "posts_total": 1234, "accounts": 567, "speed_per_min": 89 } }
{ "type": "task",  "data": { "id": "...", "status": "running", "progress": 0.42 } }
{ "type": "match", "data": { "preset": "alert-keyword", "post_id": "..." } }
{ "type": "log",   "data": { "level": "INFO", "message": "..." } }
```

Клиент может слать:

```json
{ "type": "subscribe",  "channels": ["feed", "stats", "tasks"] }
{ "type": "filter",     "preset_id": "..." }
{ "type": "ping" }
```

---

## 🧠 AI-модуль

| Подсистема | Технология | Назначение |
|---|---|---|
| Sentiment | `cardiffnlp/twitter-xlm-roberta-base-sentiment` (HF) | RU/EN/multi-lang sentiment |
| Классификация тем | zero-shot `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | Категоризация по пресету тем |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Semantic search, кластеризация |
| Суммаризация | `csebuetnlp/mT5_multilingual_XLSum` | Сводки тредов / топ-постов |
| Bot detection | Эвристики + классификатор по фичам аккаунта | Score 0..1 |
| Clustering | HDBSCAN над embeddings | Группировка похожих постов |
| Трендинг | TF-IDF дельта + temporal Z-score | Resurgence hashtags / phrases |

Все модели подгружаются лениво при первом обращении, кэшируются в `~/.cache/xpulse/models`.
Для слабых машин предусмотрен флаг `AI_LITE_MODE=true` — лёгкие fallback-модели + хэш-эвристики.

---

## 🎨 Frontend

- **React 18 + TypeScript + Vite**
- **TailwindCSS** + кастомные дизайн-токены под dark glassmorphism
- **shadcn/ui** — компонентная база (Button, Card, Dialog, Command, Sheet, …)
- **Zustand** — глобальный стейт (auth, filters, feed buffer)
- **TanStack Query** — кэш REST-запросов
- **Recharts** — графики
- **lucide-react** — иконки
- **cmdk** — Command Palette (⌘K)
- **framer-motion** — плавные анимации
- **dnd-kit** — drag&drop для фильтров

### Страницы

- `/login` — JWT-логин
- `/` — **Dashboard** (метрики, графики, последние посты)
- `/search` — **Search** (панель фильтров + результаты)
- `/live` — **Live Feed** (WS-стрим)
- `/analytics` — **Analytics** (тренды, кластеры, аномалии)
- `/saved` — **Saved Posts**
- `/presets` — **Presets** (CRUD)
- `/accounts` — **X Accounts**
- `/proxies` — **Proxy Manager**
- `/settings` — **Settings** (тема, AI, экспорт)
- `/logs` — **Logs**

UI-моки — в [`docs/UI_MOCKUPS.md`](docs/UI_MOCKUPS.md).

---

## 🐳 Docker deploy

`docker-compose.yml` поднимает три сервиса:

- `backend` — FastAPI (порт 8000)
- `frontend` — Vite dev server / Nginx (порт 5173)
- `db` — PostgreSQL 16 (по желанию, по умолчанию активен SQLite)

```bash
docker compose up -d --build
docker compose logs -f backend
```

---

## 🛣️ Roadmap

- [ ] OAuth2 PKCE для X user-context
- [ ] Polyglot UI (en / ru / es)
- [ ] Plugin SDK для кастомных AI-моделей
- [ ] Network graph аккаунтов (Sigma.js)
- [ ] Электрон-обёртка для нативного desktop
- [ ] Поддержка Bluesky / Mastodon как параллельных источников

---

## ⚖️ Лицензия и оговорки

MIT (см. `LICENSE`).
Соблюдай [X Developer Agreement](https://developer.x.com/en/developer-terms/agreement-and-policy) и применимые законы.
Авторы не несут ответственности за злоупотребления.
