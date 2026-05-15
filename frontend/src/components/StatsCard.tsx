import { type LucideIcon } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatNumber } from "@/lib/utils";

export function StatsCard({
  title,
  value,
  icon: Icon,
  trend,
  hint,
  accent = "primary",
}: {
  title: string;
  value: number | string;
  icon?: LucideIcon;
  trend?: number;
  hint?: string;
  accent?: "primary" | "accent" | "success" | "warning" | "danger";
}) {
  const accentMap: Record<string, string> = {
    primary: "from-primary/20 to-primary/5 text-primary",
    accent: "from-accent/20 to-accent/5 text-accent",
    success: "from-emerald-400/20 to-emerald-400/5 text-emerald-300",
    warning: "from-amber-400/20 to-amber-400/5 text-amber-200",
    danger: "from-rose-500/20 to-rose-500/5 text-rose-300",
  };

  return (
    <Card className="overflow-hidden relative">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>{title}</CardTitle>
        {Icon && (
          <div className={`h-8 w-8 rounded-md bg-gradient-to-br grid place-items-center ${accentMap[accent]}`}>
            <Icon className="h-4 w-4" />
          </div>
        )}
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-semibold font-mono tracking-tight">
          {typeof value === "number" ? formatNumber(value) : value}
        </div>
        {(hint || trend !== undefined) && (
          <p className="mt-1 text-xs text-muted-foreground">
            {trend !== undefined && (
              <span className={trend >= 0 ? "text-emerald-300" : "text-rose-300"}>
                {trend >= 0 ? "▲" : "▼"} {Math.abs(trend).toFixed(1)}%
              </span>
            )}{" "}
            {hint}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
