import { useEffect, useState } from "react";
import { api, Feedback } from "../lib";

export default function Feedbacks() {
  const [rows, setRows] = useState<Feedback[]>([]);
  const [msg, setMsg] = useState("");

  async function load() {
    const data = await api<Feedback[]>("/api/admin/feedbacks");
    setRows(data);
  }

  useEffect(() => {
    load().catch((e) => setMsg(String(e)));
  }, []);

  async function markHandled(id: number) {
    await api(`/api/admin/feedbacks/${id}/handled`, { method: "PATCH" });
    setMsg("已标记处理");
    await load();
  }

  return (
    <section className="panel animate-pop">
      <div className="flex items-center justify-between mb-4">
        <h2 className="brand text-xl font-semibold">用户反馈</h2>
        <span className="badge">{rows.filter((r) => !r.handled).length} 待处理</span>
      </div>
      {msg && <div className="text-sm text-[var(--muted)] mb-3">{msg}</div>}
      <table className="table">
        <thead>
          <tr>
            <th>软件</th>
            <th>评价</th>
            <th>内容</th>
            <th>状态</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>
                <div className="font-semibold">{r.software_name}</div>
                <div className="text-xs text-[var(--muted)]">
                  {r.version} · {r.plan_platform}
                </div>
              </td>
              <td>{r.rating === "valid" ? "✅ 有效" : "❌ 无效"}</td>
              <td className="max-w-md">{r.comment || <span className="text-[var(--muted)]">（无文字）</span>}</td>
              <td>{r.handled ? "已处理" : "待处理"}</td>
              <td>
                {!r.handled && (
                  <button className="btn btn-mint" onClick={() => markHandled(r.id)}>
                    标记已处理
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <div className="text-[var(--muted)] mt-4">暂时没人吐槽，好安静…</div>}
    </section>
  );
}
