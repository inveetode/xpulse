import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { useEffect, useState } from "react";

export default function Settings() {
  const [dark, setDark] = useState(document.documentElement.classList.contains("dark"));
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>

      <Card>
        <CardHeader><CardTitle>Appearance</CardTitle></CardHeader>
        <CardContent className="flex items-center justify-between">
          <span>Dark theme</span>
          <Switch checked={dark} onCheckedChange={setDark} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Backend</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm font-mono text-muted-foreground">
          <div>API: <code>{import.meta.env.VITE_API_BASE ?? "/api"}</code></div>
          <div>WS: <code>{import.meta.env.VITE_WS_BASE ?? "/ws"}</code></div>
          <p className="pt-3 text-xs">Edit <code>.env</code> to change endpoints, then restart.</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>About</CardTitle></CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          XPulse v0.1 — local OSINT terminal for the X social network.
          MIT licence. Use responsibly.
        </CardContent>
      </Card>
    </div>
  );
}
