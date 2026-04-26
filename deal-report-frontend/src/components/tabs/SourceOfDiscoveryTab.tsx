import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function SourceOfDiscoveryTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <DataTable table={payload.tables.source_breakdown_quarterly} />
      <DataTable table={payload.tables.source_breakdown_yearly} />
      <DataTable table={payload.tables.source_noteworthy_quarterly} />
      <DataTable table={payload.tables.source_noteworthy_yearly} />
    </>
  );
}
