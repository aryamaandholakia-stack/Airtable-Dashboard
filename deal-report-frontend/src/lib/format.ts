export function fmtCell(v: unknown, header?: string): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "number") {
    if (header && /(%|change|rate)/i.test(header)) {
      // Treat as fractional ratio.
      return `${(v * 100).toFixed(1)}%`;
    }
    if (Math.abs(v) < 0.01 && v !== 0) return v.toExponential(2);
    if (Number.isInteger(v)) return v.toString();
    return v.toFixed(2);
  }
  return String(v);
}

export function rowsToCsv(headers: string[], rows: (string | number | null)[][]): string {
  const escape = (cell: unknown): string => {
    if (cell === null || cell === undefined) return "";
    const s = typeof cell === "number" ? String(cell) : String(cell);
    if (/[",\n]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
    return s;
  };
  const lines = [headers.map(escape).join(",")];
  for (const row of rows) lines.push(row.map(escape).join(","));
  return lines.join("\n");
}

export function downloadCsv(filename: string, csv: string): void {
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
