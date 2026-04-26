import { useAuth } from "../lib/auth";
import { listQuarters } from "../lib/quarters";

interface Props {
  quarter: string;
  onQuarter: (q: string) => void;
  fetchedAt: string | null;
  refreshing: boolean;
  onRefresh: () => void;
  onPushClick: () => void;
}

export default function FilterBar({
  quarter,
  onQuarter,
  fetchedAt,
  refreshing,
  onRefresh,
  onPushClick,
}: Props) {
  const { me } = useAuth();
  const quarters = listQuarters();
  return (
    <div className="sticky top-14 z-20 bg-white border-b border-beco-line">
      <div className="mx-auto max-w-[1400px] px-6 h-12 flex items-center gap-4 text-sm">
        <label className="flex items-center gap-2">
          <span className="text-beco-muted">Quarter</span>
          <select
            className="border border-beco-line rounded px-2 py-1"
            value={quarter}
            onChange={(e) => onQuarter(e.target.value)}
          >
            {quarters.map((q) => (
              <option key={q} value={q}>
                {q}
              </option>
            ))}
          </select>
        </label>
        <button
          className="border border-beco-line rounded px-3 py-1 hover:bg-gray-50 disabled:opacity-50"
          onClick={onRefresh}
          disabled={refreshing}
        >
          {refreshing ? "Refreshing…" : "Refresh data"}
        </button>
        <span className="text-beco-muted text-xs">
          {fetchedAt ? `Last refreshed ${new Date(fetchedAt).toLocaleString()}` : "—"}
        </span>
        <div className="ml-auto">
          {me?.role === "writer" ? (
            <button
              className="bg-beco-accent text-white rounded px-3 py-1 hover:bg-blue-900"
              onClick={onPushClick}
            >
              Push to Sheet…
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
