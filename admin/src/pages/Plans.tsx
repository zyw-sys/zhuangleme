import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { api, Plan } from "../lib";

export default function Plans() {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [active, setActive] = useState<Plan | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    const data = await api<Plan[]>("/api/plans");
    setPlans(data);
    if (active) {
      const fresh = data.find((p) => p.id === active.id) || null;
      setActive(fresh);
      if (fresh) setDraft(fresh.markdown);
    }
  }

  useEffect(() => {
    load().catch((e) => setMsg(String(e)));
  }, []);

  async function save() {
    if (!active) return;
    setBusy(true);
    try {
      await api(`/api/admin/plans/${active.id}`, {
        method: "PUT",
        body: JSON.stringify({ markdown: draft }),
      });
      setEditing(false);
      setMsg("已保存，方案更靠谱了一丢丢");
      await load();
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    if (!confirm("确定删除这个方案？删了就真的“没装”了")) return;
    setBusy(true);
    try {
      await api(`/api/admin/plans/${id}`, { method: "DELETE" });
      setActive(null);
      setMsg("已删除");
      await load();
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function regen(id: number) {
    setBusy(true);
    setMsg("AI 正在重新“装”方案…");
    try {
      const p = await api<Plan>(`/api/admin/plans/${id}/regenerate`, { method: "POST" });
      setActive(p);
      setDraft(p.markdown);
      setMsg("重新生成完成");
      await load();
    } catch (e) {
      setMsg(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid lg:grid-cols-[360px_1fr] gap-4 animate-pop">
      <section className="panel">
        <div className="flex items-center justify-between mb-3">
          <h2 className="brand text-xl font-semibold">已生成方案</h2>
          <span className="badge">{plans.length} 个</span>
        </div>
        {msg && <div className="text-sm mb-3 text-[var(--muted)]">{msg}</div>}
        <div className="space-y-2 max-h-[70vh] overflow-auto">
          {plans.map((p) => (
            <button
              key={p.id}
              className={`w-full text-left rounded-xl border-2 border-[var(--ink)] p-3 transition ${
                active?.id === p.id ? "bg-[var(--sun)]" : "bg-white hover:bg-[#fff3e0]"
              }`}
              onClick={() => {
                setActive(p);
                setDraft(p.markdown);
                setEditing(false);
              }}
            >
              <div className="font-semibold">{p.display_name || p.software_name}</div>
              <div className="text-sm text-[var(--muted)]">
                {p.version} · {p.platform} · 选了 {p.select_count} 次
              </div>
              <div className="text-xs mt-1">
                ✅ {p.valid_count} / ❌ {p.invalid_count}
              </div>
            </button>
          ))}
          {!plans.length && <div className="text-[var(--muted)]">还没有方案，去桌面端先装一个吧</div>}
        </div>
      </section>

      <section className="panel min-h-[70vh]">
        {!active ? (
          <div className="text-[var(--muted)] h-full flex items-center justify-center">选左边一个方案看看</div>
        ) : (
          <>
            <div className="flex flex-wrap gap-2 mb-4">
              <button className="btn btn-ghost" onClick={() => setEditing((v) => !v)} disabled={busy}>
                {editing ? "取消编辑" : "编辑 Markdown"}
              </button>
              {editing && (
                <button className="btn btn-mint" onClick={save} disabled={busy}>
                  保存
                </button>
              )}
              <button className="btn btn-primary" onClick={() => regen(active.id)} disabled={busy}>
                AI 重新生成
              </button>
              <button className="btn btn-danger" onClick={() => remove(active.id)} disabled={busy}>
                删除
              </button>
            </div>
            {editing ? (
              <textarea
                className="input min-h-[60vh] font-mono text-sm"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
              />
            ) : (
              <article className="md-body prose max-w-none">
                <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>
                  {active.markdown}
                </ReactMarkdown>
              </article>
            )}
          </>
        )}
      </section>
    </div>
  );
}
