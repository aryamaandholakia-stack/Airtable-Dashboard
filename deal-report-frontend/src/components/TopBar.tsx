import { useAuth } from "../lib/auth";

export default function TopBar() {
  const { me, logout } = useAuth();
  return (
    <header className="sticky top-0 z-30 bg-white border-b border-beco-line">
      <div className="mx-auto max-w-[1400px] px-6 h-14 flex items-center gap-4">
        <div className="font-semibold tracking-tight">BECO</div>
        <div className="text-beco-muted">|</div>
        <h1 className="text-sm font-medium">Deal Sourcing Quarterly Report</h1>
        <div className="ml-auto flex items-center gap-3 text-sm">
          {me ? (
            <>
              <span className="text-beco-muted">{me.email}</span>
              <span className="text-xs px-2 py-0.5 rounded-full border border-beco-line uppercase tracking-wide">
                {me.role}
              </span>
              <button
                className="text-beco-muted hover:text-beco-ink underline-offset-4 hover:underline"
                onClick={() => void logout()}
              >
                Sign out
              </button>
            </>
          ) : null}
        </div>
      </div>
    </header>
  );
}
