import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { PushResponse } from "../api/types";

interface Props {
  quarter: string;
  open: boolean;
  onClose: () => void;
}

export default function DiffModal({ quarter, open, onClose }: Props) {
  const [diff, setDiff] = useState<PushResponse | null>(null);
  const [pushing, setPushing] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [done, setDone] = useState<PushResponse | null>(null);

  useEffect(() => {
    if (!open) return;
    setDiff(null);
    setDone(null);
    setErr(null);
    api
      .pushDryRun(quarter)
      .then(setDiff)
      .catch((e) => setErr(String(e)));
  }, [open, quarter]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-6">
      <div className="bg-white rounded-md shadow-lg w-[1100px] max-w-full max-h-[80vh] overflow-hidden flex flex-col">
        <header className="px-5 py-3 border-b border-beco-line flex items-center justify-between">
          <h2 className="font-semibold">Push to Sheet — {quarter}</h2>
          <button onClick={onClose} className="text-beco-muted hover:text-beco-ink">
            Close
          </button>
        </header>
        <div className="overflow-auto px-5 py-4">
          {err && <div className="text-red-700 text-sm mb-3">{err}</div>}
          {!diff && !err && <div className="text-beco-muted text-sm">Computing diff…</div>}
          {diff && !done && (
            <>
              <div className="mb-3 text-sm">
                <strong>{diff.total_changed}</strong> cells will change.{" "}
                <span className="text-beco-muted">
                  {diff.total_preserved} cells preserved (BECO Target column).
                </span>
              </div>
              {diff.unmapped.length > 0 && (
                <div className="mb-3 text-amber-800 bg-amber-50 border border-amber-200 rounded p-2 text-sm">
                  Unmapped tables (no Sheet target configured): {diff.unmapped.join(", ")}
                </div>
              )}
              <DiffTable diff={diff} />
            </>
          )}
          {done && (
            <div className="text-sm">
              <p className="text-green-800 mb-2">
                Pushed. {done.total_changed} cells changed.
              </p>
              {done.write_failures && done.write_failures.length > 0 && (
                <div className="text-red-800">
                  <strong>Failures:</strong>
                  <ul className="list-disc pl-5">
                    {done.write_failures.map((f, i) => (
                      <li key={i}>
                        {f.tab}!{f.range} — {f.error}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
        <footer className="px-5 py-3 border-t border-beco-line flex justify-end gap-2">
          <button onClick={onClose} className="border border-beco-line rounded px-3 py-1 text-sm">
            {done ? "Done" : "Cancel"}
          </button>
          {diff && !done && (
            <button
              disabled={pushing}
              onClick={async () => {
                setPushing(true);
                try {
                  const res = await api.push(quarter);
                  setDone(res);
                } catch (e) {
                  setErr(String(e));
                } finally {
                  setPushing(false);
                }
              }}
              className="bg-beco-accent text-white rounded px-3 py-1 text-sm disabled:opacity-50"
            >
              {pushing ? "Pushing…" : "Confirm push"}
            </button>
          )}
        </footer>
      </div>
    </div>
  );
}

function DiffTable({ diff }: { diff: PushResponse }) {
  const rows: { table: string; tab: string; a1: string; oldV: unknown; newV: unknown }[] = [];
  for (const t of diff.diffs) {
    for (const c of t.cells) {
      rows.push({ table: t.table_key, tab: c.tab, a1: c.a1, oldV: c.old, newV: c.new });
    }
  }
  if (rows.length === 0)
    return <div className="text-sm text-beco-muted">No cells will change. (Idempotent.)</div>;
  return (
    <table className="w-full text-xs">
      <thead className="text-left text-beco-muted">
        <tr>
          <th className="py-1 pr-2">Table</th>
          <th className="py-1 pr-2">Tab</th>
          <th className="py-1 pr-2">Cell</th>
          <th className="py-1 pr-2">Old</th>
          <th className="py-1 pr-2">New</th>
        </tr>
      </thead>
      <tbody>
        {rows.slice(0, 500).map((r, i) => (
          <tr key={i} className="border-t border-beco-line">
            <td className="py-0.5 pr-2 text-beco-muted">{r.table}</td>
            <td className="py-0.5 pr-2">{r.tab}</td>
            <td className="py-0.5 pr-2 font-mono">{r.a1}</td>
            <td className="py-0.5 pr-2 text-red-700">
              {r.oldV === null || r.oldV === "" ? "—" : String(r.oldV)}
            </td>
            <td className="py-0.5 pr-2 text-green-700">
              {r.newV === null || r.newV === "" ? "—" : String(r.newV)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
