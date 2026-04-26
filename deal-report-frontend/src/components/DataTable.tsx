import { useMemo, useState } from "react";
import type { TableData } from "../api/types";
import { downloadCsv, fmtCell, rowsToCsv } from "../lib/format";

interface Props {
  table: TableData;
}

type SortDir = "asc" | "desc" | null;

export default function DataTable({ table }: Props) {
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>(null);
  const [filter, setFilter] = useState("");

  const sortedRows = useMemo(() => {
    let rows = table.rows;
    if (filter.trim()) {
      const f = filter.trim().toLowerCase();
      rows = rows.filter((r) => r.some((c) => String(c ?? "").toLowerCase().includes(f)));
    }
    if (sortCol !== null && sortDir !== null) {
      const dir = sortDir === "asc" ? 1 : -1;
      rows = [...rows].sort((a, b) => {
        const av = a[sortCol];
        const bv = b[sortCol];
        if (av === bv) return 0;
        if (av === null || av === undefined) return 1;
        if (bv === null || bv === undefined) return -1;
        if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
        return String(av).localeCompare(String(bv)) * dir;
      });
    }
    return rows;
  }, [table.rows, filter, sortCol, sortDir]);

  const onHeader = (i: number) => {
    if (sortCol !== i) {
      setSortCol(i);
      setSortDir("asc");
      return;
    }
    if (sortDir === "asc") setSortDir("desc");
    else if (sortDir === "desc") {
      setSortCol(null);
      setSortDir(null);
    } else setSortDir("asc");
  };

  return (
    <section className="mb-10">
      <div className="flex items-baseline gap-4 mb-2">
        <h2 className="font-semibold">{table.title}</h2>
        <input
          type="text"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter…"
          className="border border-beco-line rounded px-2 py-0.5 text-sm"
        />
        <button
          className="ml-auto text-sm text-beco-muted hover:text-beco-ink underline underline-offset-4"
          onClick={() =>
            downloadCsv(`${table.key}.csv`, rowsToCsv(table.headers, sortedRows))
          }
        >
          Download CSV
        </button>
      </div>
      <div className="overflow-x-auto border border-beco-line rounded">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50 text-left">
            <tr>
              {table.headers.map((h, i) => (
                <th
                  key={i}
                  className={
                    "px-3 py-2 font-medium border-b border-beco-line whitespace-nowrap cursor-pointer select-none " +
                    (i === 0 ? "sticky left-0 bg-gray-50 z-10" : "")
                  }
                  onClick={() => onHeader(i)}
                >
                  {h}
                  {sortCol === i && sortDir === "asc" ? " ↑" : ""}
                  {sortCol === i && sortDir === "desc" ? " ↓" : ""}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sortedRows.map((row, ri) => (
              <tr key={ri} className="even:bg-gray-50/50">
                {row.map((cell, ci) => (
                  <td
                    key={ci}
                    className={
                      "px-3 py-1.5 border-b border-beco-line whitespace-nowrap " +
                      (ci === 0 ? "sticky left-0 bg-inherit z-10 font-medium" : "")
                    }
                  >
                    {fmtCell(cell, table.headers[ci])}
                  </td>
                ))}
              </tr>
            ))}
            {sortedRows.length === 0 && (
              <tr>
                <td className="px-3 py-3 text-beco-muted" colSpan={table.headers.length}>
                  No rows.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
