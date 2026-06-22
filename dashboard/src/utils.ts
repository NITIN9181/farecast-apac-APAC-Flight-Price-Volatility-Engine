export function getConfidenceColor(confidence: number): string {
  if (confidence >= 0.75) return "var(--runway-teal)";
  if (confidence >= 0.65) return "var(--flap-amber)";
  return "var(--fog)";
}

export function interpolateColor(
  t: number,
  colorA: [number, number, number],
  colorB: [number, number, number]
): string {
  const r = Math.round(colorA[0] + (colorB[0] - colorA[0]) * t);
  const g = Math.round(colorA[1] + (colorB[1] - colorA[1]) * t);
  const b = Math.round(colorA[2] + (colorB[2] - colorA[2]) * t);
  return `rgb(${r},${g},${b})`;
}

export function volatilityToColor(vol: number): string {
  const teal: [number, number, number] = [43, 166, 164];
  const coral: [number, number, number] = [232, 96, 74];
  const t = Math.min(vol / 0.2, 1);
  return interpolateColor(t, teal, coral);
}
