import { DATASET, HARDWARE, PIPELINE } from "../results";
import { SectionHeader, StatBig, Reveal } from "./ui";

export default function Methodology() {
  return (
    <section id="methodology" className="scroll-mt-24 border-t border-white/[0.06] py-16">
      {/* ---------- pipeline ---------- */}
      <SectionHeader index="04" label="Methodology" title="From prose to techniques" />
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {PIPELINE.map((s, i) => (
          <Reveal key={s.k} delay={i * 0.05}>
            <div className="panel panel-hover group relative h-full overflow-hidden p-5">
              <div className="flex items-center gap-3">
                <span className="font-mono text-[11px] text-[#e07b4a]">{s.k}</span>
                <span className="h-px flex-1 bg-white/[0.08]" />
                {i < PIPELINE.length - 1 && <span className="font-mono text-faint">→</span>}
              </div>
              <h3 className="mt-4 text-base font-semibold tracking-tightish text-paper">{s.t}</h3>
              <p className="mt-2 text-[13px] leading-relaxed text-mute">{s.d}</p>
            </div>
          </Reveal>
        ))}
      </div>

      {/* ---------- dataset ---------- */}
      <div className="mt-14">
        <SectionHeader
          index="05"
          label="Dataset"
          title="MITRE TRAM corpus"
          aside={<span className="hidden font-mono text-[11px] text-faint sm:block">grouped by source report</span>}
        />
        <Reveal>
          <div className="panel p-6">
            <div className="grid grid-cols-2 gap-6 sm:grid-cols-4">
              <StatBig value={DATASET.sentences} label="Sentences" />
              <StatBig value={DATASET.reports} label="Reports" />
              <StatBig value={DATASET.techniques} label="Techniques" sub="≥ 10-example cutoff" />
              <StatBig value={DATASET.positivePct} label="Positive %" sub="carry ≥ 1 technique" />
            </div>
            <div className="hairline my-6" />
            <div className="grid gap-5 sm:grid-cols-2">
              <Fact
                t="Extreme class imbalance"
                d={`Each technique fires on only ~${DATASET.perTechniquePct} of sentences — the core modelling challenge.`}
              />
              <Fact
                t="Augmentation"
                d={`+${DATASET.augment.toLocaleString()} training sentences from ATT&CK procedure examples and TRAM single-label / bootstrap data.`}
              />
              <Fact
                t="No report leakage"
                d="Splits are grouped by source report, so no report appears across train, validation and test — results generalise to unseen reports."
              />
              <Fact t="Hardware" d={HARDWARE} mono />
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function Fact({ t, d, mono }: { t: string; d: string; mono?: boolean }) {
  return (
    <div>
      <div className="label mb-1.5">{t}</div>
      <p className={`text-[13px] leading-relaxed text-mute ${mono ? "font-mono !text-[11.5px] !leading-relaxed" : ""}`}>
        {d}
      </p>
    </div>
  );
}
