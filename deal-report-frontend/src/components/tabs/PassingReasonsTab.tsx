import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function PassingReasonsTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <DataTable table={payload.tables.passing_reasons_quarterly} />
      <DataTable table={payload.tables.passing_reasons_yearly} />
    </>
  );
}
