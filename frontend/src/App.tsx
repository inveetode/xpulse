import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "@/components/Layout";
import { useAuth } from "@/stores/auth";

import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import MyFeed from "@/pages/MyFeed";
import Search from "@/pages/Search";
import LiveFeed from "@/pages/LiveFeed";
import Analytics from "@/pages/Analytics";
import SavedPosts from "@/pages/SavedPosts";
import Presets from "@/pages/Presets";
import Accounts from "@/pages/Accounts";
import ProxyManager from "@/pages/ProxyManager";
import Settings from "@/pages/Settings";
import Logs from "@/pages/Logs";

function Protected({ children }: { children: JSX.Element }) {
  const token = useAuth((s) => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><Layout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="search" element={<Search />} />
        <Route path="live" element={<LiveFeed />} />
        <Route path="my-feed" element={<MyFeed />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="saved" element={<SavedPosts />} />
        <Route path="presets" element={<Presets />} />
        <Route path="accounts" element={<Accounts />} />
        <Route path="proxies" element={<ProxyManager />} />
        <Route path="settings" element={<Settings />} />
        <Route path="logs" element={<Logs />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
