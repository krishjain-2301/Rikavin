import { useState } from "react";
import type { SentencePrediction, Technique } from "../types";
import { heat, heatBg } from "../attack";
import { Reveal } from "./ui";

// The report, sentence by sentence. Each sentence carries an index and the
// techniques that fired, as clickable chips that open the detail drawer. A toggle
// reveals the below-threshold suggestions (the model's next-best guesses).
export default function AnnotatedReport({
  sentences,
  onOpen,
}: {
  sentences: SentencePrediction[];
  onOpen: (t: Technique) => void;
}) {
  const [showBelow, setShowBelow] = useState(false);
  const belowCount = sentences.reduce((n, s) => n + s.techniques.filter((t) => !t.hit).length, 0);

  return (
    <div>
      <div className="mb-3 flex items-center justify-between">
        <span className="label">{sentences.length} sentences</span>
        {belowCount > 0 && (
          <button
            onClick={() => setShowBelow((v) => !v)}
            className={`pill-xs ${showBelow ? "!border-white/30 !text-paper" : ""}`}
          >
            {showBelow ? "Hide" : "Show"} below-threshold ({belowCount})
          </button>
        )}
      </div>
      <div className="divide-y divide-white/[0.06]">
        {sentences.map((s, i) => {
          const hits = s.techniques.filter((t) => t.hit);
          const below = s.techniques.filter((t) => !t.hit);
          return (
            <Reveal key={i} delay={Math.min(i * 0.04, 0.4)}>
              <div className="group flex gap-4 py-5">
                <div className="w-8 shrink-0 pt-0.5 font-mono text-xs text-faint tabular-nums">
                  {String(i + 1).padStart(2, "0")}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-[15px] leading-relaxed text-paper/90">{s.sentence}</p>
                  {hits.length > 0 ? (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {hits.map((t) => (
                        <Chip key={t.id} t={t} onOpen={onOpen} />
                      ))}
                    </div>
                  ) : (
                    <div className="mt-2 font-mono text-[11px] text-faint">no technique above threshold</div>
                  )}
                  {showBelow && below.length > 0 && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[10px] uppercase tracking-wider text-faint">next best</span>
                      {below.map((t) => (
                        <Chip key={t.id} t={t} onOpen={onOpen} dim />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </Reveal>
          );
        })}
      </div>
    </div>
  );
}

function Chip({ t, onOpen, dim }: { t: Technique; onOpen: (t: Technique) => void; dim?: boolean }) {
  return (
    <button
      onClick={() => onOpen(t)}
      className={`chip ${dim ? "opacity-55 hover:opacity-100" : ""}`}
      style={dim ? undefined : { borderColor: heatBg(t.score, 0.5) }}
      title={`${t.name} — ${(t.score * 100).toFixed(0)}%`}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: heat(t.score) }} />
      <span className="font-mono text-paper/90">{t.id}</span>
      <span className="text-mute">{t.name}</span>
      <span className="font-mono text-faint">{(t.score * 100).toFixed(0)}%</span>
    </button>
  );
}
