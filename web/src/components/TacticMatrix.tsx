import type { TacticGroup } from "../types";
import { TACTICS, attackUrl, heat, heatBg } from "../attack";

// An ATT&CK-matrix-style view: one column per tactic (kill-chain order), detected techniques
// stacked as heat-coloured cells. Empty tactics are dimmed so the coverage pattern is obvious.
export default function TacticMatrix({ tactics }: { tactics: TacticGroup[] }) {
  const byTactic = new Map(tactics.map((t) => [t.id, t.techniques]));
  const active = TACTICS.filter((t) => (byTactic.get(t.id)?.length ?? 0) > 0);
  const order = active.length ? active : TACTICS;

  return (
    <div className="overflow-x-auto pb-2">
      <div className="flex gap-3 min-w-max">
        {order.map((tac) => {
          const techs = (byTactic.get(tac.id) ?? []).slice().sort((a, b) => b.score - a.score);
          return (
            <div key={tac.id} className="w-48 shrink-0">
              <div className="card px-3 py-2 mb-2 text-center">
                <div className="text-[11px] uppercase tracking-wide text-slate-300 font-semibold leading-tight">
                  {tac.name}
                </div>
                <div className="text-[10px] text-slate-500 font-mono">{tac.id}</div>
                <div className="text-[10px] text-brand-400 mt-0.5">{techs.length} detected</div>
              </div>
              <div className="space-y-1.5">
                {techs.map((t) => (
                  <a
                    key={t.id}
                    href={attackUrl(t.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="block rounded-lg px-2.5 py-1.5 border border-white/5 hover:brightness-125 transition"
                    style={{ background: heatBg(t.score) }}
                    title={`${t.name} — ${(t.score * 100).toFixed(0)}%`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px]" style={{ color: heat(t.score) }}>
                        {t.id}
                      </span>
                      <span className="text-[10px] opacity-70">{(t.score * 100).toFixed(0)}%</span>
                    </div>
                    <div className="text-[11px] text-slate-300 truncate">{t.name}</div>
                  </a>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
