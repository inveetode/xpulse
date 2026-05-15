import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiProxies } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export default function ProxyManager() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["proxies"], queryFn: apiProxies.list, refetchInterval: 15_000 });
  const [url, setUrl] = useState("");

  const add = useMutation({
    mutationFn: () => apiProxies.create({ url, protocol: url.split(":")[0] }),
    onSuccess: () => { setUrl(""); qc.invalidateQueries({ queryKey: ["proxies"] }); },
  });
  const remove = useMutation({
    mutationFn: (id: number) => apiProxies.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["proxies"] }),
  });
  const test = useMutation({
    mutationFn: () => apiProxies.test(),
    onSuccess: () => toast.success("Health-check launched"),
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Proxy Manager</h1>
        <Button variant="outline" size="sm" onClick={() => test.mutate()}>
          <Activity className="h-3.5 w-3.5" /> Health check
        </Button>
      </div>

      <Card>
        <CardHeader><CardTitle>Add proxy</CardTitle></CardHeader>
        <CardContent className="flex gap-2">
          <Input
            placeholder="http://user:pass@host:8080  or  socks5://1.2.3.4:1080"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="font-mono"
          />
          <Button onClick={() => add.mutate()} disabled={!url}>
            <Plus className="h-4 w-4" />
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Pool ({q.data?.length ?? 0})</CardTitle></CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm font-mono">
              <thead className="text-xs uppercase text-muted-foreground">
                <tr className="border-b border-border">
                  <th className="text-left py-2">URL</th>
                  <th>Score</th>
                  <th>Latency</th>
                  <th>Failures</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {q.data?.map((p: any) => (
                  <tr key={p.id} className="border-b border-border/50 hover:bg-secondary/30">
                    <td className="py-2 truncate max-w-xs">{p.url}</td>
                    <td className="text-center">{p.score?.toFixed(2)}</td>
                    <td className="text-center">{p.latency_ms ? `${p.latency_ms.toFixed(0)} ms` : "—"}</td>
                    <td className="text-center">{p.failures}</td>
                    <td className="text-center">
                      <Badge variant={p.is_active && p.score > 0.3 ? "success" : "danger"}>
                        {p.is_active && p.score > 0.3 ? "ok" : "down"}
                      </Badge>
                    </td>
                    <td>
                      <Button variant="ghost" size="icon" onClick={() => remove.mutate(p.id)}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {(q.data?.length ?? 0) === 0 && (
              <p className="text-center text-sm text-muted-foreground py-6">Pool is empty.</p>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
