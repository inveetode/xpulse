import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  apiPosts, apiSearch, type PostOut, type SearchFilters,
} from "@/lib/api";
import { FilterPanel } from "@/components/FilterPanel";
import { PostCard } from "@/components/PostCard";
import { Skeleton } from "@/components/ui/skeleton";

const empty: SearchFilters = {
  keywords: [],
  phrases: [],
  exclude: [],
  hashtags: [],
  mentions: [],
  min_likes: 0,
  min_retweets: 0,
  min_replies: 0,
  min_views: 0,
  min_followers: 0,
  content_type: "any",
  sentiment: "any",
  ai_classify: false,
  min_relevance: 0,
  max_results: 200,
  source: "auto",
};

export default function Search() {
  const qc = useQueryClient();
  const [filters, setFilters] = useState<SearchFilters>(empty);

  const posts = useQuery({
    queryKey: ["posts", filters.keywords, filters.hashtags],
    queryFn: () => apiPosts.list({ page: 1, page_size: 50, sort: "created_at" }),
    refetchInterval: 8_000,
  });

  const startSearch = useMutation({
    mutationFn: () => apiSearch.start(filters),
    onSuccess: (t) => {
      toast.success(`Task #${t.id} queued`);
      qc.invalidateQueries({ queryKey: ["posts"] });
    },
    onError: (e: any) =>
      toast.error(e?.response?.data?.detail ?? "Search failed — check filters"),
  });

  return (
    <div className="grid gap-6 lg:grid-cols-[320px_1fr] animate-fade-in">
      <div>
        <FilterPanel
          value={filters}
          onChange={setFilters}
          onSubmit={() => startSearch.mutate()}
          busy={startSearch.isPending}
        />
      </div>
      <div className="space-y-3">
        <header className="flex items-center justify-between">
          <h1 className="text-xl font-semibold tracking-tight">Results</h1>
          <span className="text-xs text-muted-foreground font-mono">
            {posts.data?.meta?.total ?? 0} total
          </span>
        </header>

        {posts.isLoading
          ? Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-32" />)
          : posts.data?.items.map((p: PostOut) => (
              <PostCard
                key={p.id}
                post={p}
                onChange={() => qc.invalidateQueries({ queryKey: ["posts"] })}
              />
            ))}
        {posts.data?.items.length === 0 && (
          <div className="panel text-center text-sm text-muted-foreground py-10">
            No posts yet. Configure filters and run a search.
          </div>
        )}
      </div>
    </div>
  );
}
