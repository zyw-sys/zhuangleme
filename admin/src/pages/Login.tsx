import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, setToken } from "../lib";

export default function Login() {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api<{ token: string }>("/api/admin/login", {
        method: "POST",
        body: JSON.stringify({ password }),
      });
      setToken(res.token);
      nav("/plans");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="noise" />
      <div className="app-shell min-h-screen flex items-center justify-center">
        <form onSubmit={onSubmit} className="panel w-full max-w-md animate-pop">
          <div className="wiggle inline-block text-4xl mb-2">🛠️</div>
          <h1 className="brand text-3xl font-bold mb-1">装了吗后台</h1>
          <p className="text-[var(--muted)] mb-6">输入暗号，开始“装”管全场</p>
          <label className="block text-sm font-semibold mb-2">管理员密码</label>
          <input
            className="input mb-4"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="今天你装了吗？"
            autoFocus
          />
          {error && <div className="text-[var(--danger)] text-sm mb-3">{error}</div>}
          <button className="btn btn-primary w-full" disabled={loading || !password}>
            {loading ? "验证中…" : "开门！装！"}
          </button>
        </form>
      </div>
    </>
  );
}
