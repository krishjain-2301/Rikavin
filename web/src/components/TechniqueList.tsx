import type { Technique } from "../types";
import { TACTIC_NAME, heat } from "../attack";
import { ConfidenceMeter, Icon, Reveal } from "./ui";

function preview(d: string): string {
  return d
    .replace(/\(Citation:[^)]*\)/g, "")
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

// All detected techniques, ranked by confidence. Each row: id, name, tactics,
// and a confidence meter with the threshold tick. Click opens the drawer.
export default function TechniqueList({
  techniques,
  onOpen,
}: {
  techniques: Technique[];
  onOpen: (t: Technique) => void;
}) {
  if (techniques.length === 0) {
    return (
      <div className="panel p-10 text-center font-mono text-sm text-mute">
        No techniques crossed the decision threshold.
      </div>
    );
  }
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {techniques.map((t, i) => (
        <Reveal key={t.id} delay={Math.min(i * 0.03, 0.35)}>
          <button
            onClick={() => onOpen(t)}
            className="panel panel-hover group w-full p-4 text-left"
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm font-semibold" style={{ color: heat(t.score) }}>
                {t.id}
              </span>
              <span className="flex items-center gap-1 font-mono text-sm" style={{ color: heat(t.score) }}>
                {(t.score * 100).toFixed(0)}%
                <span className="text-faint opacity-0 transition-opacity group-hover:opacity-100">
                  <Icon.External />
                </span>
              </span>
            </div>
            <div className="mt-1 text-[15px] text-paper/90">{t.name}</div>
            {t.description && (
              <p className="mt-1.5 line-clamp-2 text-[12px] leading-relaxed text-faint">
                {preview(t.description)}
              </p>
            )}
            <div className="mt-3">
              <ConfidenceMeter score={t.score} threshold={t.threshold} />
            </div>
            {t.tactics && t.tactics.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {t.tactics.map((tac) => (
                  <span key={tac} className="font-mono text-[10px] uppercase tracking-wider text-faint">
                    {TACTIC_NAME[tac] ?? tac}
                  </span>
                ))}
              </div>
            )}
          </button>
        </Reveal>
      ))}
    </div>
  );
}
