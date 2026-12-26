import { TACTICS } from "../attack";

// Seamless horizontal ticker of the 14 ATT&CK tactics with ✦ separators — the
// "Krishvain" marquee band, hairline-bordered, edge-faded, paused on hover.
export default function Marquee() {
  const items = TACTICS.map((t) => t.name);
  const run = (
    <div className="flex shrink-0 items-center">
      {items.map((name) => (
        <span key={name} className="flex items-center">
          <span className="px-6 text-lg font-medium tracking-tightish text-paper/90 sm:text-xl">
            {name}
          </span>
          <span className="text-faint" aria-hidden>
            ✦
          </span>
        </span>
      ))}
    </div>
  );
  return (
    <div className="group relative overflow-hidden border-y border-white/[0.08] py-4">
      <div className="edge-fade flex w-max animate-marquee group-hover:[animation-play-state:paused]">
        {run}
        {run}
      </div>
    </div>
  );
}
