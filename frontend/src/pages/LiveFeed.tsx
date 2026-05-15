import { Pause, Play, Trash2 } from "lucide-react";
import { useFeed } from "@/stores/feed";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { PostCard } from "@/components/PostCard";

export default function LiveFeed() {
  const { buffer, paused, togglePaused, clear } = useFeed();

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Live Feed</h1>
          <p className="text-sm text-muted-foreground">
            Streaming new posts via WebSocket · <span className="font-mono">{buffer.length}</span> buffered
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={paused ? "warning" : "success"}>{paused ? "PAUSED" : "LIVE"}</Badge>
          <Button variant="outline" size="sm" onClick={togglePaused}>
            {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
            {paused ? " Resume" : " Pause"}
          </Button>
          <Button variant="outline" size="sm" onClick={clear}>
            <Trash2 className="h-3.5 w-3.5" /> Clear
          </Button>
        </div>
      </div>

      {buffer.length === 0 ? (
        <div className="panel text-center text-sm text-muted-foreground py-16 scanlines relative">
          Waiting for events…
        </div>
      ) : (
        <div className="space-y-3">
          {buffer.map((p) => <PostCard key={p.id} post={p} />)}
        </div>
      )}
    </div>
  );
}
