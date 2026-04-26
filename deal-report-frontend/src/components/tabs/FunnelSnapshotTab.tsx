import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function FunnelSnapshotTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <DataTable table={payload.tables.funnel_snapshot_quarterly} />
      <DataTable table={payload.tables.funnel_snapshot_yearly} />
      <DataTable table={payload.tables.funnel_x_stage_quarterly} />
      <DataTable table={payload.tables.funnel_x_stage_yearly} />
      <DataTable table={payload.tables.funnel_x_source_quarterly} />
      <DataTable table={payload.tables.funnel_x_source_yearly} />
      <DataTable table={payload.tables.re_engagements_quarterly} />
    </>
  );
}
