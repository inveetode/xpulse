import { NavLink } from "react-router-dom";
import {
  Activity,
  Bird,
  BookmarkCheck,
  Cog,
  Database,
  Filter,
  LayoutDashboard,
  Network,
  Radio,
  ScrollText,
  Search,
  Sparkles,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/search", label: "Search", icon: Search },
  { to: "/live", label: "Live Feed", icon: Radio },
  { to: "/my-feed", label: "My Feed", icon: Bird },
  { to: "/analytics", label: "Analytics", icon: Sparkles },
  { to: "/saved", label: "Saved", icon: BookmarkCheck },
  { to: "/presets", label: "Presets", icon: Filter },
  { to: "/accounts", label: "X Accounts", icon: Users },
  { to: "/proxies", label: "Proxies", icon: Network },
  { to: "/settings", label: "Settings", icon: Cog },
  { to: "/logs", label: "Logs", icon: ScrollText },
];

export function Sidebar() {
  return (
    <aside className="hidden lg:flex w-[220px] flex-col border-r border-border/60 bg-card/30 backdrop-blur-2xl">
      <div className="px-4 pt-5 pb-4">
        <div className="flex items-center gap-2">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-primary to-accent flex items-center justify-center shadow-glow">
            <Activity className="h-4 w-4 text-primary-foreground" strokeWidth={2.5} />
          </div>
          <div className="flex flex-col leading-tight">
            <span className="text-sm font-semibold tracking-tight text-gradient">XPulse</span>
            <span className="text-[10px] uppercase tracking-widest text-muted-foreground">v0.1 · terminal</span>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-2 py-2 flex flex-col gap-0.5">
        {NAV.map((it) => (
          <NavLink
            key={it.to}
            to={it.to}
            end={it.to === "/"}
            className={({ isActive }) =>
              cn(
                "group flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors",
                "text-muted-foreground hover:text-foreground hover:bg-secondary/40",
                isActive && "bg-secondary/60 text-foreground ring-1 ring-primary/30"
              )
            }
          >
            <it.icon className="h-4 w-4 shrink-0 group-hover:text-primary transition-colors" />
            <span>{it.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-3 border-t border-border/60 text-[10px] text-muted-foreground/70 font-mono">
        ⌘K · command palette
      </div>
    </aside>
  );
}
