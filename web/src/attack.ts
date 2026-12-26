// The 14 ATT&CK Enterprise tactics, in kill-chain order. Used to label and order the matrix.
export const TACTICS: { id: string; name: string }[] = [
  { id: "TA0043", name: "Reconnaissance" },
  { id: "TA0042", name: "Resource Development" },
  { id: "TA0001", name: "Initial Access" },
  { id: "TA0002", name: "Execution" },
  { id: "TA0003", name: "Persistence" },
  { id: "TA0004", name: "Privilege Escalation" },
  { id: "TA0005", name: "Defense Evasion" },
  { id: "TA0006", name: "Credential Access" },
  { id: "TA0007", name: "Discovery" },
  { id: "TA0008", name: "Lateral Movement" },
  { id: "TA0009", name: "Collection" },
  { id: "TA0011", name: "Command and Control" },
  { id: "TA0010", name: "Exfiltration" },
  { id: "TA0040", name: "Impact" },
];

export const TACTIC_NAME: Record<string, string> = Object.fromEntries(
  TACTICS.map((t) => [t.id, t.name])
);

// confidence (0..1) -> warm "heat" colour. The ONE signal colour in an otherwise
// monochrome UI: amber (lower) ramping to red (higher).
export function heat(score: number): string {
  const s = clamp(score);
  const stops: [number, number[]][] = [
    [0, [217, 164, 65]], // amber  #d9a441
    [0.5, [224, 123, 74]], // orange #e07b4a
    [1, [226, 82, 74]], // red    #e2524a
  ];
  let lo = stops[0];
  let hi = stops[stops.length - 1];
  for (let i = 0; i < stops.length - 1; i++) {
    if (s >= stops[i][0] && s <= stops[i + 1][0]) {
      lo = stops[i];
      hi = stops[i + 1];
      break;
    }
  }
  const t = (s - lo[0]) / (hi[0] - lo[0] || 1);
  const rgb = lo[1].map((c, i) => Math.round(c + (hi[1][i] - c) * t));
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

export function heatBg(score: number, alpha = 0.16): string {
  const [r, g, b] = heat(score)
    .match(/\d+/g)!
    .map(Number);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// matrix cell fill: grayscale lightness carries magnitude; tasteful on black
export function mono(score: number, base = 0.04, span = 0.16): string {
  const a = base + span * clamp(score);
  return `rgba(255, 255, 255, ${a.toFixed(3)})`;
}

export function attackUrl(id: string): string {
  // sub-techniques are T####.### -> /techniques/T####/###/
  const [main, sub] = id.split(".");
  return sub
    ? `https://attack.mitre.org/techniques/${main}/${sub}/`
    : `https://attack.mitre.org/techniques/${id}/`;
}

function clamp(x: number): number {
  return Math.max(0, Math.min(1, x));
}
