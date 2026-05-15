# XPulse — UI Mockups & Design Notes

The interface is a deliberate hybrid of **trading-terminal**, **OSINT dashboard**,
**AI analytics platform**, and **cyberpunk monitoring tool**. Below — the design
language and an ASCII mock for every page.

## Design language

| Element         | Spec                                                                                                           |
|-----------------|----------------------------------------------------------------------------------------------------------------|
| **Theme**       | Dark by default; light theme toggleable. CSS-variable HSL tokens.                                              |
| **Background**  | `hsl(220 27% 6%)` — near-black with a faint blue tint. Subtle dotted grid (`.grid-bg`) fades toward edges.    |
| **Surface**     | Glassmorphism (`backdrop-blur-xl + saturate-150`) on `bg-card/60`. Border `white/5` for the perimeter.        |
| **Primary**     | Cyan `hsl(188 95% 60%)` — used for active state, primary CTA, glow.                                            |
| **Accent**      | Violet `hsl(262 83% 70%)` — used for AI-related elements (topic badges, summaries, gradients).                |
| **Status**      | Emerald (live), amber (paused / warnings), rose (errors / bots), sky (info / lang).                            |
| **Type**        | Inter (UI), JetBrains Mono (numbers, codes, badges).                                                           |
| **Radius**      | `0.625rem` base; cards `xl`, badges `pill`.                                                                    |
| **Motion**      | 200–240 ms `ease-out` for fade / slide. Sparing pulse on live indicators.                                      |
| **Cursor cues** | Hover ring `ring-1 ring-primary/30`; focus ring `ring-2 ring-ring`.                                            |

## 1 · Login

```
+-------------------------------------------------+
|                  ⚡ XPulse                      |
|             X analytics terminal                |
|                                                 |
|   USERNAME  [admin               ]              |
|   PASSWORD  [••••                ]              |
|                                                 |
|             [   Sign in   ]                     |
|                                                 |
|         default: admin / admin · .env           |
+-------------------------------------------------+
       └─ glow blob on top-left + bottom-right ─┘
```

## 2 · Dashboard

```
┌ Sidebar ─┐ ┌── Top bar ─ search ─ ⌘K ─ live ─ user ─────────┐
│ Dash    │ │                                                  │
│ Search  │ │  KPIs: posts | authors | speed/min | tasks | ws  │
│ Live    │ │  ───────────────────────────────────────────────│
│ Analyt. │ │  Activity (24h area chart)   Top hashtags       │
│ Saved   │ │                              #ai 421             │
│ Presets │ │                              #llm 312            │
│ Accts   │ │                              ...                 │
│ Proxy   │ │  ───────────────────────────────────────────────│
│ Settngs │ │  Top keywords (chips)      Latest posts feed    │
│ Logs    │ │                                                  │
└─────────┘ └──────────────────────────────────────────────────┘
```

## 3 · Search

```
┌ FilterPanel (sticky) ┐ ┌ Results ────────────────────────────┐
│ Keywords (chips)     │ │ Avatar @user · 2h · EN · positive   │
│ Phrases              │ │ "Tweet text…"                       │
│ Exclude              │ │ ❤ 2.1K  🔁 412  💬 87  👁 84K  source│
│ Hashtags             │ │ ─────────────────────────────────── │
│ Mentions             │ │ Avatar @user · 4h · EN · neutral    │
│ ─────────            │ │ ...                                 │
│ Lang  | Location     │ │                                     │
│ Min likes/RT/Reply   │ │                                     │
│ From / To dates      │ │                                     │
│ ─────────            │ │                                     │
│ Verified  ◉          │ │                                     │
│ Min followers        │ │                                     │
│ Bio contains         │ │                                     │
│ ─────────            │ │                                     │
│ Content / Sentiment  │ │                                     │
│ Regex (mono)         │ │                                     │
│ Max results / Source │ │                                     │
│ AI classify  ◉       │ │                                     │
│ [   Run search   ]   │ │                                     │
└──────────────────────┘ └─────────────────────────────────────┘
```

## 4 · Live Feed

```
LIVE  [Pause] [Clear]   buffered: 124
─────────────────────────────────────────
[card] @user1 · 3s · EN · positive · 🔥
[card] @user2 · 8s · RU · negative · bot 72%
[card] @user3 · 11s · EN · neutral
...
```

A 1px scanline overlay (`.scanlines`) appears on the empty-state placeholder.

## 5 · Analytics

```
┌ Activity (3 days) ──────────────────────────────────────────┐
│   ___                ___              ___                   │
│  /   \____    ______/   \___    _____/   \___              │
└─────────────────────────────────────────────────────────────┘

┌ Trending hashtags ──────┐  ┌ AI summary ─────[Generate]────┐
│ #ai      ×4.3            │  │ The dataset suggests ...       │
│ #llm     ×3.7            │  │ ...                            │
│ #safety  ×2.9            │  │                                │
└──────────────────────────┘  └────────────────────────────────┘
```

## 6 · Saved Posts

```
[Export ▾  CSV  JSON  XLSX  TXT  SQLite]

[card] saved post 1
[card] saved post 2
...
```

## 7 · Presets

```
┌ New preset ───────────────────────────┐
│ Name           [_______________]      │
│ Keywords (csv) [_______________]      │
│ Cron     [*/30 * * * *]   Alerts ◉   │
│           [   Save preset   ]         │
└───────────────────────────────────────┘

┌ AI safety alerts          🗑 ┐  ┌ Sports digest          🗑 ┐
│ kw: ai safety, alignment    │  │ kw: nba, fifa            │
│ [alerts]  [cron: */30 * *…] │  │ [cron: 0 */6 * * *]     │
└─────────────────────────────┘  └──────────────────────────┘
```

## 8 · Accounts (X bearer tokens)

```
┌ Add account ──────────────────────┐
│ Label   [Personal pro            ]│
│ Bearer  [••••••••••••••          ]│
│         [    Save                ]│
└───────────────────────────────────┘

┌ Personal pro          🗑 ┐    ┌ Lab account            🗑 ┐
│ rate-limit: 412 / 450    │    │ rate-limit: -1            │
│ last used: 2 min ago     │    │ last used: never          │
│ [active]                 │    │ [active]                  │
└──────────────────────────┘    └───────────────────────────┘
```

## 9 · Proxy Manager

```
[+ url]                                              [Health check]

┌ Pool (4) ─────────────────────────────────────────────────────┐
│ URL                       Score  Latency  Failures  Status   │
│ http://1.2.3.4:8080       0.95   142 ms      1       ok      │
│ socks5://5.6.7.8:1080     0.62   780 ms      4       ok      │
│ http://9.9.9.9:80         0.10     —         18      down    │
└────────────────────────────────────────────────────────────────┘
```

## 10 · Settings

Three small cards: **Appearance** (dark switch), **Backend** (current API/WS URLs), **About**.

## 11 · Logs

```
2026-05-15 14:31:01.124 | INFO     | app.main:lifespan:38  - 🚀 Starting XPulse v0.1
2026-05-15 14:31:02.560 | INFO     | app.services.queue    - JobQueue started with 4 workers.
2026-05-15 14:31:03.911 | WARNING  | app.services.x_client - X API 429, sleeping 12s
2026-05-15 14:31:15.203 | DEBUG    | app.ws.manager        - WS connect — total=1
…
```

Lines are colour-coded (rose / amber / sky / muted) and refresh every 4s.
