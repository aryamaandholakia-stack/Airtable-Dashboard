import { useEffect, useState } from "react";
import { api } from "../../api/client";
import type { DiagnosticsResponse, HistoryResponse } from "../../api/types";

export default function DiagnosticsTab() {
  const [diag, setDiag] = useState<DiagnosticsResponse | null>(null);
  const [hist, setHist] = useState<HistoryResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [d, h] = await Promise.all([api.diagnostics(), api.history()]);
        setDiag(d);
        setHist(h);
      } catch (e) {
        setErr(String(e));
      }
    })();
  }, []);

  if (err) return <p className="text-red-700">{err}</p>;
  if (!diag || !hist) return <p className="text-beco-muted">Loading…</p>;

  const groups = new Map<string, { deal_id: string; deal_name: string; detail: string }[]>();
  for (const it of diag.issues) {
    if (!groups.has(it.kind)) groups.set(it.kind, []);
    groups.get(it.kind)!.push(it);
  }

  return (
    <div className="space-y-8">
      <section>
        <h2 className="font-semibold mb-2">Data hygiene</h2>
        {[...groups.entries()].map(([kind, items]) => (
          <details key={kind} className="border border-beco-line rounded mb-3">
            <summary className="px-3 py-2 cursor-pointer">
              {kind} <span className="text-beco-muted">({items.length})</span>
            </summary>
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-left">
                <tr>
                  <th className="px-3 py-1 border-b border-beco-line">Deal</th>
                  <th className="px-3 py-1 border-b border-beco-line">Detail</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it, i) => (
                  <tr key={i} className="border-b border-beco-line">
                    <td className="px-3 py-1">{it.deal_name || it.deal_id}</td>
                    <td className="px-3 py-1 text-beco-muted">{it.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        ))}
      </section>

      <section>
        <h2 className="font-semibold mb-2">Push history</h2>
        <table className="w-full text-sm border border-beco-line rounded">
          <thead className="bg-gray-50 text-left">
            <tr>
              <th className="px-3 py-1 border-b border-beco-line">When</th>
              <th className="px-3 py-1 border-b border-beco-line">Who</th>
              <th className="px-3 py-1 border-b border-beco-line">Quarter</th>
              <th className="px-3 py-1 border-b border-beco-line">Cells changed</th>
              <th className="px-3 py-1 border-b border-beco-line">Failures</th>
            </tr>
          </thead>
          <tbody>
            {hist.history.map((h, i) => (
              <tr key={i} className="border-b border-beco-line">
                <td className="px-3 py-1 whitespace-nowrap">
                  {new Date(h.ts).toLocaleString()}
                </td>
                <td className="px-3 py-1">{h.user}</td>
                <td className="px-3 py-1">{h.quarter}</td>
                <td className="px-3 py-1">{h.total_changed}</td>
                <td className="px-3 py-1 text-red-700">{(h.failures || []).length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
