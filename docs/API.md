# XPulse — REST API examples

> Base URL: `http://localhost:8000`. Interactive Swagger: `/docs`.

All endpoints (except `/api/auth/login` and `/health`) require a JWT in
`Authorization: Bearer <token>`.

---

## 1 · Auth

### Login

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -F username=admin -F password=admin
```

```json
{
  "access_token": "eyJhbGciOi…",
  "refresh_token": "eyJhbGciOi…",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### Me

```bash
curl http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

---

## 2 · Search (start a parsing task)

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "keywords": ["openai", "anthropic"],
    "phrases":  ["large language model"],
    "exclude":  ["job", "hiring"],
    "hashtags": ["ai", "llm"],
    "lang":     "en",
    "min_likes": 50,
    "min_retweets": 10,
    "verified_only": false,
    "min_followers": 1000,
    "content_type": "any",
    "sentiment": "any",
    "ai_classify": true,
    "max_results": 500,
    "source": "auto"
  }'
```

```json
{
  "id": 12,
  "name": "search:(openai OR anthropic) ...",
  "status": "pending",
  "progress": 0.0,
  "posts_found": 0,
  "params": { "...": "..." },
  "created_at": "2026-05-15T14:31:02"
}
```

---

## 3 · Posts

### List with pagination

```bash
curl "http://localhost:8000/api/posts?page=1&page_size=50&sort=created_at&order=desc" \
  -H "Authorization: Bearer $TOKEN"
```

### Filter by hashtag + sentiment

```bash
curl "http://localhost:8000/api/posts?hashtag=ai&sentiment=positive" \
  -H "Authorization: Bearer $TOKEN"
```

### Toggle save

```bash
curl -X POST http://localhost:8000/api/posts/123/save \
  -H "Authorization: Bearer $TOKEN"
```

### Semantic search (embeddings)

```bash
curl -X POST "http://localhost:8000/api/posts/semantic?query=AI%20safety&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 4 · Tasks

```bash
curl http://localhost:8000/api/tasks -H "Authorization: Bearer $TOKEN"
curl -X DELETE http://localhost:8000/api/tasks/12 -H "Authorization: Bearer $TOKEN"
```

---

## 5 · Presets

```bash
# Create a preset that runs every 30 minutes
curl -X POST http://localhost:8000/api/presets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI safety alerts",
    "description": "Notify on AI-safety chatter",
    "filters": {
      "keywords": ["ai safety", "alignment"],
      "min_likes": 100
    },
    "alert_enabled": true,
    "schedule_cron": "*/30 * * * *"
  }'
```

---

## 6 · Analytics

```bash
curl http://localhost:8000/api/analytics/dashboard      -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/analytics/timeseries?hours=24&bucket_minutes=60" \
  -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/analytics/top?limit=20" -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/analytics/trending?window_hours=2" -H "Authorization: Bearer $TOKEN"
curl "http://localhost:8000/api/analytics/summary?hashtag=ai"      -H "Authorization: Bearer $TOKEN"
```

---

## 7 · Export

```bash
# CSV of saved posts
curl -X POST http://localhost:8000/api/export \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"format":"csv","saved_only":true,"limit":5000}' \
  --output saved.csv

# XLSX of all posts from task #12
curl -X POST http://localhost:8000/api/export \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"format":"xlsx","task_id":12}' \
  --output task_12.xlsx
```

---

## 8 · Proxies

```bash
curl -X POST http://localhost:8000/api/proxies \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"url":"http://user:pass@1.2.3.4:8080","protocol":"http"}'

curl -X POST http://localhost:8000/api/proxies/test \
  -H "Authorization: Bearer $TOKEN"
```

---

## 9 · WebSocket live feed

JavaScript:

```js
const ws = new WebSocket(`ws://localhost:8000/ws/feed?token=${TOKEN}`);
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.type === "post")  console.log("📨", msg.data.text);
  if (msg.type === "task")  console.log("⚙️  task", msg.data);
  if (msg.type === "match") alert(`Preset matched: ${msg.data.preset}`);
};
ws.onopen = () => ws.send(JSON.stringify({ type: "ping" }));
```

Python:

```python
import asyncio, json, websockets

async def main():
    uri = f"ws://localhost:8000/ws/feed?token={TOKEN}"
    async with websockets.connect(uri) as ws:
        async for raw in ws:
            msg = json.loads(raw)
            if msg["type"] == "post":
                print(msg["data"]["text"])

asyncio.run(main())
```
