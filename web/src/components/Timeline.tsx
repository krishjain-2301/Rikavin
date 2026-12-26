import type { TacticGroup, Technique } from "../types";
import { TACTICS, heat } from "../attack";
import { Reveal } from "./ui";

// The attack as a story: detected tactics in kill-chain order down a spine, each
// with its techniques. Reads like the stages of the intrusion.
export default function Timeline({
  tactics,
  onOpen,
}: {
  tactics: TacticGroup[];
  onOpen: (t: Technique) => void;
}) {
  const byTactic = new Map(tactics.map((t) => [t.id, t.techniques]));
  const active = TACTICS.filter((t) => (byTactic.get(t.id)?.length ?? 0) > 0);

  if (active.length === 0) {
    return (
      <div className="panel p-10 text-center font-mono text-sm text-mute">
        No tactics detected to place on the kill chain.
      </div>
    );
  }

  return (
    <div className="relative pl-6">
      <div className="absolute bottom-2 left-[7px] top-2 w-px bg-white/[0.1]" />
      {active.map((tac, i) => {
        const techs = (byTactic.get(tac.id) ?? []).slice().sort((a, b) => b.score - a.score);
        const peak = techs.reduce((m, t) => Math.max(m, t.score), 0);
        return (
          <Reveal key={tac.id} delay={Math.min(i * 0.06, 0.5)}>
            <div className="relative pb-7">
              <span
                className="absolute -left-6 top-1 h-3.5 w-3.5 rounded-full border-2 border-ink-950"
                style={{ background: heat(peak) }}
              />
              <div className="flex items-baseline gap-2">
                <span className="font-mono text-[10px] text-faint">{String(i + 1).padStart(2, "0")}</span>
                <h3 className="text-base font-semibold tracking-tightish text-paper">{tac.name}</h3>
                <span className="font-mono text-[10px] text-faint">{tac.id}</span>
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                {techs.map((t) => (
                  <button
                    key={t.id}
                    onClick={() => onOpen(t)}
                    className="chip"
                    style={{ borderColor: `${heat(t.score)}55` }}
                    title={`${(t.score * 100).toFixed(0)}%`}
                  >
                    <span className="h-1.5 w-1.5 rounded-full" style={{ background: heat(t.score) }} />
                    <span className="font-mono text-paper/90">{t.id}</span>
                    <span className="text-mute">{t.name}</span>
                  </button>
                ))}
              </div>
            </div>
          </Reveal>
        );
      })}
    </div>
  );
}
