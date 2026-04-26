import type { ReportPayload } from "../../api/types";
import DataTable from "../DataTable";

export default function GeographyTab({ payload }: { payload: ReportPayload }) {
  return <DataTable table={payload.tables.geography_noteworthy_quarterly} />;
}
