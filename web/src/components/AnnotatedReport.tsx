import type { SentencePrediction } from "../types";
import { attackUrl, heat, heatBg } from "../attack";

// The report, sentence by sentence, with the techniques that fired on each highlighted as chips.
export default function AnnotatedReport({ sentences }: { sentences: SentencePrediction[] }) {
  return (
    <div className="space-y-3">
      {sentences.map((s, i) => {
        const hits = s.techniques.filter((t) => t.hit);
        return (
          <div
            key={i}
            className="card p-4 animate-fade-up"
            style={{ animationDelay: `${Math.min(i * 30, 400)}ms` }}
          >
            <p className="text-sm leading-relaxed text-slate-200">
              {hits.length > 0 && (
                <span
                  className="mr-2 inline-block h-2 w-2 rounded-full align-middle"
                  style={{ background: heat(hits[0].score) }}
                />
              )}
              {s.sentence}
            </p>
            {hits.length > 0 ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {hits.map((t) => (
                  <a
                    key={t.id}
                    href={attackUrl(t.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="chip hover:brightness-125 transition"
                    style={{ background: heatBg(t.score), color: heat(t.score) }}
                    title={`${t.name} — confidence ${(t.score * 100).toFixed(0)}%`}
                  >
                    <span className="font-mono">{t.id}</span>
                    <span className="opacity-80 font-normal">{t.name}</span>
                    <span className="opacity-60">{(t.score * 100).toFixed(0)}%</span>
                  </a>
                ))}
              </div>
            ) : (
              <div className="mt-2 text-xs text-slate-500">no technique above threshold</div>
            )}
          </div>
        );
      })}
    </div>
  );
}
