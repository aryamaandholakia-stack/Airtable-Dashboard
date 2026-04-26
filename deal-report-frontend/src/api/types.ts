export type Role = "viewer" | "writer";

export interface Me {
  email: string;
  role: Role;
}

export interface FetchSummary {
  total_fetched: number;
  total_included: number;
  excluded_growth: number;
  excluded_blank_vintage: number;
  excluded_records: { id: string; name: string; quarter_seen: string | null; reason: string }[];
  fetched_at: string;
  cache_hit: boolean;
}

export interface TableData {
  key: string;
  title: string;
  headers: string[];
  rows: (string | number | null)[][];
  preserved_columns: string[];
}

export interface ReportPayload {
  quarter: string;
  user: Me;
  summary: FetchSummary;
  tables: Record<string, TableData>;
}

export interface CellDiff {
  tab: string;
  a1: string;
  old: unknown;
  new: unknown;
  preserved: boolean;
}

export interface TableDiffResponse {
  table_key: string;
  tab: string;
  range: string;
  changed: number;
  preserved: number;
  cells: CellDiff[];
}

export interface PushResponse {
  quarter: string;
  user: string;
  dry_run: boolean;
  unmapped: string[];
  diffs: TableDiffResponse[];
  total_changed: number;
  total_preserved: number;
  writes?: { tab: string; range: string; ok: boolean; error?: string }[];
  write_failures?: { tab: string; range: string; ok: boolean; error?: string }[];
}

export interface DiagnosticsResponse {
  summary: {
    total_fetched: number;
    total_included: number;
    excluded_growth: number;
    excluded_blank_vintage: number;
  };
  excluded_records: { id: string; name: string; quarter_seen: string | null; reason: string }[];
  issues: { deal_id: string; deal_name: string; kind: string; detail: string }[];
}

export interface HistoryResponse {
  history: {
    ts: string;
    user: string;
    quarter: string;
    sections: string[];
    total_changed: number;
    total_preserved: number;
    failures: { tab: string; range: string; ok: boolean; error?: string }[];
  }[];
}
