import { useEffect, useState } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { CommandPalette } from "./CommandPalette";
import { feedSocket } from "@/lib/ws";
import { useFeed } from "@/stores/feed";
import { useAuth } from "@/stores/auth";
import { toast } from "sonner";

export function Layout() {
  const [paletteOpen, setPaletteOpen] = useState(false);
  const navigate = useNavigate();
  const token = useAuth((s) => s.token);
  const pushPost = useFeed((s) => s.push);

  useEffect(() => {
    if (!token) {
      navigate("/login");
      return;
    }
    feedSocket.connect();
    const off = feedSocket.on((m) => {
      if (m.type === "post") pushPost(m.data);
      if (m.type === "match") toast.success(`Match: ${m.data?.preset ?? "preset"}`);
      if (m.type === "task" && m.data?.status === "failed")
        toast.error(`Task #${m.data.id} failed`);
    });
    return () => { off(); };
  }, [token, navigate, pushPost]);

  return (
    <div className="flex h-screen overflow-hidden grid-bg">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <TopBar onCommand={() => setPaletteOpen(true)} />
        <main className="flex-1 overflow-y-auto scrollbar-thin">
          <div className="container mx-auto py-6 px-4 lg:px-8">
            <Outlet />
          </div>
        </main>
      </div>
      <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} />
    </div>
  );
}
