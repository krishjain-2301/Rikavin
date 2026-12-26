import { AnimatePresence, motion } from "framer-motion";
import type { Technique } from "../types";
import { TACTIC_NAME, attackUrl, heat } from "../attack";
import { ConfidenceMeter, Icon } from "./ui";

// Right-side slide-in panel with the full MITRE context for one technique:
// confidence vs its tuned threshold, tactics, and the ATT&CK description.
export default function TechniqueDrawer({
  technique,
  onClose,
}: {
  technique: Technique | null;
  onClose: () => void;
}) {
  const t = technique;
  const above = t ? t.score >= (t.threshold ?? 0.5) : false;
  return (
    <AnimatePresence>
      {t && (
        <>
          <motion.div
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.aside
            className="fixed right-0 top-0 z-50 flex h-full w-full max-w-md flex-col border-l border-white/10 bg-ink-900/95 backdrop-blur-md"
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 320, damping: 36 }}
          >
            <div className="flex items-start justify-between gap-3 border-b border-white/[0.08] p-5">
              <div>
                <div className="font-mono text-sm font-semibold" style={{ color: heat(t.score) }}>
                  {t.id}
                </div>
                <h3 className="display mt-1 text-2xl leading-tight">{t.name}</h3>
              </div>
              <button className="pill-xs !border-white/10 !p-2" onClick={onClose} aria-label="close">
                <Icon.Close />
              </button>
            </div>

            <div className="flex-1 space-y-6 overflow-y-auto p-5">
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <span className="label">Confidence</span>
                  <span className="font-mono text-sm" style={{ color: heat(t.score) }}>
                    {(t.score * 100).toFixed(1)}%
                  </span>
                </div>
                <ConfidenceMeter score={t.score} threshold={t.threshold} />
                <p className="mt-2 text-[11px] text-faint">
                  {above ? "Above" : "Below"} the model's tuned decision threshold
                  {t.threshold != null ? ` (${(t.threshold * 100).toFixed(0)}%)` : ""} ·
                  {" "}
                  <span className={above ? "text-paper/80" : "text-faint"}>
                    {above ? "counted as a detection" : "surfaced for context only"}
                  </span>
                </p>
              </div>

              {t.tactics && t.tactics.length > 0 && (
                <div>
                  <div className="label mb-2">Tactics</div>
                  <div className="flex flex-wrap gap-2">
                    {t.tactics.map((tac) => (
                      <span key={tac} className="chip font-mono text-mute">
                        {TACTIC_NAME[tac] ?? tac}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {t.description && (
                <div>
                  <div className="label mb-2">MITRE ATT&amp;CK description</div>
                  <p className="whitespace-pre-line text-sm leading-relaxed text-mute">
                    {cleanDesc(t.description)}
                  </p>
                </div>
              )}
            </div>

            <div className="border-t border-white/[0.08] p-5">
              <a href={attackUrl(t.id)} target="_blank" rel="noreferrer" className="pill-ghost w-full">
                View on attack.mitre.org <Icon.External />
              </a>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}

// Strip the "(Citation: ...)" markers and markdown links MITRE embeds in descriptions.
function cleanDesc(d: string): string {
  return d
    .replace(/\(Citation:[^)]*\)/g, "")
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, "$1")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
}
