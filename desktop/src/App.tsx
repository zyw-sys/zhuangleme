import { FormEvent, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { MarkdownView } from "./MarkdownView";
import type { Plan, Platform, Software, Version } from "./vite-env";

type Step = "home" | "select" | "plan";

export default function App() {
  const [query, setQuery] = useState("");
  const [presets, setPresets] = useState<Software[]>([]);
  const [software, setSoftware] = useState<Software | null>(null);
  const [versions, setVersions] = useState<Version[]>([]);
  const [version, setVersion] = useState("");
  const [platform, setPlatform] = useState<Platform>("windows");
  const [plan, setPlan] = useState<Plan | null>(null);
  const [step, setStep] = useState<Step>("home");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [logs, setLogs] = useState<string[]>([]);
  const [installing, setInstalling] = useState(false);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackMsg, setFeedbackMsg] = useState("");
  const [elevate, setElevate] = useState(false);

  useEffect(() => {
    api<Software[]>("/api/software?preset_only=true")
      .then(setPresets)
      .catch((e) => setError(String(e.message || e)));
    (async () => {
      if (window.zhuangleme) {
        const p = await window.zhuangleme.getPlatform();
        setPlatform(p);
      } else {
        const s = navigator.platform.toLowerCase();
        if (s.includes("mac")) setPlatform("macos");
        else if (s.includes("linux")) setPlatform("linux");
        else setPlatform("windows");
      }
    })();
  }, []);

  useEffect(() => {
    if (!window.zhuangleme) return;
    return window.zhuangleme.onInstallLog((data) => {
      setLogs((prev) => [...prev, `[${data.type}] ${data.text}`]);
      if (data.type === "done") setInstalling(false);
    });
  }, []);

  const versionSource = useMemo(() => versions[0]?.source || "", [versions]);

  async function parseAndGo(q: string) {
    const text = q.trim();
    if (!text) return;
    setLoading(true);
    setError("");
    setPlan(null);
    try {
      const res = await api<{
        software: Software;
        versions: Version[];
        default_version: string | null;
        default_platform: Platform;
        message: string;
      }>("/api/parse", {
        method: "POST",
        body: JSON.stringify({ query: text }),
      });
      setSoftware(res.software);
      setVersions(res.versions);
      setVersion(res.default_version || res.versions[0]?.version || "latest");
      // 保留本机平台检测，不强制用服务端平台
      setStep("select");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function onSearch(e: FormEvent) {
    e.preventDefault();
    await parseAndGo(query);
  }

  async function refreshVersions(nextPlatform: Platform) {
    if (!software) return;
    setPlatform(nextPlatform);
    setLoading(true);
    try {
      const vers = await api<Version[]>(
        `/api/software/${software.id}/versions?platform=${nextPlatform}`
      );
      setVersions(vers);
      setVersion(vers[0]?.version || "latest");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function generatePlan(force = false) {
    if (!software || !version) return;
    setLoading(true);
    setError("");
    setLogs([]);
    try {
      const p = await api<Plan>("/api/plans/generate", {
        method: "POST",
        body: JSON.stringify({
          software_id: software.id,
          version,
          platform,
          force,
        }),
      });
      setPlan(p);
      setStep("plan");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function oneClickInstall() {
    if (!plan) return;
    if (plan.script_type === "link" || !plan.script_content) {
      const url = plan.official_link;
      if (url) {
        if (window.zhuangleme) await window.zhuangleme.openExternal(url);
        else window.open(url, "_blank");
      }
      return;
    }
    if (!window.zhuangleme) {
      setError("浏览器预览模式不能真正执行安装，请用 Electron 桌面端");
      return;
    }
    setInstalling(true);
    setLogs((prev) => [...prev, ">>> 开始一键安装…"]);
    const result = await window.zhuangleme.runInstall({
      script: plan.script_content,
      scriptType: plan.script_type,
      elevate,
    });
    if (!result.ok) {
      setLogs((prev) => [...prev, `>>> 失败：${result.error || result.code}`]);
      setInstalling(false);
    }
  }

  async function sendFeedback(rating: "valid" | "invalid") {
    if (!plan) return;
    try {
      await api(`/api/plans/${plan.id}/feedback`, {
        method: "POST",
        body: JSON.stringify({
          rating,
          comment: feedbackComment,
          platform,
        }),
      });
      setFeedbackMsg(rating === "valid" ? "感谢确认有效！又装成一个" : "收到，我们会去修理这个方案");
      setFeedbackComment("");
    } catch (e) {
      setFeedbackMsg(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <div className="h-full flex flex-col p-5 gap-4 overflow-hidden">
      <header className="flex items-end justify-between gap-4 pop">
        <div>
          <div className="brand text-4xl font-bold leading-none">
            装了吗 <span className="floaty inline-block">🔧</span>
          </div>
          <div className="mt-2 text-[var(--muted)] text-lg">今天你装了吗？</div>
        </div>
        <div className="chip" title="当前平台">
          平台：{platform}
        </div>
      </header>

      {step === "home" && (
        <main className="flex-1 grid md:grid-cols-[1.2fr_.8fr] gap-4 min-h-0 pop">
          <section className="panel p-6 flex flex-col justify-center">
            <h2 className="brand text-2xl mb-2">想装啥，直接说</h2>
            <p className="text-[var(--muted)] mb-5">例如「我想装 MySQL」或直接输入 Node.js</p>
            <form onSubmit={onSearch} className="flex gap-3">
              <input
                className="input"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="今天想装点什么？"
                autoFocus
              />
              <button className="btn btn-primary whitespace-nowrap" disabled={loading || !query.trim()}>
                {loading ? "识别中…" : "开装！"}
              </button>
            </form>
            {error && <div className="mt-4 text-[var(--coral)] text-sm">{error}</div>}
          </section>

          <section className="panel p-5 overflow-auto">
            <h3 className="brand text-xl mb-3">常见软件，点一下就行</h3>
            <div className="flex flex-wrap gap-2">
              {presets.map((s) => (
                <button
                  key={s.id}
                  className="chip"
                  onClick={() => {
                    setQuery(s.display_name);
                    parseAndGo(s.display_name);
                  }}
                >
                  {s.display_name}
                </button>
              ))}
            </div>
          </section>
        </main>
      )}

      {step === "select" && software && (
        <main className="flex-1 panel p-6 overflow-auto pop">
          <button className="btn btn-ghost mb-4" onClick={() => setStep("home")}>
            ← 回首页
          </button>
          <h2 className="brand text-3xl mb-1">{software.display_name}</h2>
          <p className="text-[var(--muted)] mb-5">
            选好版本和平台，AI 给你一份靠谱安装方案
            {versionSource ? `（版本来源：${versionSource}）` : ""}
          </p>

          <div className="grid md:grid-cols-2 gap-4 mb-6">
            <label className="block">
              <div className="font-semibold mb-2">版本</div>
              <select className="select" value={version} onChange={(e) => setVersion(e.target.value)}>
                {versions.map((v) => (
                  <option key={v.version} value={v.version}>
                    {v.version}
                    {v.is_latest ? "（最新稳定）" : ""}
                  </option>
                ))}
              </select>
            </label>
            <div>
              <div className="font-semibold mb-2">平台</div>
              <div className="flex flex-wrap gap-2">
                {(["windows", "macos", "linux"] as Platform[]).map((p) => (
                  <button
                    key={p}
                    className={`chip ${platform === p ? "active" : ""}`}
                    onClick={() => refreshVersions(p)}
                    type="button"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {error && <div className="mb-4 text-[var(--coral)] text-sm">{error}</div>}
          <button className="btn btn-primary" disabled={loading} onClick={() => generatePlan(false)}>
            {loading ? "生成中，别慌…" : "生成安装方案"}
          </button>
        </main>
      )}

      {step === "plan" && plan && (
        <main className="flex-1 grid lg:grid-cols-[1fr_320px] gap-4 min-h-0 pop">
          <section className="panel p-5 overflow-auto">
            <div className="flex flex-wrap items-center gap-2 mb-4">
              <button className="btn btn-ghost" onClick={() => setStep("select")}>
                ← 重选
              </button>
              <span className="chip">
                {plan.display_name} · {plan.version} · {plan.platform}
              </span>
            </div>
            <MarkdownView content={plan.markdown} />
          </section>

          <aside className="panel p-4 overflow-auto flex flex-col gap-3">
            <h3 className="brand text-xl">动手装</h3>
            {plan.script_type === "link" || !plan.script_content ? (
              <button className="btn btn-sky" onClick={oneClickInstall}>
                打开官方下载页
              </button>
            ) : (
              <>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={elevate} onChange={(e) => setElevate(e.target.checked)} />
                  需要管理员/sudo 权限
                </label>
                <button className="btn btn-primary" disabled={installing} onClick={oneClickInstall}>
                  {installing ? "安装执行中…" : "一键安装"}
                </button>
                <button
                  className="btn btn-ghost"
                  onClick={async () => {
                    await navigator.clipboard.writeText(plan.script_content);
                    setFeedbackMsg("脚本已复制到剪贴板");
                  }}
                >
                  复制脚本
                </button>
              </>
            )}

            <div className="log-box min-h-[120px]">{logs.length ? logs.join("") : "执行日志会显示在这里…"}</div>

            <div className="border-t-2 border-[var(--line)] pt-3 mt-1">
              <div className="font-semibold mb-2">这个方案靠谱吗？</div>
              <textarea
                className="input mb-2"
                rows={3}
                placeholder="有坑可以说两句…"
                value={feedbackComment}
                onChange={(e) => setFeedbackComment(e.target.value)}
              />
              <div className="flex gap-2">
                <button className="btn btn-mint" onClick={() => sendFeedback("valid")}>
                  有效
                </button>
                <button className="btn btn-ghost" onClick={() => sendFeedback("invalid")}>
                  无效
                </button>
              </div>
              {feedbackMsg && <div className="text-sm mt-2 text-[var(--muted)]">{feedbackMsg}</div>}
            </div>

            <button className="btn btn-ghost" disabled={loading} onClick={() => generatePlan(true)}>
              强制重新生成
            </button>
            {error && <div className="text-[var(--coral)] text-sm">{error}</div>}
          </aside>
        </main>
      )}
    </div>
  );
}
