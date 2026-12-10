import { CaseHistoryEntry, getStatusIndex } from "../CaseIdConstants";

export const CASE_STATUS_OPTIONS = [
  "open",
  "on progress",
  "eskalasi",
  "non fraud",
  "fraud",
  "done",
];

export const ASSIGNEE_OPTIONS = [
  "Kanwil Medan",
  "Kanwil Pekanbaru",
  "Kanwil Palembang",
  "Kanwil Balikpapan",
  "Kanwil Manado",
  "Kanwil Makassar",
  "Kanwil Denpasar",
  "Kanwil Jakarta 1",
  "Kanwil Jakarta 2",
  "Kanwil Bandung",
  "Kanwil Semarang",
  "Kanwil Surabaya",
];

export const DOCUMENT_REQUIRED_STATUSES = ["done", "eskalasi"];

export const HISTORY_COLUMNS: { key: keyof CaseHistoryEntry; label: string }[] = [
  { key: "update_time", label: "Waktu Pembaruan" },
  { key: "old_assignee", label: "Assignee Lama" },
  { key: "old_status", label: "Status Lama" },
  { key: "old_keterangan", label: "Keterangan Lama" },
  { key: "updated_by", label: "Diperbarui Oleh" },
  { key: "new_assignee", label: "Assignee Baru" },
  { key: "new_status", label: "Status Baru" },
  { key: "new_keterangan", label: "Keterangan Baru" },
  { key: "log_id", label: "Dokumen" },
];

export const historyHeaderSx = {
  fontWeight: "bold",
  backgroundColor: "#f5f5f5",
};

export const historyCellSx = { fontSize: "0.825rem" };

export interface CaseIdFilterValues {
  identifier: string;
  symptom: string;
  status: string;
  region: string;
  area: string;
  branch: string;
  subBranch: string;
  outlet: string;
  startDate: string;
  startTime: string;
  endDate: string;
  endTime: string;
}

export interface CaseIdDateRange {
  start: Date;
  end: Date;
}

export const toDateInputValue = (date: Date) =>
  date.toISOString().split("T")[0];

export const getDefaultDateRange = () => {
  const today = new Date();
  const thirtyDaysAgo = new Date(today);
  thirtyDaysAgo.setDate(today.getDate() - 30);
  return {
    startDate: toDateInputValue(thirtyDaysAgo),
    endDate: toDateInputValue(today),
  };
};

export const createEmptyFilters = (): CaseIdFilterValues => ({
  identifier: "",
  symptom: "",
  status: "",
  region: "",
  area: "",
  branch: "",
  subBranch: "",
  outlet: "",
  startDate: "",
  startTime: "",
  endDate: "",
  endTime: "",
});

export const buildDateRange = (
  active: CaseIdFilterValues,
  hasSearched: boolean,
): CaseIdDateRange | null => {
  if (!active.startDate || !active.endDate || !hasSearched) return null;
  return {
    start: new Date(`${active.startDate}T${active.startTime}:00.000Z`),
    end: new Date(`${active.endDate}T${active.endTime}:59.999Z`),
  };
};

export const requiresDocument = (status?: string | null) =>
  DOCUMENT_REQUIRED_STATUSES.includes((status ?? "").toLowerCase());

interface ParamsInput {
  page: number;
  pageSize: number;
  caseId?: string;
  active: CaseIdFilterValues;
  dateRange: CaseIdDateRange | null;
  extraParams?: Record<string, string | undefined>;
  subBranchParamName?: "sub_branch" | "sub_branch_nm";
  nullStatusToken: "null" | "N/A";
  nullStatusFields: string[];
}

export const buildCaseIdParams = ({
  page,
  pageSize,
  caseId,
  active,
  dateRange,
  extraParams = {},
  subBranchParamName = "sub_branch",
  nullStatusToken,
  nullStatusFields,
}: ParamsInput): Record<string, any> => {
  const params: Record<string, any> = {
    page,
    page_size: pageSize,
  };

  if (caseId) params.case_id = caseId;

  Object.entries(extraParams).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      params[key] = value;
    }
  });

  const filterParams = {
    symptoms: active.symptom,
    region: active.region,
    area: active.area,
    branch: active.branch,
    [subBranchParamName]: active.subBranch,
    outlet: active.outlet,
    start_date: dateRange?.start.toISOString(),
    end_date: dateRange?.end.toISOString(),
  };

  Object.entries(filterParams).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      params[key] = value;
    }
  });

  if (active.status === nullStatusToken) {
    params.status = null;
    nullStatusFields.forEach((field) => {
      params[field] = null;
    });
  } else if (active.status !== undefined && active.status !== null && active.status !== "") {
    params.status = active.status;
  }

  return params;
};

export const buildCaseIdQueryKey = ({
  active,
  page,
  dateRange,
  hasSearched,
  extraKeyParts = [],
}: {
  active: CaseIdFilterValues;
  page: number;
  dateRange: CaseIdDateRange | null;
  hasSearched: boolean;
  extraKeyParts?: (string | number | null | undefined)[];
}) =>
  [
    "customers",
    "dashboard",
    ...extraKeyParts,
    active.identifier,
    active.region,
    active.area,
    active.branch,
    active.subBranch,
    active.outlet,
    active.symptom,
    active.status,
    page,
    dateRange,
    hasSearched,
  ];

export const sortCaseRows = (
  list: any[],
  flags: Record<string, string>,
  recentlyEditedCaseId: string | null,
) => {
  if (!list) return [];
  return [...list].sort((a, b) => {
    const isEditedA = a.case_id === recentlyEditedCaseId;
    const isEditedB = b.case_id === recentlyEditedCaseId;
    if (isEditedA && !isEditedB) return -1;
    if (!isEditedA && isEditedB) return 1;
    const statusA = flags[a.case_id] ?? a.status ?? "null";
    const statusB = flags[b.case_id] ?? b.status ?? "null";
    const statusDiff = getStatusIndex(statusA) - getStatusIndex(statusB);
    if (statusDiff !== 0) return statusDiff;

    const dateA = new Date(a.detection_date || 0).getTime();
    const dateB = new Date(b.detection_date || 0).getTime();
    return dateB - dateA;
  });
};

export const toExportRows = (rows: any[]) =>
  rows.map((row: any) => ({
    "Case ID": row.case_id || "",
    CIF: row.cif || "",
    Symptoms: Array.isArray(row.symptoms)
      ? row.symptoms.join(", ")
      : row.symptoms || "",
    "Tanggal Deteksi": row.detection_date
      ? new Date(row.detection_date).toLocaleDateString("id-ID")
      : "",
    Status: row.status || "",
    Keterangan: row.keterangan || "",
  }));
