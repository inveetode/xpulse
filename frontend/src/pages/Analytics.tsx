import { useQuery } from "@tanstack/react-query";
import { Sparkles, TrendingUp } from "lucide-react";
import { apiAnalytics } from "@/lib/api";
import { ActivityChart } from "@/components/ActivityChart";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { useState } from "react";

export default function Analytics() {
  const ts = useQuery({ queryKey: ["an-ts"], queryFn: () => apiAnalytics.timeseries(72, 60) });
  const trend = useQuery({ queryKey: ["an-trend"], queryFn: () => apiAnalytics.trending(2) });
  const [summary, setSummary] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const summarise = async () => {
    setBusy(true);
    try {
      const r = await apiAnalytics.summary();
      setSummary(r.summary);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Analytics</h1>
        <p className="text-sm text-muted-foreground">Trends · clusters · AI summaries</p>
      </div>

      <Card>
        <CardHeader><CardTitle>Activity (3 days)</CardTitle></CardHeader>
        <CardContent>
          {ts.data ? <ActivityChart data={ts.data} /> : <Skeleton className="h-[220px]" />}
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><TrendingUp className="h-4 w-4" /> Trending hashtags</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {trend.data?.length ? (
              trend.data.slice(0, 20).map(([tag, score]) => (
                <div key={tag} className="flex items-center justify-between text-sm">
                  <span>#{tag}</span>
                  <Badge variant="warning">×{score}</Badge>
                </div>
              ))
            ) : <p className="text-sm text-muted-foreground">No trends detected yet.</p>}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle className="flex items-center gap-2"><Sparkles className="h-4 w-4" /> AI summary</CardTitle>
            <Button size="sm" variant="outline" onClick={summarise} disabled={busy}>
              {busy ? "Summarising…" : "Generate"}
            </Button>
          </CardHeader>
          <CardContent>
            {summary
              ? <p className="text-sm leading-relaxed">{summary}</p>
              : <p className="text-sm text-muted-foreground">Click Generate to summarise top posts.</p>}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
