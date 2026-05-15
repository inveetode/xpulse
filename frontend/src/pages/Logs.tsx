import { useQuery } from "@tanstack/react-query";
import { apiLogs } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const colourFor = (line: string) => {
  if (/ERROR/.test(line)) return "text-rose-300";
  if (/WARNING|WARN/.test(line)) return "text-amber-200";
  if (/INFO/.test(line)) return "text-sky-300";
  if (/DEBUG/.test(line)) return "text-muted-foreground";
  return "text-foreground";
};

export default function Logs() {
  const q = useQuery({
    queryKey: ["logs"],
    queryFn: () => apiLogs.tail(500),
    refetchInterval: 4_000,
  });

  return (
    <div className="space-y-4 animate-fade-in">
      <h1 className="text-2xl font-semibold tracking-tight">Logs</h1>
      <Card>
        <CardHeader>
          <CardTitle>Backend log · live tail</CardTitle>
        </CardHeader>
        <CardContent>
          <pre className="text-xs font-mono leading-5 max-h-[70vh] overflow-y-auto scrollbar-thin">
            {q.data?.lines.map((l, i) => (
              <div key={i} className={colourFor(l)}>{l}</div>
            ))}
          </pre>
        </CardContent>
      </Card>
    </div>
  );
}
