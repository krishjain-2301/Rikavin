import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "./api";
import type { Health, PredictResponse, Technique } from "./types";
import { HEADLINE, DATASET } from "./results";
import { Icon, Reveal, SectionHeader, Spinner, StatBig } from "./components/ui";
import Marquee from "./components/Marquee";
import KillChain from "./components/KillChain";
import AnnotatedReport from "./components/AnnotatedReport";
import TechniqueList from "./components/TechniqueList";
import TacticMatrix from "./components/TacticMatrix";
import Timeline from "./components/Timeline";
import TechniqueDrawer from "./components/TechniqueDrawer";
import Performance from "./components/Performance";
import Methodology from "./components/Methodology";

const SAMPLES: Record<string, string> = {
  "Intrusion": `The threat actor sent a spearphishing email with a malicious ISO attachment to employees.
Once mounted, the ISO lured the user into running a shortcut that executed a DLL loader via rundll32.exe.
The loader used PowerShell to download a Cobalt Strike beacon and injected it into explorer.exe.
The malware established persistence by creating a scheduled task on the host.
It then dumped credentials from LSASS memory using Mimikatz and moved laterally over RDP.
Finally, the operators disabled Windows Defender and exfiltrated collected data over HTTPS to their C2 server.`,
  "Ransomware": `The affiliate gained initial access by exploiting a public-facing VPN appliance.
They used valid accounts to log in over RDP and ran net group commands to enumerate domain admins.
Before encryption, the actors deleted volume shadow copies with vssadmin and stopped backup services.
The ransomware encrypted files across network shares and dropped a ransom note on each host.`,
  "Phishing": `Victims received an email impersonating the IT help desk with a link to a fake login portal.
The credential-harvesting page captured usernames and passwords and forwarded them to the attacker.
Using the stolen credentials, the adversary logged into the webmail service and created an inbox forwarding rule.`,
  "Silent Harvest": `A sophisticated threat actor tracked as APT-SILENT-42 targets financial institutions through spear-phishing campaigns, distributing malicious Microsoft Office documents disguised as financial statements.
When victims enable macros, the document executes a PowerShell command that downloads a secondary payload from an attacker-controlled server.
After execution, the malware runs PowerShell commands to retrieve additional payloads.
It creates a scheduled task named WindowsSecurityUpdate to maintain persistence.
It establishes a registry Run key to execute the malware after system reboot.
It performs system reconnaissance using commands such as whoami, ipconfig, systeminfo, and net user.
The attacker obtains credentials stored in browsers and accesses LSASS memory to retrieve authentication material.
The threat actor reuses compromised credentials to move laterally across the network, leveraging remote execution and Windows administrative utilities.
The malware uses PowerShell obfuscation, modifies execution policies, and attempts to disable endpoint security monitoring.
It deletes selected execution logs to reduce forensic visibility.
The attackers search for files containing keywords such as customer_records, transaction_history, and financial_reports.
Collected information is compressed into encrypted archives and transmitted to the command-and-control infrastructure over HTTPS.`,
};
const SAMPLE = SAMPLES["Intrusion"];

type Tab = "report" | "techniques" | "timeline" | "matrix";
const TABS: [Tab, string][] = [
  ["report", "Annotated"],
  ["techniques", "Techniques"],
  ["timeline", "Kill chain"],
  ["matrix", "Matrix"],
];

const NAV: [string, string][] = [
  ["#analyze", "Analyze"],
  ["#results", "Results"],
  ["#performance", "Performance"],
  ["#methodology", "Method"],
  ["#about", "About"],
];

export default function App() {
  const [text, setText] = useState(SAMPLE);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("report");
  const [health, setHealth] = useState<Health | null>(null);
  const [active, setActive] = useState<Technique | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ status: "offline" }));
  }, []);

  async function analyze() {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.predict(text);
      setResult(res);
      setTab("report");
      setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
    } catch {
      setError("Could not reach the model API. Start the backend:  python scripts/serve_api.py  — then retry.");
    } finally {
      setLoading(false);
    }
  }

  async function downloadNavigator() {
    try {
      triggerDownload(await api.navigatorLayer(text), "attack_navigator_layer.json");
    } catch {
      setError("Navigator export failed — is the backend running?");
    }
  }

  function downloadCSV() {
    if (!result) return;
    const rows = [["technique_id", "name", "tactics", "confidence", "threshold"]].concat(
      result.techniques.map((t) => [
        t.id,
        `"${t.name.replace(/"/g, "'")}"`,
        `"${(t.tactics ?? []).join(" ")}"`,
        t.score.toFixed(4),
        (t.threshold ?? 0).toFixed(4),
      ])
    );
    triggerDownload(
      new Blob([rows.map((r) => r.join(",")).join("\n")], { type: "text/csv" }),
      "techniques.csv"
    );
  }

  function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) f.text().then(setText);
  }

  const stats = useMemo(() => {
    if (!result) return null;
    const tagged = result.sentences.filter((s) => s.techniques.some((t) => t.hit)).length;
    return {
      sentences: result.n_sentences,
      tagged,
      techniques: result.techniques.length,
      tactics: result.tactics.filter((t) => t.techniques.length > 0).length,
    };
  }, [result]);

  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const online = health?.status === "ok";

  return (
    <div className="min-h-screen">
      {/* ---------------- nav ---------------- */}
      <header className="sticky top-0 z-30 border-b border-white/[0.06] bg-ink-950/70 backdrop-blur-xl">
        <div className="mx-auto flex max-w-5xl items-center gap-4 px-5 py-4">
          <a href="#top" className="flex items-center gap-2.5">
            <span className="text-paper">
              <Icon.Mark />
            </span>
            <span className="font-mono text-[11px] uppercase tracking-label text-mute">ATT&amp;CK Tagger</span>
          </a>
          <nav className="mx-auto hidden items-center gap-6 lg:flex">
            {NAV.map(([href, label]) => (
              <a
                key={href}
                href={href}
                className="font-mono text-[11px] uppercase tracking-label text-faint transition-colors hover:text-paper"
              >
                {label}
              </a>
            ))}
          </nav>
          <span
            className="ml-auto flex items-center gap-2 rounded-full border border-white/10 px-3 py-1 font-mono text-[10.5px] text-mute"
            title={health?.detail ?? ""}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${online ? "bg-emerald-400" : "bg-white/30"}`} />
            {online ? `MODEL ONLINE · ${health?.techniques} TECH · ${(health?.device ?? "").toString().toUpperCase()}` : "MODEL OFFLINE"}
          </span>
        </div>
      </header>

      <main id="top" className="mx-auto max-w-5xl px-5">
        {/* ---------------- hero ---------------- */}
        <section className="pb-10 pt-16 sm:pt-24">
          <Reveal>
            <span className="label-strong">Rikavin <span className="text-faint">/</span> Topic 20</span>
          </Reveal>
          <Reveal delay={0.08}>
            <h1 className="display mt-5 text-[13vw] leading-[0.9] sm:text-7xl md:text-[5.5rem]">
              Read the report.
              <br />
              <span className="ghost-text">See the technique.</span>
            </h1>
          </Reveal>
          <Reveal delay={0.16}>
            <p className="mt-7 max-w-xl text-[15px] leading-relaxed text-mute">
              A fine-tuned <span className="text-paper/90">SecBERT</span> model that maps each sentence of a
              threat report to the MITRE ATT&amp;CK techniques it describes — multi-label, with per-class
              decision thresholds. Runs locally on your GPU.
            </p>
          </Reveal>
          <Reveal delay={0.24}>
            <div className="mt-9 flex flex-wrap gap-x-10 gap-y-5 border-t border-white/[0.06] pt-6">
              <HeroStat value={HEADLINE.micro.toFixed(3)} label="micro-F1" />
              <HeroStat value={HEADLINE.macro.toFixed(3)} label="macro-F1" />
              <HeroStat value={`${DATASET.techniques}`} label="techniques" />
              <HeroStat value={`${(DATASET.sentences / 1000).toFixed(1)}k`} label="sentences" />
              <HeroStat value={`+${HEADLINE.deltaMicro}`} label="vs best baseline" accent />
            </div>
          </Reveal>
          <Reveal delay={0.3}>
            <div className="mt-8 flex flex-wrap gap-3">
              <a href="#analyze" className="pill-solid">
                Analyse a report <Icon.Arrow />
              </a>
              <a href="#performance" className="pill-ghost">
                See the results
              </a>
            </div>
          </Reveal>
        </section>
      </main>

      <Reveal delay={0.1}>
        <Marquee />
      </Reveal>

      <main className="mx-auto max-w-5xl px-5">
        {/* ---------------- input ---------------- */}
        <section id="analyze" className="scroll-mt-24 py-16">
          <SectionHeader index="01" label="Analyze" title="Paste a threat report" />
          <Reveal>
            <div className="panel p-5">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="label mr-1">Examples</span>
                  {Object.keys(SAMPLES).map((k) => (
                    <button key={k} className="pill-xs" onClick={() => setText(SAMPLES[k])}>
                      {k}
                    </button>
                  ))}
                </div>
                <div className="flex gap-2">
                  <label className="pill-xs cursor-pointer">
                    <Icon.Upload /> Upload
                    <input type="file" accept=".txt,.md,text/plain" className="hidden" onChange={onFile} />
                  </label>
                  <button className="pill-xs" onClick={() => setText("")}>
                    Clear
                  </button>
                </div>
              </div>
              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste a CTI report or a few sentences describing adversary behaviour…"
                className="h-60 w-full resize-y rounded-xl border border-white/[0.07] bg-ink-950/60 p-4 font-mono text-[13px] leading-relaxed text-paper/90 outline-none transition-colors placeholder:text-faint focus:border-white/25"
              />
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <button className="pill-solid" onClick={analyze} disabled={loading || !text.trim()}>
                  {loading ? <Spinner /> : null}
                  {loading ? "Analysing…" : "Analyse report"}
                  {!loading && <Icon.Arrow />}
                </button>
                <span className="font-mono text-[11px] text-faint">{words ? `${words} words` : "empty"}</span>
                <span className="ml-auto font-mono text-[11px] text-faint">runs locally · SecBERT · fp16</span>
              </div>
            </div>
          </Reveal>

          {error && (
            <div className="panel mt-3 border-heat-high/30 bg-heat-high/[0.06] p-3 font-mono text-[12px] text-heat-low">
              {error}
            </div>
          )}
        </section>

        {/* ---------------- results ---------------- */}
        <section id="results" ref={resultsRef} className="scroll-mt-20 pb-6">
          {loading && !result && <ResultsSkeleton />}

          {!result && !loading && (
            <div className="panel flex flex-col items-center gap-3 p-14 text-center">
              <span className="text-faint">
                <Icon.Mark />
              </span>
              <p className="max-w-sm text-sm text-mute">
                Results appear here — a sentence-by-sentence breakdown, the ranked techniques, the kill-chain
                story, and the ATT&amp;CK matrix.
              </p>
            </div>
          )}

          {result && (
            <>
              <SectionHeader
                index="02"
                label="Results"
                aside={
                  <div className="flex gap-2">
                    <button className="pill-xs" onClick={downloadNavigator}>
                      <Icon.Download /> Navigator
                    </button>
                    <button className="pill-xs" onClick={downloadCSV}>
                      <Icon.Download /> CSV
                    </button>
                  </div>
                }
              />

              {stats && (
                <Reveal>
                  <div className="panel p-6">
                    <div className="grid grid-cols-2 gap-6 sm:grid-cols-4">
                      <StatBig value={stats.sentences} label="Sentences" />
                      <StatBig value={stats.tagged} label="Tagged" />
                      <StatBig value={stats.techniques} label="Techniques" />
                      <StatBig value={stats.tactics} label="Tactics" />
                    </div>
                    <div className="hairline my-6" />
                    <KillChain tactics={result.tactics} />
                  </div>
                </Reveal>
              )}

              {/* view switcher */}
              <div className="mt-8 flex flex-wrap gap-1 border-b border-white/[0.08]">
                {TABS.map(([key, label]) => (
                  <button
                    key={key}
                    onClick={() => setTab(key)}
                    className={`relative px-4 py-3 font-mono text-[11px] uppercase tracking-label transition-colors ${
                      tab === key ? "text-paper" : "text-faint hover:text-mute"
                    }`}
                  >
                    {label}
                    {tab === key && (
                      <motion.span
                        layoutId="tab-underline"
                        className="absolute inset-x-0 -bottom-px h-px bg-paper"
                        transition={{ type: "spring", stiffness: 500, damping: 40 }}
                      />
                    )}
                  </button>
                ))}
              </div>

              <div className="mt-6">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={tab}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.25 }}
                  >
                    {tab === "report" && <AnnotatedReport sentences={result.sentences} onOpen={setActive} />}
                    {tab === "techniques" && <TechniqueList techniques={result.techniques} onOpen={setActive} />}
                    {tab === "timeline" && <Timeline tactics={result.tactics} onOpen={setActive} />}
                    {tab === "matrix" && <TacticMatrix tactics={result.tactics} onOpen={setActive} />}
                  </motion.div>
                </AnimatePresence>
              </div>
            </>
          )}
        </section>

        {/* ---------------- performance ---------------- */}
        <Performance />

        {/* ---------------- methodology + dataset ---------------- */}
        <Methodology />

        {/* ---------------- about ---------------- */}
        <section id="about" className="scroll-mt-24 border-t border-white/[0.06] py-16">
          <SectionHeader index="06" label="About" title="Why it holds up" />
          <div className="grid gap-5 sm:grid-cols-3">
            {[
              ["One shared harness", "Every method — keyword, TF-IDF, SBERT, SecBERT — is scored through the same grouped 5-fold CV harness, so comparisons are fair by construction."],
              ["Per-class thresholds", "Each technique gets its own tuned decision threshold, so rare behaviours aren't drowned out by a single global cut-off — cutting F1 = 0 techniques from 8 to 1."],
              ["Red-teamed", "Robustness is verified against a deterministic obfuscator and two independent LLM paraphrasers, all frozen on disk for exact reproduction."],
            ].map(([t, d], i) => (
              <Reveal key={t} delay={i * 0.06}>
                <div className="panel panel-hover h-full p-5">
                  <div className="font-mono text-[11px] text-[#e07b4a]">0{i + 1}</div>
                  <h3 className="mt-3 text-base font-semibold tracking-tightish text-paper">{t}</h3>
                  <p className="mt-2 text-[13px] leading-relaxed text-mute">{d}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-white/[0.06] py-10">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-3 px-5 font-mono text-[11px] text-faint sm:flex-row">
          <span>© 2026 · Rikavin / Topic 20</span>
          <span className="text-center">Fine-tuned SecBERT · multi-label · per-class thresholds · local FastAPI</span>
        </div>
      </footer>

      <TechniqueDrawer technique={active} onClose={() => setActive(null)} />
    </div>
  );
}

function HeroStat({ value, label, accent }: { value: string; label: string; accent?: boolean }) {
  return (
    <div>
      <div
        className="display text-2xl tabular-nums sm:text-3xl"
        style={accent ? { color: "#e07b4a" } : undefined}
      >
        {value}
      </div>
      <div className="label mt-1.5">{label}</div>
    </div>
  );
}

function ResultsSkeleton() {
  return (
    <div className="space-y-4">
      <div className="panel p-6">
        <div className="grid grid-cols-2 gap-6 sm:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i}>
              <div className="skeleton h-10 w-16" />
              <div className="skeleton mt-2 h-3 w-20" />
            </div>
          ))}
        </div>
      </div>
      {[0, 1, 2].map((i) => (
        <div key={i} className="panel p-4">
          <div className="skeleton h-4 w-3/4" />
          <div className="skeleton mt-3 h-6 w-40 rounded-full" />
        </div>
      ))}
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
