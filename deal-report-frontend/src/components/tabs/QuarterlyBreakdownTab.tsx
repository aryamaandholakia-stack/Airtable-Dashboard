import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function QuarterlyBreakdownTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <DataTable table={payload.tables.quarterly_breakdown} />
      <DataTable table={payload.tables.yearly_breakdown} />
    </>
  );
}
