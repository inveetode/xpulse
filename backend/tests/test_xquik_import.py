from app.services.xquik_import import normalize_xquik_tweet_rows


def test_normalize_xquik_export_aliases():
    rows = [
        {
            "tweetId": "184",
            "full_text": "Launch recap",
            "createdAt": "2026-07-08T10:00:00Z",
            "like_count": "1,200",
            "reposts": "44",
            "reply_count": "8",
        }
    ]

    tweets = normalize_xquik_tweet_rows(rows)

    assert tweets == [
        {
            "id": "184",
            "text": "Launch recap",
            "created_at": "2026-07-08T10:00:00Z",
            "likes": 1200,
            "retweets": 44,
            "replies": 8,
        }
    ]


def test_normalize_xquik_export_skips_empty_text_and_falls_back_id():
    rows = [
        {"id": "skip", "text": "   "},
        {"content": "Imported without id", "likes": "bad"},
    ]

    tweets = normalize_xquik_tweet_rows(rows)

    assert len(tweets) == 1
    assert tweets[0]["id"].startswith("xquik-")
    assert tweets[0]["text"] == "Imported without id"
    assert tweets[0]["likes"] == 0
