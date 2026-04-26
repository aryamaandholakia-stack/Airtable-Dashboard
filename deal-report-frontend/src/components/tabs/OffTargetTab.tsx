import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function OffTargetTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <p className="text-sm text-beco-muted mb-3">
        Deals where Target Valuation is more than 25% above or below the BECO Target for that
        stage.
      </p>
      <DataTable table={payload.tables.off_target_deals} />
    </>
  );
}
