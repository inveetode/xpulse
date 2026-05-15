"""Export posts to CSV / JSON / XLSX / TXT / SQLite dump."""
from __future__ import annotations

import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Literal

import openpyxl
from loguru import logger

from app.config import settings
from app.models.post import Post

ExportFormat = Literal["csv", "json", "xlsx", "txt", "sqlite"]


def _row(p: Post) -> dict:
    return {
        "id": p.id,
        "x_post_id": p.x_post_id,
        "url": p.url,
        "author": p.author.username if p.author else None,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "text": p.text,
        "lang": p.lang,
        "likes": p.likes,
        "retweets": p.retweets,
        "replies": p.replies,
        "quotes": p.quotes,
        "views": p.views,
        "hashtags": ",".join(p.hashtags or []),
        "mentions": ",".join(p.mentions or []),
        "sentiment": p.sentiment,
        "sentiment_score": p.sentiment_score,
        "topic": p.topic,
        "virality_score": p.virality_score,
        "source": p.source,
    }


def export_posts(posts: Iterable[Post], fmt: ExportFormat, filename: str | None = None) -> Path:
    rows: List[dict] = [_row(p) for p in posts]
    out_dir = settings.export_path
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    base = filename or f"xpulse_{timestamp}"
    path = out_dir / f"{base}.{fmt}"

    if fmt == "csv":
        if not rows:
            path.write_text("")
            return path
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    elif fmt == "json":
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    elif fmt == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "posts"
        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for r in rows:
                ws.append([r.get(h) for h in headers])
        wb.save(path)

    elif fmt == "txt":
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(
                    f"[{r['created_at']}] @{r['author']}  ❤{r['likes']} 🔁{r['retweets']}\n"
                    f"{r['text']}\n"
                    f"{r['url']}\n"
                    f"{'-' * 60}\n"
                )

    elif fmt == "sqlite":
        # Build a minimal SQLite from the filtered rows only — never copy the
        # production DB file, which contains secrets (OAuth tokens, API keys).
        with sqlite3.connect(path) as conn:
            cols = list(rows[0].keys()) if rows else ["id"]
            conn.execute(
                f"CREATE TABLE posts ({', '.join(f'{c} TEXT' for c in cols)})"
            )
            for r in rows:
                conn.execute(
                    f"INSERT INTO posts ({','.join(cols)}) VALUES ({','.join(['?'] * len(cols))})",
                    [str(r.get(c, '')) for c in cols],
                )
            conn.commit()

    else:
        raise ValueError(f"Unknown export format: {fmt}")

    logger.info(f"Exported {len(rows)} rows → {path}")
    return path
