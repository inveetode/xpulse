import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { apiAccounts } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export default function Accounts() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["accounts"], queryFn: apiAccounts.list });
  const [label, setLabel] = useState("");
  const [bearer, setBearer] = useState("");

  const add = useMutation({
    mutationFn: () => apiAccounts.create({ label, bearer_token: bearer }),
    onSuccess: () => {
      setLabel(""); setBearer("");
      qc.invalidateQueries({ queryKey: ["accounts"] });
    },
  });
  const remove = useMutation({
    mutationFn: (id: number) => apiAccounts.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });

  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="text-2xl font-semibold tracking-tight">X Accounts</h1>
      <Card>
        <CardHeader><CardTitle>Add account</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <Input placeholder="Label" value={label} onChange={(e) => setLabel(e.target.value)} />
          <Input
            placeholder="Bearer token"
            value={bearer}
            onChange={(e) => setBearer(e.target.value)}
            type="password"
            className="font-mono"
          />
          <Button onClick={() => add.mutate()} disabled={!label || !bearer || add.isPending} className="w-full">
            <Plus className="h-4 w-4" /> Save
          </Button>
        </CardContent>
      </Card>

      <div className="grid gap-3 md:grid-cols-2">
        {q.data?.map((a: any) => (
          <Card key={a.id}>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle>{a.label}</CardTitle>
              <Button variant="ghost" size="icon" onClick={() => remove.mutate(a.id)}>
                <Trash2 className="h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="text-xs text-muted-foreground font-mono space-y-1">
              <div>rate-limit: {a.rate_limit_remaining}</div>
              <div>last used: {a.last_used_at ? new Date(a.last_used_at).toLocaleString() : "never"}</div>
              <Badge variant={a.is_active ? "success" : "secondary"}>
                {a.is_active ? "active" : "disabled"}
              </Badge>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
