import { useEffect, useState } from "react";
import { api, Stat } from "../lib";

export default function Stats() {
  const [rows, setRows] = useState<Stat[]>([]);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api<Stat[]>("/api/admin/stats")
      .then(setRows)
      .catch((e) => setMsg(String(e)));
  }, []);

  const max = Math.max(1, ...rows.map((r) => r.count));

  return (
    <section className="panel animate-pop">
      <h2 className="brand text-xl font-semibold mb-1">选择次数统计</h2>
      <p className="text-[var(--muted)] mb-4">谁最想被装？榜单见分晓</p>
      {msg && <div className="text-sm text-[var(--danger)] mb-3">{msg}</div>}
      <div className="space-y-3">
        {rows.map((r) => (
          <div key={`${r.software_name}-${r.version}-${r.platform}`}>
            <div className="flex justify-between text-sm mb-1">
              <span className="font-semibold">
                {r.software_name} <span className="text-[var(--muted)] font-normal">{r.version} · {r.platform}</span>
              </span>
              <span className="badge">{r.count}</span>
            </div>
            <div className="h-3 rounded-full border-2 border-[var(--ink)] bg-white overflow-hidden">
              <div
                className="h-full bg-[var(--coral)]"
                style={{ width: `${(r.count / max) * 100}%` }}
              />
            </div>
          </div>
        ))}
        {!rows.length && <div className="text-[var(--muted)]">还没有统计数据</div>}
      </div>
    </section>
  );
}
