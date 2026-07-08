# Xquik Export Import

XPulse can import reviewed tweet exports from Xquik through the existing local
post sync workflow.

## Endpoint

```bash
curl -X POST http://localhost:8000/api/twitter/sync-xquik-export \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "rows": [
      {
        "tweetId": "184",
        "full_text": "Launch recap",
        "createdAt": "2026-07-08T10:00:00Z",
        "like_count": "1200",
        "reposts": "44",
        "reply_count": "8"
      }
    ]
  }'
```

## Accepted Fields

- Text: `text`, `full_text`, `content`, `tweet_text`
- ID: `id`, `tweet_id`, `tweetId`, `x_post_id`, `url`
- Date: `created_at`, `createdAt`, `date`, `timestamp`
- Likes: `likes`, `like_count`, `favorite_count`, `favorites`
- Reposts: `retweets`, `retweet_count`, `reposts`, `shares`
- Replies: `replies`, `reply_count`, `comments`

Rows without text are ignored. Rows without an ID receive a stable `xquik-*`
ID derived from their text and row position.
