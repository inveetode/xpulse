import { useQuery } from "@tanstack/react-query";
import {
  Activity, Database, Hash, Radio, Sparkles, Users,
} from "lucide-react";
import { apiAnalytics, apiPosts, type PostOut } from "@/lib/api";
import { ActivityChart } from "@/components/ActivityChart";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatsCard } from "@/components/StatsCard";
import { PostCard } from "@/components/PostCard";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

export default function Dashboard() {
  const stats = useQuery({
    queryKey: ["dash-stats"],
    queryFn: apiAnalytics.dashboard,
    refetchInterval: 5_000,
  });

  const ts = useQuery({
    queryKey: ["dash-ts"],
    queryFn: () => apiAnalytics.timeseries(24, 60),
    refetchInterval: 30_000,
  });

  const top = useQuery({ queryKey: ["dash-top"], queryFn: apiAnalytics.top, refetchInterval: 30_000 });
  const recent = useQuery({
    queryKey: ["dash-recent"],
    queryFn: () => apiPosts.list({ page: 1, page_size: 6, sort: "fetched_at" }),
    refetchInterval: 10_000,
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-sm text-muted-foreground">Real-time overview · <span className="font-mono">streaming via WS</span></p>
        </div>
        <Badge variant="success">
          <span className="h-1.5 w-1.5 rounded-full mr-1.5 bg-emerald-300 animate-pulse" /> ONLINE
        </Badge>
      </div>

      {/* KPIs */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
        <StatsCard title="Posts captured" value={stats.data?.posts_total ?? 0} icon={Database} accent="primary" />
        <StatsCard title="Unique authors" value={stats.data?.authors_total ?? 0} icon={Users} accent="accent" />
        <StatsCard title="Speed / min"   value={stats.data?.speed_per_minute ?? 0} icon={Activity} accent="success" hint="last minute" />
        <StatsCard title="Active tasks"  value={stats.data?.active_tasks ?? 0} icon={Radio} accent="warning" />
        <StatsCard title="WS clients"    value={stats.data?.ws_clients ?? 0} icon={Sparkles} accent="primary" />
      </div>

      {/* Activity chart */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Activity (last 24h)</CardTitle>
          </CardHeader>
          <CardContent>
            {ts.data ? <ActivityChart data={ts.data} /> : <Skeleton className="h-[220px]" />}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Hash className="h-3.5 w-3.5" /> Top hashtags</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {top.data?.hashtags.slice(0, 12).map(([tag, n]) => (
              <div key={tag} className="flex items-center justify-between text-sm">
                <span className="text-foreground">#{tag}</span>
                <span className="text-xs text-muted-foreground font-mono">{n}</span>
              </div>
            )) ?? <Skeleton className="h-32" />}
          </CardContent>
        </Card>
      </div>

      {/* Top keywords + recent posts */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Top keywords</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {top.data?.keywords.slice(0, 24).map(([kw, n]) => (
              <span
                key={kw}
                className="px-2 py-1 text-xs rounded-md bg-secondary/40 border border-border font-mono"
              >
                {kw} <span className="text-muted-foreground">·{n}</span>
              </span>
            ))}
          </CardContent>
        </Card>

        <div className="lg:col-span-2 space-y-3">
          <h2 className="text-sm uppercase tracking-wider text-muted-foreground px-1">Latest posts</h2>
          {recent.data?.items.slice(0, 6).map((p: PostOut) => <PostCard key={p.id} post={p} />)}
          {!recent.data && <Skeleton className="h-40" />}
        </div>
      </div>
    </div>
  );
}
