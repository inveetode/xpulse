import { useEffect, useState } from "react";
import { Bell, LogOut, Moon, Search, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/stores/auth";
import { feedSocket } from "@/lib/ws";

export function TopBar({ onCommand }: { onCommand: () => void }) {
  const { username, logout } = useAuth();
  const [connected, setConnected] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">(
    document.documentElement.classList.contains("dark") ? "dark" : "light"
  );

  useEffect(() => {
    return feedSocket.on((m) => {
      if (m.type === "_open") setConnected(true);
      if (m.type === "_close" || m.type === "_error") setConnected(false);
    });
  }, []);

  const toggleTheme = () => {
    document.documentElement.classList.toggle("dark");
    setTheme(document.documentElement.classList.contains("dark") ? "dark" : "light");
  };

  return (
    <header className="h-14 border-b border-border/60 bg-card/30 backdrop-blur-2xl flex items-center px-4 gap-3">
      <button
        onClick={onCommand}
        className="flex items-center gap-2 h-9 px-3 rounded-md border border-border bg-input/40
                   text-sm text-muted-foreground hover:text-foreground transition-colors w-72"
      >
        <Search className="h-4 w-4" />
        <span>Search anything…</span>
        <kbd className="ml-auto font-mono text-[10px] px-1.5 py-0.5 rounded bg-secondary/60 border border-border">⌘K</kbd>
      </button>

      <div className="ml-auto flex items-center gap-2">
        <Badge variant={connected ? "success" : "danger"}>
          <span className={"h-1.5 w-1.5 rounded-full mr-1.5 " + (connected ? "bg-emerald-300 animate-pulse" : "bg-rose-300")} />
          {connected ? "LIVE" : "OFFLINE"}
        </Badge>
        <Button variant="ghost" size="icon" onClick={toggleTheme} title="Toggle theme">
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>
        <Button variant="ghost" size="icon" title="Notifications">
          <Bell className="h-4 w-4" />
        </Button>
        <div className="px-3 text-xs text-muted-foreground font-mono">@{username ?? "guest"}</div>
        <Button variant="ghost" size="icon" onClick={logout} title="Logout">
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
