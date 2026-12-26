import type { TacticGroup, Technique } from "../types";
import { TACTICS, heat, mono } from "../attack";

// ATT&CK-matrix view: one column per tactic in kill-chain order, detected
// techniques stacked as cells (grayscale fill by magnitude, warm id). Tactics
// with no detection are dimmed so the coverage pattern is obvious.
export default function TacticMatrix({
  tactics,
  onOpen,
}: {
  tactics: TacticGroup[];
  onOpen: (t: Technique) => void;
}) {
  const byTactic = new Map(tactics.map((t) => [t.id, t.techniques]));
  return (
    <div className="edge-fade overflow-x-auto pb-3">
      <div className="flex min-w-max gap-2">
        {TACTICS.map((tac) => {
          const techs = (byTactic.get(tac.id) ?? []).slice().sort((a, b) => b.score - a.score);
          const active = techs.length > 0;
          return (
            <div key={tac.id} className={`w-44 shrink-0 ${active ? "" : "opacity-35"}`}>
              <div className="panel mb-2 px-3 py-2.5">
                <div className="text-[11px] font-medium leading-tight tracking-tightish text-paper/90">
                  {tac.name}
                </div>
                <div className="mt-1 flex items-center justify-between font-mono text-[10px]">
                  <span className="text-faint">{tac.id}</span>
                  <span className={active ? "text-paper/70" : "text-faint"}>{techs.length}</span>
                </div>
              </div>
              <div className="space-y-1.5">
                {techs.map((t) => (
                  <button
                    key={t.id}
                    onClick={() => onOpen(t)}
                    className="block w-full rounded-lg border border-white/[0.06] px-2.5 py-2 text-left transition-all duration-200 hover:border-white/25"
                    style={{ background: mono(t.score) }}
                    title={`${t.name} — ${(t.score * 100).toFixed(0)}%`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px]" style={{ color: heat(t.score) }}>
                        {t.id}
                      </span>
                      <span className="font-mono text-[10px] text-faint">{(t.score * 100).toFixed(0)}%</span>
                    </div>
                    <div className="truncate text-[11px] text-paper/80">{t.name}</div>
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
