import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { apiExports, apiPosts } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { PostCard } from "@/components/PostCard";

export default function SavedPosts() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["saved-posts"],
    queryFn: () => apiPosts.list({ saved: true, page_size: 200 }),
  });

  const exportNow = async (fmt: string) => {
    try {
      const r = await apiExports.download({ format: fmt, saved_only: true, limit: 5000 });
      const url = URL.createObjectURL(r.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `xpulse_saved.${fmt}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      toast.error(e?.response?.data?.detail ?? "Export failed");
    }
  };

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Saved Posts</h1>
        <div className="flex gap-2">
          {["csv", "json", "xlsx", "txt", "sqlite"].map((f) => (
            <Button key={f} variant="outline" size="sm" onClick={() => exportNow(f)}>
              <Download className="h-3.5 w-3.5" /> {f.toUpperCase()}
            </Button>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        {q.data?.items.length === 0 && (
          <div className="panel text-center text-sm text-muted-foreground py-12">
            No saved posts yet. Tap the bookmark on any result to save it.
          </div>
        )}
        {q.data?.items.map((p: any) => (
          <PostCard
            key={p.id}
            post={p}
            onChange={() => qc.invalidateQueries({ queryKey: ["saved-posts"] })}
          />
        ))}
      </div>
    </div>
  );
}
