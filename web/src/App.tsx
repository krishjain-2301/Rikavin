import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { Health, PredictResponse } from "./types";
import { Icon, Spinner, Stat } from "./components/ui";
import AnnotatedReport from "./components/AnnotatedReport";
import TechniqueList from "./components/TechniqueList";
import TacticMatrix from "./components/TacticMatrix";

const SAMPLE = `The threat actor sent a spearphishing email with a malicious ISO attachment to employees.
Once mounted, the ISO lured the user into running a shortcut that executed a DLL loader via rundll32.exe.
The loader used PowerShell to download a Cobalt Strike beacon and injected it into explorer.exe.
The malware established persistence by creating a scheduled task on the host.
It then dumped credentials from LSASS memory using Mimikatz and moved laterally over RDP.
Finally, the operators disabled Windows Defender and exfiltrated collected data over HTTPS to their C2 server.`;

type Tab = "report" | "techniques" | "matrix";

export default function App() {
  const [text, setText] = useState(SAMPLE);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("report");
  const [health, setHealth] = useState<Health | null>(null);
  const [light, setLight] = useState(false);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ status: "offline" }));
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("light", light);
    document.documentElement.classList.toggle("dark", !light);
  }, [light]);

  async function analyze() {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.predict(text);
      setResult(res);
      setTab("report");
    } catch (e) {
      setError(
        "Could not reach the model API. Start the backend:  python scripts/serve_api.py  (then retry)."
      );
    } finally {
      setLoading(false);
    }
  }

  async function downloadNavigator() {
    try {
      const blob = await api.navigatorLayer(text);
      triggerDownload(blob, "attack_navigator_layer.json");
    } catch {
      setError("Navigator export failed — is the backend running?");
    }
  }

  function downloadCSV() {
    if (!result) return;
    const rows = [["technique_id", "name", "confidence"]].concat(
      result.techniques.map((t) => [t.id, `"${t.name.replace(/"/g, "'")}"`, t.score.toFixed(4)])
    );
    triggerDownload(new Blob([rows.map((r) => r.join(",")).join("\n")], { type: "text/csv" }), "techniques.csv");
  }

  function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    f.text().then(setText);
  }

  const stats = useMemo(() => {
    if (!result) return null;
    const hits = result.sentences.filter((s) => s.techniques.some((t) => t.hit)).length;
    return { sentences: result.n_sentences, tagged: hits, techniques: result.techniques.length, tactics: result.tactics.length };
  }, [result]);

  const online = health?.status === "ok";

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-20 border-b border-white/5 bg-ink-950/70 backdrop-blur">
        <div className="mx-auto max-w-6xl px-5 py-3.5 flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand-400 to-brand-600 text-ink-950 shadow-glow">
            <Icon.Shield />
          </div>
          <div className="mr-auto">
            <h1 className="text-lg font-extrabold tracking-tight leading-none">
              ATT&amp;CK&nbsp;Tagger
            </h1>
            <p className="text-[11px] text-slate-400 mt-0.5">
              SecBERT threat-report → MITRE ATT&amp;CK techniques · Rikavin / Topic&nbsp;20
            </p>
          </div>
          <span
            className={`chip ${online ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300"}`}
            title={health?.detail ?? ""}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${online ? "bg-emerald-400" : "bg-rose-400"}`} />
            {online ? `model online · ${health?.techniques} techniques · ${health?.device}` : "model offline"}
          </span>
          <button className="btn-ghost !px-2.5" onClick={() => setLight((v) => !v)} aria-label="toggle theme">
            {light ? <Icon.Moon /> : <Icon.Sun />}
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl px-5 py-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
        {/* input */}
        <section className="space-y-3">
          <div className="card p-4">
            <div className="flex items-center justify-between mb-2">
              <label className="text-sm font-semibold text-slate-300">Threat report</label>
              <div className="flex gap-2">
                <button className="btn-ghost !py-1 !px-2 text-xs" onClick={() => setText(SAMPLE)}>
                  Sample
                </button>
                <label className="btn-ghost !py-1 !px-2 text-xs cursor-pointer">
                  Upload .txt
                  <input type="file" accept=".txt,.md,text/plain" className="hidden" onChange={onFile} />
                </label>
                <button className="btn-ghost !py-1 !px-2 text-xs" onClick={() => setText("")}>
                  Clear
                </button>
              </div>
            </div>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste a CTI report or a few sentences describing adversary behaviour…"
              className="h-72 w-full resize-y rounded-xl bg-ink-950/60 border border-white/10 p-3 text-sm leading-relaxed font-mono text-slate-200 outline-none focus:border-brand-500/50"
            />
            <div className="mt-3 flex items-center gap-2">
              <button className="btn-primary flex-1" onClick={analyze} disabled={loading || !text.trim()}>
                {loading ? <Spinner /> : <Icon.Bolt />}
                {loading ? "Analysing…" : "Analyse report"}
              </button>
            </div>
            <p className="mt-2 text-[11px] text-slate-500">
              {text.trim() ? `${text.trim().split(/\s+/).length} words` : "empty"} · runs locally on your GPU
            </p>
          </div>

          {error && (
            <div className="card border-rose-500/30 bg-rose-500/5 p-3 text-xs text-rose-200">{error}</div>
          )}

          {stats && (
            <div className="flex flex-wrap gap-3">
              <Stat label="Sentences" value={stats.sentences} />
              <Stat label="Tagged" value={stats.tagged} accent="#38bdf8" />
              <Stat label="Techniques" value={stats.techniques} accent="#fb7185" />
              <Stat label="Tactics" value={stats.tactics} accent="#a78bfa" />
            </div>
          )}

          {result && (
            <div className="flex gap-2">
              <button className="btn-ghost flex-1 text-xs" onClick={downloadNavigator}>
                <Icon.Download /> Navigator layer
              </button>
              <button className="btn-ghost flex-1 text-xs" onClick={downloadCSV}>
                <Icon.Download /> CSV
              </button>
            </div>
          )}
        </section>

        {/* results */}
        <section className="space-y-4">
          {!result && !loading && (
            <div className="card p-10 text-center text-slate-400">
              <div className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-white/5">
                <Icon.Shield />
              </div>
              <p className="text-sm">
                Paste a threat report and hit <span className="text-brand-400 font-semibold">Analyse</span> to map
                its sentences to MITRE ATT&amp;CK techniques.
              </p>
            </div>
          )}

          {loading && (
            <div className="space-y-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="card p-4">
                  <div className="skeleton h-4 w-3/4 rounded mb-3" />
                  <div className="skeleton h-6 w-40 rounded-full" />
                </div>
              ))}
            </div>
          )}

          {result && !loading && (
            <>
              <div className="flex gap-1 rounded-xl bg-ink-900/60 p-1 border border-white/5 w-fit">
                {([
                  ["report", "Annotated report"],
                  ["techniques", "Techniques"],
                  ["matrix", "ATT&CK matrix"],
                ] as [Tab, string][]).map(([key, label]) => (
                  <button
                    key={key}
                    onClick={() => setTab(key)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      tab === key ? "bg-brand-500 text-ink-950" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              {tab === "report" && <AnnotatedReport sentences={result.sentences} />}
              {tab === "techniques" && <TechniqueList techniques={result.techniques} />}
              {tab === "matrix" && <TacticMatrix tactics={result.tactics} />}
            </>
          )}
        </section>
      </main>

      <footer className="mt-auto border-t border-white/5 py-4 text-center text-[11px] text-slate-500">
        Fine-tuned SecBERT · multi-label · per-class thresholds · model runs locally via FastAPI.
      </footer>
    </div>
  );
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
