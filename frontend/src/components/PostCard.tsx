import { ExternalLink, Bookmark, Heart, MessageCircle, Repeat2, Eye, ShieldCheck, Bot } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { PostOut } from "@/lib/api";
import { apiPosts } from "@/lib/api";
import { formatNumber, relativeTime } from "@/lib/utils";

const sentimentColor = {
  positive: "success",
  negative: "danger",
  neutral: "secondary",
} as const;

export function PostCard({ post, onChange }: { post: PostOut; onChange?: (p: PostOut) => void }) {
  const a = post.author;
  const toggleSave = async () => {
    const updated = await apiPosts.toggleSave(post.id);
    onChange?.(updated);
  };

  return (
    <article className="panel hover:ring-1 hover:ring-primary/30 transition-shadow animate-slide-up">
      <header className="flex items-start gap-3">
        <div className="h-10 w-10 rounded-full bg-secondary/60 overflow-hidden ring-1 ring-border shrink-0">
          {a?.avatar_url ? (
            <img src={a.avatar_url} alt="" className="h-full w-full object-cover" />
          ) : (
            <div className="h-full w-full bg-gradient-to-br from-primary/30 to-accent/30" />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 text-sm">
            <span className="font-semibold truncate">{a?.display_name ?? "—"}</span>
            {a?.verified && <ShieldCheck className="h-3.5 w-3.5 text-sky-400" />}
            <span className="text-muted-foreground truncate">@{a?.username ?? "unknown"}</span>
            <span className="text-muted-foreground/60">·</span>
            <span className="text-xs text-muted-foreground">{relativeTime(post.created_at)}</span>
          </div>
          <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
            {post.lang && <Badge variant="info">{post.lang.toUpperCase()}</Badge>}
            {post.sentiment && (
              <Badge variant={sentimentColor[post.sentiment as keyof typeof sentimentColor] ?? "secondary"}>
                {post.sentiment}
              </Badge>
            )}
            {post.topic && <Badge variant="accent">#{post.topic}</Badge>}
            {post.virality_score != null && post.virality_score > 0.5 && (
              <Badge variant="warning">🔥 viral {(post.virality_score * 100).toFixed(0)}%</Badge>
            )}
            {a?.bot_score != null && a.bot_score > 0.6 && (
              <Badge variant="danger">
                <Bot className="h-3 w-3 mr-1" /> bot {(a.bot_score * 100).toFixed(0)}%
              </Badge>
            )}
          </div>
        </div>
        <Button variant="ghost" size="icon" onClick={toggleSave} title="Save">
          <Bookmark className={"h-4 w-4 " + (post.saved ? "fill-primary text-primary" : "")} />
        </Button>
      </header>

      <p className="mt-3 text-sm leading-relaxed whitespace-pre-wrap">{post.text}</p>

      {post.media?.length > 0 && (
        <div className="mt-3 grid grid-cols-2 gap-2">
          {post.media.slice(0, 4).map((m, i) =>
            m.url ? (
              <img
                key={i}
                src={m.url}
                alt=""
                className="rounded-md border border-border max-h-40 w-full object-cover"
              />
            ) : null
          )}
        </div>
      )}

      <footer className="mt-3 flex items-center gap-4 text-xs text-muted-foreground font-mono">
        <span className="flex items-center gap-1"><Heart className="h-3.5 w-3.5" /> {formatNumber(post.likes)}</span>
        <span className="flex items-center gap-1"><Repeat2 className="h-3.5 w-3.5" /> {formatNumber(post.retweets)}</span>
        <span className="flex items-center gap-1"><MessageCircle className="h-3.5 w-3.5" /> {formatNumber(post.replies)}</span>
        <span className="flex items-center gap-1"><Eye className="h-3.5 w-3.5" /> {formatNumber(post.views)}</span>
        <span className="ml-auto flex items-center gap-2">
          <Badge variant={post.source === "api" ? "secondary" : "warning"}>{post.source}</Badge>
          {post.url && (
            <a href={post.url} target="_blank" rel="noreferrer" className="hover:text-foreground transition-colors">
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </span>
      </footer>
    </article>
  );
}
