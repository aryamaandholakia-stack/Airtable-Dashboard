import { useState } from "react";
import type { FetchSummary } from "../api/types";

export default function DataFreshnessPanel({ summary }: { summary: FetchSummary }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-b border-beco-line bg-gray-50">
      <div className="mx-auto max-w-[1400px] px-6 py-3 flex items-center gap-6 text-sm">
        <span>
          <span className="text-beco-muted">Total deals fetched:</span>{" "}
          <strong>{summary.total_fetched}</strong>
        </span>
        <span>
          <span className="text-beco-muted">Included in report:</span>{" "}
          <strong>{summary.total_included}</strong>
        </span>
        <button
          className="text-beco-muted hover:text-beco-ink underline underline-offset-4"
          title={`Excluded ${summary.excluded_growth} Growth, ${summary.excluded_blank_vintage} blank Vintage`}
          onClick={() => setOpen(true)}
        >
          Excluded for Vintage:{" "}
          <strong className="text-beco-ink">
            {summary.excluded_growth + summary.excluded_blank_vintage}
          </strong>{" "}
          ({summary.excluded_growth} Growth, {summary.excluded_blank_vintage} blank){" "}
          <span aria-hidden>ⓘ</span>
        </button>
        <span className="ml-auto text-xs text-beco-muted">
          {summary.cache_hit ? "cache hit" : "fresh fetch"}
        </span>
      </div>
      {open && (
        <ExclusionPanel summary={summary} onClose={() => setOpen(false)} />
      )}
    </div>
  );
}

function ExclusionPanel({ summary, onClose }: { summary: FetchSummary; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-40 bg-black/30 flex justify-end" onClick={onClose}>
      <aside
        className="w-[480px] max-w-full bg-white h-full overflow-y-auto p-5 border-l border-beco-line"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-semibold">Excluded deals</h2>
          <button onClick={onClose} className="text-beco-muted hover:text-beco-ink">
            Close
          </button>
        </div>
        <table className="w-full text-sm">
          <thead className="text-left text-beco-muted">
            <tr>
              <th className="py-1 pr-2">Company</th>
              <th className="py-1 pr-2">Quarter Seen</th>
              <th className="py-1">Reason</th>
            </tr>
          </thead>
          <tbody>
            {summary.excluded_records.map((r) => (
              <tr key={r.id} className="border-t border-beco-line">
                <td className="py-1 pr-2">{r.name || r.id}</td>
                <td className="py-1 pr-2">{r.quarter_seen ?? "—"}</td>
                <td className="py-1">{r.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </aside>
    </div>
  );
}
