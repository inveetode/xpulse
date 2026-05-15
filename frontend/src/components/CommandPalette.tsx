import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Command } from "cmdk";
import {
  BookmarkCheck, Cog, Filter, LayoutDashboard, Network, Radio,
  ScrollText, Search as SearchIcon, Sparkles, Users,
} from "lucide-react";

const COMMANDS = [
  { label: "Dashboard", to: "/", icon: LayoutDashboard },
  { label: "Search posts", to: "/search", icon: SearchIcon },
  { label: "Live feed", to: "/live", icon: Radio },
  { label: "Analytics", to: "/analytics", icon: Sparkles },
  { label: "Saved posts", to: "/saved", icon: BookmarkCheck },
  { label: "Presets", to: "/presets", icon: Filter },
  { label: "X Accounts", to: "/accounts", icon: Users },
  { label: "Proxies", to: "/proxies", icon: Network },
  { label: "Settings", to: "/settings", icon: Cog },
  { label: "Logs", to: "/logs", icon: ScrollText },
];

export function CommandPalette({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) {
  const navigate = useNavigate();
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        onOpenChange(!open);
      }
      if (e.key === "Escape") onOpenChange(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onOpenChange]);

  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-start justify-center pt-[12vh]"
      onClick={() => onOpenChange(false)}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-xl glass-strong rounded-xl shadow-card overflow-hidden ring-1 ring-primary/20"
      >
        <Command label="Command palette" loop>
          <div className="flex items-center px-4 border-b border-border/70">
            <SearchIcon className="h-4 w-4 text-muted-foreground" />
            <Command.Input
              autoFocus
              placeholder="Jump to a page or run a command…"
              className="flex-1 h-12 bg-transparent outline-none px-3 text-sm placeholder:text-muted-foreground"
            />
            <kbd className="text-[10px] font-mono text-muted-foreground">ESC</kbd>
          </div>
          <Command.List className="max-h-[60vh] overflow-y-auto p-2">
            <Command.Empty className="py-8 text-center text-sm text-muted-foreground">
              No matches.
            </Command.Empty>
            <Command.Group heading="Navigate" className="text-xs text-muted-foreground px-2">
              {COMMANDS.map((c) => (
                <Command.Item
                  key={c.to}
                  value={c.label}
                  onSelect={() => {
                    navigate(c.to);
                    onOpenChange(false);
                  }}
                  className="flex items-center gap-2 px-2 py-2 rounded-md cursor-pointer
                             aria-selected:bg-primary/15 aria-selected:text-foreground transition-colors"
                >
                  <c.icon className="h-4 w-4 opacity-70" />
                  <span className="text-sm text-foreground">{c.label}</span>
                  <kbd className="ml-auto text-[10px] font-mono text-muted-foreground">↵</kbd>
                </Command.Item>
              ))}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  );
}
