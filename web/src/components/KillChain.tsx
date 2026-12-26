import { motion } from "framer-motion";
import type { TacticGroup } from "../types";
import { TACTICS, heat } from "../attack";

// A compact kill-chain coverage strip: the 14 tactics as segments, lit (warm,
// by peak confidence) when the report touched that tactic, dim otherwise.
export default function KillChain({ tactics }: { tactics: TacticGroup[] }) {
  const peak = new Map<string, number>();
  for (const g of tactics) {
    const top = g.techniques.reduce((m, t) => Math.max(m, t.score), 0);
    peak.set(g.id, top);
  }
  const covered = TACTICS.filter((t) => (peak.get(t.id) ?? 0) > 0).length;
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <span className="label">Kill-chain coverage</span>
        <span className="font-mono text-xs text-mute">
          {covered}
          <span className="text-faint"> / {TACTICS.length} tactics</span>
        </span>
      </div>
      <div className="flex gap-1">
        {TACTICS.map((t, i) => {
          const p = peak.get(t.id) ?? 0;
          const on = p > 0;
          return (
            <motion.div
              key={t.id}
              className="group relative h-8 flex-1 overflow-hidden rounded-[5px]"
              style={{ background: on ? heat(p) : "rgba(255,255,255,0.05)" }}
              initial={{ opacity: 0, scaleY: 0.5 }}
              animate={{ opacity: on ? 1 : 0.5, scaleY: 1 }}
              transition={{ duration: 0.4, delay: i * 0.03, ease: "easeOut" }}
              title={`${t.name}${on ? ` — ${(p * 100).toFixed(0)}%` : " — not detected"}`}
            >
              <span className="pointer-events-none absolute -top-7 left-1/2 z-10 -translate-x-1/2 whitespace-nowrap rounded border border-white/10 bg-ink-800 px-2 py-0.5 font-mono text-[10px] text-paper/90 opacity-0 transition-opacity group-hover:opacity-100">
                {t.name}
              </span>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
