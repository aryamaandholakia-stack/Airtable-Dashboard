import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function BecoTargetTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <p className="text-sm text-beco-muted mb-3">
        BECO Target column is manually maintained. The dashboard reads it from the Sheet
        but never overwrites it on push.
      </p>
      <DataTable table={payload.tables.beco_target_quarterly} />
    </>
  );
}
