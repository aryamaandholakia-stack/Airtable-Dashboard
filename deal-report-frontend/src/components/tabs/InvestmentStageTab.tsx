import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function InvestmentStageTab({ payload }: { payload: ReportPayload }) {
  return (
    <>
      <DataTable table={payload.tables.investment_stage_quarterly} />
      <DataTable table={payload.tables.investment_stage_yearly} />
    </>
  );
}
