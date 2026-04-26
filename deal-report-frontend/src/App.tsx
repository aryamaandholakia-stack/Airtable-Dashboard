import { useEffect, useState } from "react";
import { api, ApiError } from "./api/client";
import type { ReportPayload } from "./api/types";
import DataFreshnessPanel from "./components/DataFreshnessPanel";
import DiffModal from "./components/DiffModal";
import FilterBar from "./components/FilterBar";
import TopBar from "./components/TopBar";
import BecoTargetTab from "./components/tabs/BecoTargetTab";
import DiagnosticsTab from "./components/tabs/DiagnosticsTab";
import FunnelSnapshotTab from "./components/tabs/FunnelSnapshotTab";
import GeographyTab from "./components/tabs/GeographyTab";
import InvestmentStageTab from "./components/tabs/InvestmentStageTab";
import OffTargetTab from "./components/tabs/OffTargetTab";
import PassingReasonsTab from "./components/tabs/PassingReasonsTab";
import QuarterlyBreakdownTab from "./components/tabs/QuarterlyBreakdownTab";
import SourceOfDiscoveryTab from "./components/tabs/SourceOfDiscoveryTab";
import { AuthProvider, useAuth } from "./lib/auth";
import { listQuarters } from "./lib/quarters";

const TABS = [
  { id: "quarterly", label: "Quarterly Breakdown" },
  { id: "funnel", label: "Funnel Snapshot" },
  { id: "reasons", label: "Passing Reasons" },
  { id: "stage", label: "Investment Stage" },
  { id: "source", label: "Source of Discovery" },
  { id: "geo", label: "Geography" },
  { id: "becotarget", label: "BECO Target" },
  { id: "offtarget", label: "Off-Target Deals" },
  { id: "diag", label: "Diagnostics" },
] as const;
type TabId = (typeof TABS)[number]["id"];

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}

function Shell() {
  const { me, loading, loginHref } = useAuth();
  if (loading) return <p className="p-6 text-beco-muted">Loading…</p>;
  if (!me)
    return (
      <div className="p-6 max-w-md mx-auto mt-20 text-center">
        <h1 className="text-lg font-semibold mb-2">BECO Deal Sourcing Report</h1>
        <p className="text-beco-muted mb-6">Sign in with your @becocapital.com account.</p>
        <a
          href={loginHref}
          className="inline-block bg-beco-accent text-white rounded px-4 py-2"
        >
          Sign in with Google
        </a>
      </div>
    );
  return <Dashboard />;
}

function Dashboard() {
  const [quarter, setQuarter] = useState<string>(() => listQuarters()[0]);
  const [tab, setTab] = useState<TabId>("quarterly");
  const [payload, setPayload] = useState<ReportPayload | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [pushOpen, setPushOpen] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = async (fresh = false) => {
    setRefreshing(true);
    setErr(null);
    try {
      setPayload(await api.data(quarter, fresh));
    } catch (e) {
      if (e instanceof ApiError) setErr(`${e.status}: ${e.message}`);
      else setErr(String(e));
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    void load(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [quarter]);

  return (
    <div className="min-h-screen flex flex-col">
      <TopBar />
      <FilterBar
        quarter={quarter}
        onQuarter={setQuarter}
        fetchedAt={payload?.summary.fetched_at ?? null}
        refreshing={refreshing}
        onRefresh={() => void load(true)}
        onPushClick={() => setPushOpen(true)}
      />
      {payload && <DataFreshnessPanel summary={payload.summary} />}

      <nav className="border-b border-beco-line">
        <div className="mx-auto max-w-[1400px] px-6 flex gap-6 text-sm">
          {TABS.map((t) => (
            <button
              key={t.id}
              className={
                "py-3 -mb-px border-b-2 " +
                (tab === t.id
                  ? "border-beco-accent font-medium"
                  : "border-transparent text-beco-muted hover:text-beco-ink")
              }
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>
      </nav>

      <main className="mx-auto max-w-[1400px] px-6 py-6 w-full">
        {err && <div className="text-red-700 mb-4">{err}</div>}
        {!payload && <p className="text-beco-muted">Loading…</p>}
        {payload && tab === "quarterly" && <QuarterlyBreakdownTab payload={payload} />}
        {payload && tab === "funnel" && <FunnelSnapshotTab payload={payload} />}
        {payload && tab === "reasons" && <PassingReasonsTab payload={payload} />}
        {payload && tab === "stage" && <InvestmentStageTab payload={payload} />}
        {payload && tab === "source" && <SourceOfDiscoveryTab payload={payload} />}
        {payload && tab === "geo" && <GeographyTab payload={payload} />}
        {payload && tab === "becotarget" && <BecoTargetTab payload={payload} />}
        {payload && tab === "offtarget" && <OffTargetTab payload={payload} />}
        {tab === "diag" && <DiagnosticsTab />}
      </main>

      <DiffModal quarter={quarter} open={pushOpen} onClose={() => setPushOpen(false)} />
    </div>
  );
}
