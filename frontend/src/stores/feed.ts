import { create } from "zustand";
import type { PostOut } from "@/lib/api";

interface FeedState {
  buffer: PostOut[];
  paused: boolean;
  push: (p: PostOut) => void;
  clear: () => void;
  togglePaused: () => void;
}

export const useFeed = create<FeedState>((set) => ({
  buffer: [],
  paused: false,
  push: (p) =>
    set((s) =>
      s.paused ? s : { buffer: [p, ...s.buffer].slice(0, 500) }
    ),
  clear: () => set({ buffer: [] }),
  togglePaused: () => set((s) => ({ paused: !s.paused })),
}));
