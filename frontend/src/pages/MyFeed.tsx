import { useCallback, useEffect, useRef, useState } from "react";
import {
  ExternalLink,
  Heart,
  MessageCircle,
  Plus,
  RefreshCw,
  Repeat2,
  Search,
  User,
  X,
  Download,
  Copy,
  Check,
} from "lucide-react";
import { useAuth } from "@/stores/auth";
import { Button } from "@/components/ui/button";

// ---------- Types ----------

interface TweetAuthor {
  id?: string;
  name?: string;
  username?: string;
  avatar?: string;
  verified?: boolean;
}

interface KwTweet {
  id: string;
  text: string;
  created_at?: string;
  lang?: string;
  likes: number;
  retweets: number;
  replies: number;
  author: TweetAuthor;
}

interface KwFeedResponse {
  tweets: KwTweet[];
  query: string;
  count: number;
  total_in_db: number;
}

interface MyTimelineResponse {
  tweets: KwTweet[];
  count: number;
  total_in_db: number;
  twitter_username?: string;
}

// ---------- Constants ----------

const LS_KEY = "xpulse_feed_keywords";
const DEFAULT_KEYWORDS: string[] = [];
const SUGGESTIONS = ["Bitcoin", "Ethereum", "crypto", "AI", "OpenAI", "Tesla", "Solana", "DeFi"];

const SCRAPER_SCRIPT = `(function() {
  const seen = {};
  const results = [];
  document.querySelectorAll('article[data-testid="tweet"]').forEach(a => {
    const t = a.querySelector('time');
    const link = t && t.closest('a');
    const m = link && link.href.match(/status\\/([0-9]+)/);
    const id = m && m[1];
    if (!id || seen[id]) return;
    seen[id] = 1;
    const textEl = a.querySelector('[data-testid="tweetText"]');
    results.push({
      id,
      text: textEl ? textEl.innerText : '',
      created_at: t ? t.getAttribute('datetime') : null,
      likes:    parseInt(a.querySelector('[data-testid="like"] span')?.innerText || '0') || 0,
      retweets: parseInt(a.querySelector('[data-testid="retweet"] span,[data-testid="unretweet"] span')?.innerText || '0') || 0,
      replies:  parseInt(a.querySelector('[data-testid="reply"] span')?.innerText || '0') || 0,
    });
  });
  copy(JSON.stringify(results));
  console.log('✅ Copied', results.length, 'tweets to clipboard — scroll down and run again to get more');
  return results.length;
})()`;

// ---------- Helpers ----------

function relativeTime(iso?: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  const diff = Date.now() - d.getTime();
  const sec = Math.floor(diff / 1000);
  if (sec < 60) return `${sec}s ago`;
  const min = Math.floor(sec / 60);
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  return `${Math.floor(hr / 24)}d ago`;
}

function fmtNum(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(n);
}

function buildQuery(keywords: string[]): string {
  return keywords.map((k) => (k.includes(" ") ? `"${k}"` : k)).join(" OR ");
}

// ---------- TweetCard ----------

function TweetCard({ tweet }: { tweet: KwTweet }) {
  const { author } = tweet;
  return (
    <div className="panel p-4 space-y-3 hover:ring-1 hover:ring-primary/30 transition-shadow">
      <div className="flex items-center gap-3">
        {author.avatar ? (
          <img
            src={author.avatar}
            alt={author.name ?? "avatar"}
            className="h-9 w-9 rounded-full object-cover border border-border/60 shrink-0"
          />
        ) : (
          <div className="h-9 w-9 rounded-full bg-secondary/60 flex items-center justify-center shrink-0">
            <User className="h-4 w-4 text-muted-foreground" />
          </div>
        )}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-medium text-sm truncate">{author.name ?? "Unknown"}</span>
            {author.verified && (
              <span className="text-[10px] bg-secondary/60 px-1.5 py-0 rounded text-muted-foreground">✓</span>
            )}
            <span className="text-xs text-muted-foreground">@{author.username ?? "unknown"}</span>
          </div>
        </div>
        <span className="text-xs text-muted-foreground shrink-0 font-mono">
          {relativeTime(tweet.created_at)}
        </span>
      </div>

      <p className="text-sm leading-relaxed text-foreground/90 whitespace-pre-wrap break-words">
        {tweet.text}
      </p>

      <div className="flex items-center gap-5 text-xs text-muted-foreground pt-1">
        <span className="flex items-center gap-1.5">
          <Heart className="h-3.5 w-3.5" /> {fmtNum(tweet.likes)}
        </span>
        <span className="flex items-center gap-1.5">
          <Repeat2 className="h-3.5 w-3.5" /> {fmtNum(tweet.retweets)}
        </span>
        <span className="flex items-center gap-1.5">
          <MessageCircle className="h-3.5 w-3.5" /> {fmtNum(tweet.replies)}
        </span>
        {author.username && tweet.id && (
          <a
            href={`https://twitter.com/${author.username}/status/${tweet.id}`}
            target="_blank"
            rel="noreferrer"
            className="ml-auto hover:text-foreground transition-colors"
          >
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </div>
  );
}

// ---------- SyncModal ----------

function SyncModal({
  username,
  onClose,
  onImport,
}: {
  username: string;
  onClose: () => void;
  onImport: (json: string) => void;
}) {
  const [copied, setCopied] = useState(false);
  const [json, setJson] = useState("");

  function copyScript() {
    navigator.clipboard.writeText(SCRAPER_SCRIPT).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="panel w-full max-w-xl space-y-4 p-6">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-base">Sync tweets from Twitter</h2>
          <button onClick={onClose} className="text-muted-foreground hover:text-foreground transition-colors">
            <X className="h-4 w-4" />
          </button>
        </div>

        <ol className="text-sm text-muted-foreground space-y-2 list-decimal list-inside">
          <li>
            Open your Twitter profile:{" "}
            <a
              href={`https://twitter.com/${username}`}
              target="_blank"
              rel="noreferrer"
              className="text-primary underline underline-offset-2 hover:text-primary/80"
            >
              @{username}
            </a>
          </li>
          <li>Open DevTools (F12 → Console tab)</li>
          <li>Paste the script below and press Enter — it copies tweets to clipboard</li>
          <li>Scroll down on the profile and repeat to collect more tweets</li>
          <li>Paste all JSON batches here (they will be merged) and click Import</li>
        </ol>

        <div className="relative">
          <pre className="bg-secondary/40 rounded p-3 text-xs font-mono overflow-auto max-h-36 whitespace-pre-wrap break-all">
            {SCRAPER_SCRIPT}
          </pre>
          <button
            onClick={copyScript}
            className="absolute top-2 right-2 bg-secondary/80 hover:bg-secondary rounded px-2 py-1 text-xs flex items-center gap-1 transition-colors"
          >
            {copied ? <Check className="h-3 w-3 text-green-400" /> : <Copy className="h-3 w-3" />}
            {copied ? "Copied!" : "Copy"}
          </button>
        </div>

        <textarea
          value={json}
          onChange={(e) => setJson(e.target.value)}
          placeholder='Paste JSON output here, e.g. [{"id":"...","text":"..."}]'
          className="w-full bg-secondary/40 rounded p-3 text-xs font-mono h-28 resize-none outline-none placeholder:text-muted-foreground/50 focus:ring-1 focus:ring-primary/40"
        />

        <div className="flex justify-end gap-2">
          <Button variant="outline" size="sm" onClick={onClose}>
            Cancel
          </Button>
          <Button
            size="sm"
            disabled={!json.trim()}
            onClick={() => onImport(json)}
          >
            <Download className="h-3.5 w-3.5 mr-1.5" />
            Import
          </Button>
        </div>
      </div>
    </div>
  );
}

// ---------- Main ----------

export default function MyFeed() {
  const token = useAuth((s) => s.token);
  const authHeader = { Authorization: `Bearer ${token}` };

  const [tab, setTab] = useState<"keywords" | "mine">("keywords");

  // Keyword feed state
  const [keywords, setKeywords] = useState<string[]>(() => {
    try {
      const saved = localStorage.getItem(LS_KEY);
      return saved ? JSON.parse(saved) : DEFAULT_KEYWORDS;
    } catch {
      return DEFAULT_KEYWORDS;
    }
  });
  const [input, setInput] = useState("");
  const [feed, setFeed] = useState<KwFeedResponse | null>(null);
  const [feedLoading, setFeedLoading] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);
  const autoRefreshRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // My Tweets state
  const [timeline, setTimeline] = useState<MyTimelineResponse | null>(null);
  const [timelineLoading, setTimelineLoading] = useState(false);
  const [timelineError, setTimelineError] = useState<string | null>(null);
  const [showSync, setShowSync] = useState(false);
  const [syncing, setSyncing] = useState(false);

  const [toast, setToast] = useState<string | null>(null);

  function showToast(msg: string) {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  }

  function saveKeywords(kw: string[]) {
    setKeywords(kw);
    localStorage.setItem(LS_KEY, JSON.stringify(kw));
  }

  function addKeyword(kw: string) {
    const trimmed = kw.trim();
    if (!trimmed || keywords.includes(trimmed)) return;
    saveKeywords([...keywords, trimmed]);
  }

  function removeKeyword(kw: string) {
    saveKeywords(keywords.filter((k) => k !== kw));
  }

  function handleInputKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      addKeyword(input);
      setInput("");
    }
  }

  const fetchFeed = useCallback(async () => {
    if (keywords.length === 0) { setFeed(null); return; }
    setFeedLoading(true);
    setFeedError(null);
    try {
      const q = encodeURIComponent(buildQuery(keywords));
      const res = await fetch(`/api/twitter/keyword-feed?q=${q}&count=30`, { headers: authHeader });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `Error ${res.status}`);
      }
      setFeed(await res.json());
    } catch (e: any) {
      setFeedError(e.message ?? "Failed to load feed");
    } finally {
      setFeedLoading(false);
    }
  }, [keywords, token]);

  const fetchTimeline = useCallback(async () => {
    setTimelineLoading(true);
    setTimelineError(null);
    try {
      const res = await fetch("/api/twitter/my-timeline?count=100", { headers: authHeader });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `Error ${res.status}`);
      }
      setTimeline(await res.json());
    } catch (e: any) {
      setTimelineError(e.message ?? "Failed to load timeline");
    } finally {
      setTimelineLoading(false);
    }
  }, [token]);

  useEffect(() => { fetchFeed(); }, [fetchFeed]);

  useEffect(() => {
    if (keywords.length > 0) {
      autoRefreshRef.current = setInterval(fetchFeed, 60_000);
    }
    return () => { if (autoRefreshRef.current) clearInterval(autoRefreshRef.current); };
  }, [keywords.length, fetchFeed]);

  useEffect(() => {
    if (tab === "mine") fetchTimeline();
  }, [tab, fetchTimeline]);

  async function handleImport(jsonStr: string) {
    let tweets: any[];
    try {
      const parsed = JSON.parse(jsonStr);
      tweets = Array.isArray(parsed) ? parsed : [];
    } catch {
      showToast("Invalid JSON — please paste the array output from the console script");
      return;
    }
    if (tweets.length === 0) {
      showToast("No tweets found in the pasted JSON");
      return;
    }
    setSyncing(true);
    try {
      const res = await fetch("/api/twitter/sync-tweets", {
        method: "POST",
        headers: { ...authHeader, "Content-Type": "application/json" },
        body: JSON.stringify({ tweets }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `Error ${res.status}`);
      }
      const data = await res.json();
      setShowSync(false);
      showToast(`Imported ${data.inserted} new tweets, updated ${data.updated}`);
      fetchTimeline();
    } catch (e: any) {
      showToast(e.message ?? "Import failed");
    } finally {
      setSyncing(false);
    }
  }

  return (
    <div className="space-y-6 animate-fade-in relative">
      {toast && (
        <div className="fixed top-4 right-4 z-50 panel px-4 py-3 text-sm shadow-lg border border-primary/30 max-w-xs">
          {toast}
        </div>
      )}

      {showSync && timeline && (
        <SyncModal
          username={timeline.twitter_username ?? "me"}
          onClose={() => setShowSync(false)}
          onImport={handleImport}
        />
      )}

      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            <span className="text-gradient">My Feed</span>
          </h1>
          <p className="text-sm text-muted-foreground">Твиты по твоим темам в реальном времени</p>
        </div>
        {tab === "keywords" ? (
          <Button variant="outline" size="sm" onClick={fetchFeed} disabled={feedLoading || keywords.length === 0}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1.5 ${feedLoading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={fetchTimeline} disabled={timelineLoading}>
              <RefreshCw className={`h-3.5 w-3.5 mr-1.5 ${timelineLoading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
            <Button size="sm" onClick={() => setShowSync(true)} disabled={syncing}>
              <Download className="h-3.5 w-3.5 mr-1.5" />
              {syncing ? "Syncing…" : "Sync"}
            </Button>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-border/50">
        {(["keywords", "mine"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              tab === t
                ? "border-primary text-foreground"
                : "border-transparent text-muted-foreground hover:text-foreground"
            }`}
          >
            {t === "keywords" ? "Keyword Feed" : "My Tweets"}
          </button>
        ))}
      </div>

      {/* ── Keyword Feed tab ── */}
      {tab === "keywords" && (
        <>
          <div className="panel p-4 space-y-3">
            <p className="text-xs text-muted-foreground font-medium uppercase tracking-wider">Темы</p>
            <div className="flex flex-wrap gap-2">
              {keywords.map((kw) => (
                <span
                  key={kw}
                  className="inline-flex items-center gap-1 bg-primary/10 text-primary border border-primary/20 rounded-full px-3 py-1 text-sm font-medium"
                >
                  {kw}
                  <button
                    onClick={() => removeKeyword(kw)}
                    className="ml-0.5 rounded-full hover:bg-primary/20 p-0.5 transition-colors"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
              <div className="inline-flex items-center gap-1 border border-dashed border-border rounded-full px-3 py-1">
                <Plus className="h-3 w-3 text-muted-foreground shrink-0" />
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleInputKeyDown}
                  onBlur={() => { if (input.trim()) { addKeyword(input); setInput(""); } }}
                  placeholder="Добавить тему…"
                  className="bg-transparent text-sm outline-none w-28 placeholder:text-muted-foreground"
                />
              </div>
            </div>
            {keywords.length === 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                <span className="text-xs text-muted-foreground mr-1">Попробуй:</span>
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => addKeyword(s)}
                    className="text-xs bg-secondary/50 hover:bg-secondary px-2.5 py-1 rounded-full transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>

          {keywords.length === 0 && (
            <div className="panel flex flex-col items-center justify-center py-20 gap-4 text-center">
              <Search className="h-10 w-10 text-muted-foreground/40" />
              <p className="text-muted-foreground text-sm">Добавь хотя бы одну тему чтобы увидеть ленту</p>
            </div>
          )}
          {keywords.length > 0 && feedLoading && !feed && (
            <div className="panel text-center text-sm text-muted-foreground py-12 animate-pulse">Загрузка твитов…</div>
          )}
          {feedError && (
            <div className="panel text-center text-sm text-destructive py-8">{feedError}</div>
          )}
          {feed && feed.tweets.length === 0 && !feedLoading && (
            <div className="panel flex flex-col items-center gap-3 py-16 text-center">
              <Search className="h-8 w-8 text-muted-foreground/30" />
              <p className="text-sm text-muted-foreground">В базе нет твитов по этим темам.</p>
              <p className="text-xs text-muted-foreground/70 max-w-sm">
                Перейди в{" "}
                <a href="/search" className="underline underline-offset-2 hover:text-foreground transition-colors">Search</a>,{" "}
                введи те же ключевые слова и запусти сбор — после этого они появятся здесь.
              </p>
            </div>
          )}
          {feed && feed.tweets.length > 0 && (
            <>
              <p className="text-xs text-muted-foreground font-mono">
                {feed.count} из {feed.total_in_db} твитов · <span className="text-foreground/70">{feed.query}</span>
              </p>
              <div className="space-y-3">
                {feed.tweets.map((tweet) => <TweetCard key={tweet.id} tweet={tweet} />)}
              </div>
            </>
          )}
        </>
      )}

      {/* ── My Tweets tab ── */}
      {tab === "mine" && (
        <>
          {timelineLoading && !timeline && (
            <div className="panel text-center text-sm text-muted-foreground py-12 animate-pulse">Загрузка твитов…</div>
          )}
          {timelineError && (
            <div className="panel text-center text-sm text-destructive py-8">{timelineError}</div>
          )}
          {timeline && timeline.tweets.length === 0 && !timelineLoading && (
            <div className="panel flex flex-col items-center gap-4 py-16 text-center">
              <Search className="h-8 w-8 text-muted-foreground/30" />
              <p className="text-sm text-muted-foreground">Нет синхронизированных твитов.</p>
              <p className="text-xs text-muted-foreground/70 max-w-sm">
                Нажми <strong>Sync</strong> чтобы импортировать твои твиты из Twitter.
              </p>
              <Button size="sm" onClick={() => setShowSync(true)}>
                <Download className="h-3.5 w-3.5 mr-1.5" />
                Sync my tweets
              </Button>
            </div>
          )}
          {timeline && timeline.tweets.length > 0 && (
            <>
              <p className="text-xs text-muted-foreground font-mono">
                {timeline.count} из {timeline.total_in_db} твитов
                {timeline.twitter_username && (
                  <> · <span className="text-foreground/70">@{timeline.twitter_username}</span></>
                )}
              </p>
              <div className="space-y-3">
                {timeline.tweets.map((tweet) => <TweetCard key={tweet.id} tweet={tweet} />)}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
