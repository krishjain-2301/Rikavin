import type { Technique } from "../types";
import { attackUrl, heat } from "../attack";
import { TACTIC_NAME } from "../attack";
import { ConfidenceBar } from "./ui";

// All detected techniques, ranked by confidence, with a bar and tactic badges.
export default function TechniqueList({ techniques }: { techniques: Technique[] }) {
  if (techniques.length === 0) {
    return <div className="card p-6 text-center text-slate-400">No techniques detected above threshold.</div>;
  }
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {techniques.map((t, i) => (
        <a
          key={t.id}
          href={attackUrl(t.id)}
          target="_blank"
          rel="noreferrer"
          className="card p-4 hover:border-brand-500/40 transition animate-fade-up"
          style={{ animationDelay: `${Math.min(i * 25, 400)}ms` }}
        >
          <div className="flex items-center justify-between">
            <div className="font-mono text-sm font-semibold" style={{ color: heat(t.score) }}>
              {t.id}
            </div>
            <div className="text-sm font-bold" style={{ color: heat(t.score) }}>
              {(t.score * 100).toFixed(0)}%
            </div>
          </div>
          <div className="mt-1 text-sm text-slate-200">{t.name}</div>
          <div className="mt-3">
            <ConfidenceBar score={t.score} color={heat(t.score)} />
          </div>
          {t.tactics && t.tactics.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {t.tactics.map((tac) => (
                <span key={tac} className="chip bg-white/5 text-slate-400">
                  {TACTIC_NAME[tac] ?? tac}
                </span>
              ))}
            </div>
          )}
        </a>
      ))}
    </div>
  );
}
