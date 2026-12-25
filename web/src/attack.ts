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

// confidence (0..1) -> heat colour for chips / cells
export function heat(score: number): string {
  const s = Math.max(0, Math.min(1, score));
  const lo = [251, 191, 36]; // amber
  const hi = [239, 68, 68]; // red
  const rgb = lo.map((c, i) => Math.round(c + (hi[i] - c) * s));
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

export function heatBg(score: number): string {
  const s = Math.max(0, Math.min(1, score));
  const [r, g, b] = heat(s)
    .match(/\d+/g)!
    .map(Number);
  return `rgba(${r}, ${g}, ${b}, ${0.14 + 0.5 * s})`;
}

export function attackUrl(id: string): string {
  return `https://attack.mitre.org/techniques/${id}/`;
}
