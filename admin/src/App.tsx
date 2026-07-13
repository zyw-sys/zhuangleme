import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { getToken, clearToken } from "./lib";
import Login from "./pages/Login";
import Plans from "./pages/Plans";
import Feedbacks from "./pages/Feedbacks";
import Stats from "./pages/Stats";

function Shell({ children }: { children: React.ReactNode }) {
  const nav = useNavigate();
  return (
    <>
      <div className="noise" />
      <div className="app-shell">
        <header className="flex flex-wrap items-center justify-between gap-4 mb-6 animate-pop">
          <div>
            <div className="brand text-3xl font-bold tracking-tight">
              装了吗 <span className="text-[var(--coral)]">·</span> 后台
            </div>
            <div className="text-[var(--muted)] mt-1">今天你装了吗？管理员版，专治方案混乱</div>
          </div>
          <nav className="flex flex-wrap gap-2">
            <button className="btn btn-ghost" onClick={() => nav("/plans")}>方案</button>
            <button className="btn btn-ghost" onClick={() => nav("/feedbacks")}>反馈</button>
            <button className="btn btn-ghost" onClick={() => nav("/stats")}>统计</button>
            <button
              className="btn btn-danger"
              onClick={() => {
                clearToken();
                nav("/login");
              }}
            >
              退出
            </button>
          </nav>
        </header>
        {children}
      </div>
    </>
  );
}

function Private({ children }: { children: React.ReactNode }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return <Shell>{children}</Shell>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Navigate to="/plans" replace />} />
      <Route path="/plans" element={<Private><Plans /></Private>} />
      <Route path="/feedbacks" element={<Private><Feedbacks /></Private>} />
      <Route path="/stats" element={<Private><Stats /></Private>} />
    </Routes>
  );
}
