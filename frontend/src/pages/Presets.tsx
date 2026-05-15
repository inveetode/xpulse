import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiPresets } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";

export default function Presets() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["presets"], queryFn: apiPresets.list });
  const [name, setName] = useState("");
  const [keywords, setKeywords] = useState("");
  const [alert, setAlert] = useState(false);
  const [cron, setCron] = useState("");

  const create = useMutation({
    mutationFn: () =>
      apiPresets.create({
        name,
        description: null,
        filters: {
          keywords: keywords.split(",").map((s) => s.trim()).filter(Boolean),
        },
        alert_enabled: alert,
        schedule_cron: cron || null,
      }),
    onSuccess: () => {
      toast.success("Preset saved");
      setName(""); setKeywords(""); setAlert(false); setCron("");
      qc.invalidateQueries({ queryKey: ["presets"] });
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail ?? "Failed"),
  });

  const remove = useMutation({
    mutationFn: (id: number) => apiPresets.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["presets"] }),
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="text-2xl font-semibold tracking-tight">Presets</h1>

      <Card>
        <CardHeader><CardTitle>New preset</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <Input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} />
          <Textarea
            placeholder="Comma-separated keywords (openai, llm, ai)"
            value={keywords}
            onChange={(e) => setKeywords(e.target.value)}
          />
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs uppercase text-muted-foreground">Cron schedule</label>
              <Input
                placeholder="*/30 * * * *"
                value={cron}
                onChange={(e) => setCron(e.target.value)}
                className="font-mono"
              />
            </div>
            <div className="flex items-end justify-between">
              <span className="text-xs uppercase text-muted-foreground">Alerts</span>
              <Switch checked={alert} onCheckedChange={setAlert} />
            </div>
          </div>
          <Button
            onClick={() => create.mutate()}
            disabled={!name || !keywords || create.isPending}
            className="w-full"
          >
            <Plus className="h-4 w-4" /> Save preset
          </Button>
        </CardContent>
      </Card>

      <div className="grid gap-3 md:grid-cols-2">
        {q.data?.map((p: any) => (
          <Card key={p.id}>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle>{p.name}</CardTitle>
              <Button variant="ghost" size="icon" onClick={() => remove.mutate(p.id)}>
                <Trash2 className="h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="text-xs text-muted-foreground font-mono break-all">
                {(p.filters?.keywords ?? []).join(", ") || "—"}
              </div>
              <div className="flex flex-wrap gap-1">
                {p.alert_enabled && <Badge variant="warning">alerts</Badge>}
                {p.schedule_cron && <Badge variant="info">cron: {p.schedule_cron}</Badge>}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
