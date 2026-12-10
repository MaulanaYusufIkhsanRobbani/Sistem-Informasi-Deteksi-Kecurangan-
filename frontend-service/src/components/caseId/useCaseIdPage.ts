import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertColor } from "@mui/material";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CaseIdDateRange,
  CaseIdFilterValues,
  buildCaseIdParams,
  buildCaseIdQueryKey,
  buildDateRange,
  createEmptyFilters,
  getDefaultDateRange,
  sortCaseRows,
  toExportRows,
} from "./caseIdShared";

export const CASE_ID_PAGE_SIZE = 15;

export type ShowNotification = (
  message: string,
  severity?: AlertColor,
) => void;

export interface CaseIdFiltersController {
  filters: CaseIdFilterValues;
  active: CaseIdFilterValues;
  hasSearched: boolean;
  page: number;
  pageSize: number;
  dateRange: CaseIdDateRange | null;
  patch: (patch: Partial<CaseIdFilterValues>) => void;
  search: () => void;
  reset: () => void;
  setPage: (page: number) => void;
}

export const useCaseIdFilters = (): CaseIdFiltersController => {
  const defaults = useMemo(getDefaultDateRange, []);
  const [filters, setFilters] = useState<CaseIdFilterValues>(() => ({
    ...createEmptyFilters(),
    startDate: defaults.startDate,
    startTime: "00:00",
    endDate: defaults.endDate,
    endTime: "23:59",
  }));
  const [active, setActive] = useState<CaseIdFilterValues>(() => ({
    ...createEmptyFilters(),
    startTime: "00:00",
    endTime: "23:59",
  }));
  const [hasSearched, setHasSearched] = useState(false);
  const [page, setPage] = useState(1);

  const patch = useCallback((values: Partial<CaseIdFilterValues>) => {
    setFilters((prev) => ({ ...prev, ...values }));
  }, []);

  const search = useCallback(() => {
    setActive((prev) => ({
      ...prev,
      ...filters,
      region: filters.region === "ALL" ? "" : filters.region,
    }));
    setHasSearched(true);
  }, [filters]);

  const reset = useCallback(() => {
    const range = getDefaultDateRange();
    setFilters({
      ...createEmptyFilters(),
      startDate: range.startDate,
      startTime: "00:00",
      endDate: range.endDate,
      endTime: "23:59",
    });
    setActive({
      ...createEmptyFilters(),
      startTime: "",
      endTime: "",
    });
    setHasSearched(false);
  }, []);

  // Cascade: when a parent filter is cleared, clear the dependent filters
  useEffect(() => {
    if (!filters.region) {
      patch({ area: "", branch: "", subBranch: "", outlet: "" });
    }
  }, [filters.region, patch]);

  useEffect(() => {
    if (!filters.area) {
      patch({ branch: "", subBranch: "", outlet: "" });
    }
  }, [filters.area, patch]);

  useEffect(() => {
    if (!filters.branch) {
      patch({ subBranch: "", outlet: "" });
    }
  }, [filters.branch, patch]);

  useEffect(() => {
    if (!filters.subBranch) {
      patch({ outlet: "" });
    }
  }, [filters.subBranch, patch]);

  useEffect(() => {
    setPage(1);
  }, [
    active.identifier,
    active.region,
    active.area,
    active.branch,
    active.subBranch,
    active.outlet,
    active.symptom,
    active.status,
  ]);

  const dateRange = useMemo(
    () => buildDateRange(active, hasSearched),
    [active, hasSearched],
  );

  return {
    filters,
    active,
    hasSearched,
    page,
    pageSize: CASE_ID_PAGE_SIZE,
    dateRange,
    patch,
    search,
    reset,
    setPage,
  };
};

export interface CaseIdPagination {
  isPageLoading: boolean;
  handlePageChange: (page: number) => void;
}

export const useCaseIdPagination = (
  totalPages: number | undefined,
  setPage: (page: number) => void,
): CaseIdPagination => {
  const [isPageLoading, setIsPageLoading] = useState(false);

  const handlePageChange = useCallback(
    (newPage: number) => {
      if (newPage >= 1 && newPage <= (totalPages ?? 0)) {
        setIsPageLoading(true);
        setTimeout(() => {
          setPage(newPage);
          setIsPageLoading(false);
        }, 1000);
      }
    },
    [totalPages, setPage],
  );

  return { isPageLoading, handlePageChange };
};

export interface CaseIdListConfig {
  active: CaseIdFilterValues;
  page: number;
  pageSize: number;
  hasSearched: boolean;
  dateRange: CaseIdDateRange | null;
  extraParams: Record<string, string | undefined>;
  extraKeyParts?: (string | number | null | undefined)[];
  subBranchParamName?: "sub_branch" | "sub_branch_nm";
  collectionKey: "customers" | "employees";
  fetchList: (params: Record<string, any>) => Promise<any>;
}

export const useCaseIdList = ({
  active,
  page,
  pageSize,
  hasSearched,
  dateRange,
  extraParams,
  extraKeyParts,
  subBranchParamName,
  collectionKey,
  fetchList,
}: CaseIdListConfig) => {
  const queryKey = useMemo(
    () =>
      buildCaseIdQueryKey({
        active,
        page,
        dateRange,
        hasSearched,
        extraKeyParts,
      }),
    [active, page, dateRange, hasSearched, extraKeyParts],
  );

  const query = useQuery({
    queryKey,
    queryFn: () => {
      if (!hasSearched || !dateRange) {
        return Promise.resolve({
          [collectionKey]: [],
          total_count: 0,
          total_pages: 0,
        });
      }
      const params = buildCaseIdParams({
        page,
        pageSize,
        active,
        dateRange,
        extraParams,
        subBranchParamName,
        nullStatusToken: "N/A",
        nullStatusFields: ["keterangan", "assignee", "update_time"],
      });
      return fetchList(params);
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  return { ...query, queryKey };
};

export interface CaseIdExportConfig {
  active: CaseIdFilterValues;
  hasSearched: boolean;
  dateRange: CaseIdDateRange | null;
  totalItems: number;
  extraParams: Record<string, string | undefined>;
  subBranchParamName?: "sub_branch" | "sub_branch_nm";
  collectionKey: "customers" | "employees";
  fetchList: (params: Record<string, any>) => Promise<any>;
  showNotification: ShowNotification;
}

export const useCaseIdExport = ({
  active,
  hasSearched,
  dateRange,
  totalItems,
  extraParams,
  subBranchParamName,
  collectionKey,
  fetchList,
  showNotification,
}: CaseIdExportConfig) => {
  const [isExporting, setIsExporting] = useState(false);

  const handleExport = useCallback(async () => {
    setIsExporting(true);
    try {
      const mod = await import("xlsx");
      const XLSX = mod.default || mod;

      if (!totalItems) {
        showNotification("Tidak ada data untuk diunduh!", "error");
        return;
      }

      if (!hasSearched || !dateRange) {
        alert("Silahkan klik Cari Terlebih Dahulu Untuk mengekspor data!");
        return;
      }

      const params = buildCaseIdParams({
        page: 1,
        pageSize: totalItems,
        active,
        dateRange,
        extraParams,
        subBranchParamName,
        nullStatusToken: "null",
        nullStatusFields: ["keterangan"],
      });

      const res = await fetchList(params);
      const rows = res?.[collectionKey] || res?.data?.[collectionKey] || [];

      if (rows.length === 0) {
        showNotification("Tidak ada data untuk diunduh!", "warning");
        return;
      }

      const ws = XLSX.utils.json_to_sheet(toExportRows(rows));
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Filtered Data");

      const now = new Date().toISOString().replaceAll(/[:.]/g, "-");
      XLSX.writeFile(wb, `CaseID_${totalItems}_Data_${now}.xlsx`);
    } catch (err) {
      console.error("Export failed:", err);
      showNotification("Gagal mengunduh data!", "error");
    } finally {
      setIsExporting(false);
    }
  }, [
    active,
    collectionKey,
    dateRange,
    extraParams,
    fetchList,
    hasSearched,
    showNotification,
    subBranchParamName,
    totalItems,
  ]);

  return { isExporting, handleExport };
};

export interface CaseIdMutationVariables {
  case_id: string;
  assignee: string;
  newStatus: string;
  keterangan?: string;
  showNotification?: boolean;
  currentStatus?: string;
  userRole?: string;
  userNiK?: string;
  logId?: string;
}

export interface CaseIdMutationConfig {
  queryKey: unknown[];
  collectionKey: "customers" | "employees";
  currentRole?: string;
  updateStatus: (variables: CaseIdMutationVariables) => Promise<any>;
  showNotification: ShowNotification;
  onStatusApplied?: (
    caseId: string,
    status: string,
    keterangan?: string,
  ) => void;
  onStatusFailed?: (caseId: string) => void;
  onRecentlyEdited?: (caseId: string) => void;
}

export const useCaseIdStatusMutation = ({
  queryKey,
  collectionKey,
  currentRole,
  updateStatus,
  showNotification,
  onStatusApplied,
  onStatusFailed,
  onRecentlyEdited,
}: CaseIdMutationConfig) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (variables: CaseIdMutationVariables) => updateStatus(variables),

    onSuccess: (response, variables) => {
      if (
        response?.responseCode === "4030000000" ||
        response?.data?.responseCode === "4030000000"
      ) {
        const errorMessage = `Role '${currentRole}' tidak diizinkan mengubah status dari '${variables.currentStatus}' ke '${variables.newStatus}'`;
        if (variables.showNotification !== false) {
          showNotification(errorMessage, "error");
        }
        return;
      }

      const serverStatus =
        response?.data?.data?.new_status ??
        response?.data?.new_status ??
        variables.newStatus;

      onStatusApplied?.(variables.case_id, serverStatus, variables.keterangan);

      queryClient.setQueryData(queryKey, (old: any) => {
        const rows = old?.data?.[collectionKey] ?? old?.[collectionKey];
        if (!old || !Array.isArray(rows)) return old;
        const updatedRows = rows.map((row: any) =>
          row.case_id === variables.case_id
            ? {
                ...row,
                status: serverStatus,
                keterangan: variables.keterangan ?? row.keterangan,
                log_id: variables.logId || response.log_id || row.log_id,
              }
            : row,
        );
        return {
          ...old,
          data: { ...old.data, [collectionKey]: updatedRows },
          [collectionKey]: updatedRows,
        };
      });

      queryClient.invalidateQueries({
        queryKey: ["customers", "dashboard"],
        exact: false,
      });

      onRecentlyEdited?.(variables.case_id);

      if (variables.showNotification !== false) {
        const message =
          response?.data?.message ||
          response?.message ||
          "Status berhasil diperbarui";
        showNotification(message, "success");
      }
    },

    onError: (err: any, variables) => {
      onStatusFailed?.(variables.case_id);

      if (variables.showNotification !== false) {
        const errorMessage =
          err?.message || "Terjadi kesalahan saat memperbarui status";
        showNotification(errorMessage, "error");
      }
    },
  });
};

export const useCaseIdSortedRows = (
  rows: any[],
  flags: Record<string, string>,
  recentlyEditedCaseId: string | null,
) =>
  useMemo(
    () => sortCaseRows(rows, flags, recentlyEditedCaseId),
    [rows, flags, recentlyEditedCaseId],
  );

export interface BusinessFilterOptions {
  areas: any[];
  branches: any[];
  subBranches: any[];
}

export const useBusinessFilterOptions = (
  businessFilters: any,
  region: string,
  area: string,
  branch: string,
): BusinessFilterOptions => {
  const areas = useMemo(() => {
    if (!businessFilters?.regions || !region) return [];
    const currentRegion = businessFilters.regions.find(
      (item: any) => item.region === region,
    );
    return currentRegion?.areas || [];
  }, [businessFilters, region]);

  const branches = useMemo(() => {
    if (!areas.length || !area) return [];
    const currentArea = areas.find((item: any) => item.area === area);
    return currentArea?.branches || [];
  }, [areas, area]);

  const subBranches = useMemo(() => {
    if (!branches.length || !branch) return [];
    const currentBranch = branches.find((item: any) => item.branch === branch);
    return currentBranch?.sub_branches || [];
  }, [branches, branch]);

  return { areas, branches, subBranches };
};
