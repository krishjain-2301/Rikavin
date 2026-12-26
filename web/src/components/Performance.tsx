import { useRef, useState } from "react";
import { motion, useInView } from "framer-motion";
import { COMPARISON, HEADLINE, ROBUSTNESS, type MethodScore } from "../results";
import { SectionHeader, StatBig, Reveal } from "./ui";

type Metric = "micro" | "macro" | "p5";
const METRIC_LABEL: Record<Metric, string> = {
  micro: "micro-F1",
  macro: "macro-F1",
  p5: "P@5",
};

const WARM = "#e07b4a";

export default function Performance() {
  const [metric, setMetric] = useState<Metric>("micro");
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });
  const rows = [...COMPARISON].sort((a, b) => a[metric] - b[metric]);
  const max = Math.max(...COMPARISON.map((r) => r[metric]));

  return (
    <section id="performance" className="scroll-mt-24 border-t border-white/[0.06] py-16">
      <SectionHeader
        index="03"
        label="Performance"
        title="It beats every baseline"
        aside={
          <span className="hidden font-mono text-[11px] text-faint sm:block">
            grouped 5-fold CV · mean ± std
          </span>
        }
      />

      {/* headline stats */}
      <Reveal>
        <div className="panel mb-6 grid grid-cols-2 gap-6 p-6 sm:grid-cols-4">
          <StatBigF value={HEADLINE.micro} label="micro-F1" sub={`± ${HEADLINE.microStd}`} />
          <StatBigF value={HEADLINE.macro} label="macro-F1" sub={`± ${HEADLINE.macroStd}`} />
          <StatBig value={Math.round(HEADLINE.deltaMacro * 1000) / 10} label="macro-F1 gain" sub={`pts vs ${HEADLINE.baseline}`} />
          <div>
            <div className="display text-4xl text-paper tabular-nums sm:text-5xl">
              {HEADLINE.zerosBefore}
              <span className="mx-1 text-faint">→</span>
              {HEADLINE.zerosAfter}
            </div>
            <div className="label mt-2">Rare-class zeros</div>
            <div className="mt-1 text-xs text-faint">techniques at F1 = 0</div>
          </div>
        </div>
      </Reveal>

      {/* comparison chart */}
      <Reveal delay={0.05}>
        <div ref={ref} className="panel p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <span className="label-strong">Method comparison</span>
            <div className="flex gap-1 rounded-full border border-white/[0.08] p-1">
              {(Object.keys(METRIC_LABEL) as Metric[]).map((m) => (
                <button
                  key={m}
                  onClick={() => setMetric(m)}
                  className={`rounded-full px-3 py-1 font-mono text-[11px] transition-colors ${
                    metric === m ? "bg-paper text-ink-950" : "text-faint hover:text-paper"
                  }`}
                >
                  {METRIC_LABEL[m]}
                </button>
              ))}
            </div>
          </div>
          <div className="space-y-3.5">
            {rows.map((r, i) => (
              <ComparisonBar key={r.method} row={r} value={r[metric]} max={max} inView={inView} delay={i * 0.06} />
            ))}
          </div>
          <p className="mt-5 border-t border-white/[0.06] pt-4 text-[12px] leading-relaxed text-faint">
            Our fine-tuned SecBERT with augmentation leads on {METRIC_LABEL[metric]}, beating the strongest
            baseline ({HEADLINE.baseline}) by +{HEADLINE.deltaMicro} micro-F1 / +{HEADLINE.deltaMacro} macro-F1 on
            identical folds. Bootstrap 95% CI for micro-F1 = [{HEADLINE.ci[0]}, {HEADLINE.ci[1]}].
          </p>
        </div>
      </Reveal>

      {/* robustness */}
      <Reveal delay={0.05}>
        <div className="panel mt-6 p-6">
          <div className="mb-1 flex items-center justify-between">
            <span className="label-strong">Robustness under adversarial rewrite</span>
          </div>
          <p className="mb-5 text-[12px] text-faint">
            Relative micro-F1 drop when the same sentences are obfuscated / paraphrased —
            <span className="text-mute"> lower is better</span>. Legend:
            <LegendDot className="ml-2" c="rgba(255,255,255,0.25)" /> Keyword
            <LegendDot className="ml-3" c="rgba(255,255,255,0.55)" /> TF-IDF + SVC
            <LegendDot className="ml-3" c={WARM} /> SecBERT (ours)
          </p>
          <div className="space-y-5">
            {ROBUSTNESS.map((row, i) => (
              <div key={`${row.track}-${row.scope}`}>
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-[12px] text-paper/85">{row.track}</span>
                  <span className="font-mono text-[10.5px] text-faint">{row.scope}</span>
                </div>
                <div className="space-y-1.5">
                  <DropBar label="Keyword" value={row.keyword} color="rgba(255,255,255,0.25)" inView={inView} delay={i * 0.04} />
                  <DropBar label="TF-IDF + SVC" value={row.tfidf} color="rgba(255,255,255,0.55)" inView={inView} delay={i * 0.04 + 0.05} />
                  <DropBar label="SecBERT (ours)" value={row.secbert} color={WARM} inView={inView} delay={i * 0.04 + 0.1} ours />
                </div>
              </div>
            ))}
          </div>
          <p className="mt-5 border-t border-white/[0.06] pt-4 text-[12px] leading-relaxed text-faint">
            Across every rewrite track and both evaluation scopes, SecBERT keeps the highest absolute F1 and the
            smallest drop, while keyword matching collapses. A semantic encoder survives paraphrasing that breaks
            surface matching — confirmed by two independent paraphrasers (Claude + local <span className="font-mono">llama3.2:3b</span>) plus a deterministic obfuscator.
          </p>
        </div>
      </Reveal>
    </section>
  );
}

function ComparisonBar({
  row,
  value,
  max,
  inView,
  delay,
}: {
  row: MethodScore;
  value: number;
  max: number;
  inView: boolean;
  delay: number;
}) {
  const pct = (value / max) * 100;
  return (
    <div className="group grid grid-cols-[160px_1fr_auto] items-center gap-3 sm:grid-cols-[200px_1fr_auto]">
      <div className="truncate text-[12.5px]" title={row.method}>
        <span className={row.ours ? "font-semibold text-paper" : "text-mute"}>{row.method}</span>
        {row.ours && <span className="ml-1.5 font-mono text-[9px] uppercase tracking-wider text-[#e07b4a]">ours</span>}
      </div>
      <div className="relative h-3 overflow-hidden rounded-full bg-white/[0.05]">
        <motion.div
          className="h-full rounded-full"
          style={{ background: row.ours ? WARM : "rgba(255,255,255,0.38)" }}
          initial={{ width: 0 }}
          animate={inView ? { width: `${pct}%` } : {}}
          transition={{ duration: 0.8, delay, ease: [0.16, 1, 0.3, 1] }}
        />
      </div>
      <div className={`w-12 text-right font-mono text-[12.5px] tabular-nums ${row.ours ? "text-paper" : "text-mute"}`}>
        {value.toFixed(3)}
      </div>
    </div>
  );
}

function DropBar({
  label,
  value,
  color,
  inView,
  delay,
  ours,
}: {
  label: string;
  value: number;
  color: string;
  inView: boolean;
  delay: number;
  ours?: boolean;
}) {
  return (
    <div className="grid grid-cols-[108px_1fr_auto] items-center gap-3">
      <span className={`text-[11px] ${ours ? "text-paper/90" : "text-faint"}`}>{label}</span>
      <div className="relative h-2 overflow-hidden rounded-full bg-white/[0.04]">
        <motion.div
          className="h-full rounded-full"
          style={{ background: color }}
          initial={{ width: 0 }}
          animate={inView ? { width: `${Math.min(value, 60) / 60 * 100}%` } : {}}
          transition={{ duration: 0.7, delay, ease: [0.16, 1, 0.3, 1] }}
        />
      </div>
      <span className={`w-10 text-right font-mono text-[11px] tabular-nums ${ours ? "text-paper" : "text-faint"}`}>
        −{value}%
      </span>
    </div>
  );
}

function LegendDot({ c, className }: { c: string; className?: string }) {
  return (
    <span
      className={`mr-1 inline-block h-2 w-2 rounded-full align-middle ${className ?? ""}`}
      style={{ background: c }}
    />
  );
}

// StatBig variant that shows a fixed-decimal value instead of counting integers.
function StatBigF({ value, label, sub }: { value: number; label: string; sub?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  return (
    <div ref={ref}>
      <motion.div
        className="display text-4xl text-paper tabular-nums sm:text-5xl"
        initial={{ opacity: 0, y: 10 }}
        animate={inView ? { opacity: 1, y: 0 } : {}}
        transition={{ duration: 0.6 }}
      >
        {value.toFixed(3)}
      </motion.div>
      <div className="label mt-2">{label}</div>
      {sub && <div className="mt-1 font-mono text-xs text-faint">{sub}</div>}
    </div>
  );
}
