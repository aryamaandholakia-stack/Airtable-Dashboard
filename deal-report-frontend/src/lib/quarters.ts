export function listQuarters(fromYear = 2022, fromQ = 1): string[] {
  const now = new Date();
  // We don't bother with Dubai TZ on the frontend; the backend is the source of truth.
  // The dropdown is a convenience, off-by-one at midnight is fine.
  const cy = now.getUTCFullYear();
  const cq = Math.floor(now.getUTCMonth() / 3) + 1;
  const out: string[] = [];
  let y = fromYear;
  let q = fromQ;
  while (y < cy || (y === cy && q <= cq)) {
    out.push(`${y}-Q${q}`);
    if (q === 4) {
      y++;
      q = 1;
    } else {
      q++;
    }
  }
  return out.reverse();
}

export function listYears(fromYear = 2022): number[] {
  const cy = new Date().getUTCFullYear();
  const out: number[] = [];
  for (let y = cy; y >= fromYear; y--) out.push(y);
  return out;
}
