import { useState } from "react";
import { Filter, Sparkles, X } from "lucide-react";
import type { SearchFilters } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";

interface Props {
  value: SearchFilters;
  onChange: (v: SearchFilters) => void;
  onSubmit: () => void;
  busy?: boolean;
}

function ChipInput({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
}) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const t = draft.trim();
    if (!t) return;
    onChange(Array.from(new Set([...value, t])));
    setDraft("");
  };
  return (
    <div className="space-y-1.5">
      <label className="text-xs uppercase tracking-wider text-muted-foreground">{label}</label>
      <div className="flex gap-1">
        <Input
          value={draft}
          placeholder={placeholder}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              add();
            }
          }}
        />
        <Button type="button" variant="secondary" size="sm" onClick={add}>add</Button>
      </div>
      {value.length > 0 && (
        <div className="flex flex-wrap gap-1 pt-1">
          {value.map((v) => (
            <Badge key={v} variant="secondary" className="gap-1">
              {v}
              <button onClick={() => onChange(value.filter((x) => x !== v))}>
                <X className="h-3 w-3" />
              </button>
            </Badge>
          ))}
        </div>
      )}
    </div>
  );
}

export function FilterPanel({ value, onChange, onSubmit, busy }: Props) {
  const update = (patch: Partial<SearchFilters>) => onChange({ ...value, ...patch });

  return (
    <Card className="sticky top-4">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="flex items-center gap-2">
          <Filter className="h-3.5 w-3.5" /> Filters
        </CardTitle>
        <Badge variant="info">live</Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <ChipInput
          label="Keywords"
          value={value.keywords ?? []}
          onChange={(v) => update({ keywords: v })}
          placeholder="e.g. openai, llm"
        />
        <ChipInput
          label="Phrases"
          value={value.phrases ?? []}
          onChange={(v) => update({ phrases: v })}
          placeholder='"breaking news"'
        />
        <ChipInput
          label="Exclude"
          value={value.exclude ?? []}
          onChange={(v) => update({ exclude: v })}
          placeholder="spam, ad"
        />
        <ChipInput
          label="Hashtags"
          value={value.hashtags ?? []}
          onChange={(v) => update({ hashtags: v })}
          placeholder="ai"
        />
        <ChipInput
          label="Mentions"
          value={value.mentions ?? []}
          onChange={(v) => update({ mentions: v })}
          placeholder="elonmusk"
        />

        <Separator />

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Lang</label>
            <Input
              value={value.lang ?? ""}
              onChange={(e) => update({ lang: e.target.value || null })}
              placeholder="en"
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Location</label>
            <Input
              value={value.location ?? ""}
              onChange={(e) => update({ location: e.target.value || null })}
              placeholder="USA"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Min likes</label>
            <Input
              type="number" min={0}
              value={value.min_likes ?? 0}
              onChange={(e) => update({ min_likes: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Min retweets</label>
            <Input
              type="number" min={0}
              value={value.min_retweets ?? 0}
              onChange={(e) => update({ min_retweets: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Min replies</label>
            <Input
              type="number" min={0}
              value={value.min_replies ?? 0}
              onChange={(e) => update({ min_replies: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Min views</label>
            <Input
              type="number" min={0}
              value={value.min_views ?? 0}
              onChange={(e) => update({ min_views: Number(e.target.value) })}
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">From</label>
            <Input
              type="datetime-local"
              value={value.date_from ?? ""}
              onChange={(e) => update({ date_from: e.target.value || null })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">To</label>
            <Input
              type="datetime-local"
              value={value.date_to ?? ""}
              onChange={(e) => update({ date_to: e.target.value || null })}
            />
          </div>
        </div>

        <Separator />

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label className="text-xs uppercase text-muted-foreground">Verified only</label>
            <Switch
              checked={!!value.verified_only}
              onCheckedChange={(v) => update({ verified_only: v })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Min followers</label>
            <Input
              type="number" min={0}
              value={value.min_followers ?? 0}
              onChange={(e) => update({ min_followers: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Bio contains</label>
            <Input
              value={value.bio_contains ?? ""}
              onChange={(e) => update({ bio_contains: e.target.value || null })}
              placeholder="developer"
            />
          </div>
        </div>

        <Separator />

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Content</label>
            <Select
              value={value.content_type ?? "any"}
              onValueChange={(v) => update({ content_type: v as any })}
            >
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="any">Any</SelectItem>
                <SelectItem value="text">Text</SelectItem>
                <SelectItem value="photo">Photo</SelectItem>
                <SelectItem value="video">Video</SelectItem>
                <SelectItem value="link">Link</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Sentiment</label>
            <Select
              value={value.sentiment ?? "any"}
              onValueChange={(v) => update({ sentiment: v as any })}
            >
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="any">Any</SelectItem>
                <SelectItem value="positive">Positive</SelectItem>
                <SelectItem value="negative">Negative</SelectItem>
                <SelectItem value="neutral">Neutral</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="text-xs uppercase text-muted-foreground flex items-center gap-1">
            <Sparkles className="h-3 w-3" /> Regex
          </label>
          <Input
            value={value.regex ?? ""}
            onChange={(e) => update({ regex: e.target.value || null })}
            placeholder="(?i)bug|crash|err"
            className="font-mono"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Max results</label>
            <Input
              type="number" min={1} max={10000}
              value={value.max_results ?? 200}
              onChange={(e) => update({ max_results: Number(e.target.value) })}
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs uppercase text-muted-foreground">Source</label>
            <Select value={value.source ?? "auto"} onValueChange={(v) => update({ source: v as any })}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="auto">Auto</SelectItem>
                <SelectItem value="api">X API</SelectItem>
                <SelectItem value="scrape">Scrape</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="flex items-center justify-between pt-1">
          <label className="text-xs uppercase text-muted-foreground">AI classify</label>
          <Switch
            checked={!!value.ai_classify}
            onCheckedChange={(v) => update({ ai_classify: v })}
          />
        </div>

        <Button onClick={onSubmit} disabled={busy} className="w-full">
          {busy ? "Searching…" : "Run search"}
        </Button>
      </CardContent>
    </Card>
  );
}
