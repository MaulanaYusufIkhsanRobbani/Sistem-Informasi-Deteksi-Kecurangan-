import React, { useState, useEffect, useCallback, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../contexts/AuthContext";
import {
  useInlineNotification,
} from "../../components/Inline";
import { Typography, AlertColor } from "@mui/material";

export interface DashboardApi {
  getUsersAll: () => Promise<any>;
  getBusinessFilters: (params: string) => Promise<any>;
  getSymptomList?: () => Promise<any>;
  getEmployeeSymptomList?: () => Promise<any>;
  getCustomers?: (params: any) => Promise<any>;
  getEmployeeData?: (params: any) => Promise<any>;
  getDistinctCounts?: (params: any) => Promise<any>;
  getCustomerDetail: (cif: string) => Promise<any>;
  getExplainer?: (cif: string) => Promise<any>;
  getExplainerEmployees?: (nik_pendek: string) => Promise<any>;
  getDocumentUrl?: (case_id: string, logId?: string) => Promise<any>;
  uploadDocument?: (file: File, caseId: string) => Promise<any>;
  getCaseHistory?: (caseId: string) => Promise<any>;
  getEmployeesCaseHistory?: (caseId: string) => Promise<any>;
  updateCaseId?: (
    case_id: string,
    newStatus: string,
    keterangan: string,
    assignee: string,
    userRole?: string,
    userNiK?: string,
    logId?: string,
  ) => Promise<any>;
  updateEmployeesCaseId?: (
    case_id: string,
    newStatus: string,
    keterangan: string,
    assignee: string,
    userRole?: string,
    userNiK?: string,
    logId?: string,
  ) => Promise<any>;
}

export interface UseDashboardCoreProps {
  api: DashboardApi;
  useEmployeeApi?: boolean;
  identifierLabel?: string;
  showStatCards?: boolean;
}

export interface UseDashboardCoreReturn {
  startDate: string;
  setStartDate: (val: string) => void;
  startTime: string;
  setStartTime: (val: string) => void;
  endDate: string;
  setEndDate: (val: string) => void;
  endTime: string;
  setEndTime: (val: string) => void;
  activeStartDate: string;
  setActiveStartDate: (val: string) => void;
  activeStartTime: string;
  setActiveStartTime: (val: string) => void;
  activeEndDate: string;
  setActiveEndDate: (val: string) => void;
  activeEndTime: string;
  setActiveEndTime: (val: string) => void;
  dateTimeAlert: string;
  setDateTimeAlert: (val: string) => void;
  isDateRangeValid: boolean;
  setIsDateRangeValid: (val: boolean) => void;
  hasSearched: boolean;
  setHasSearched: (val: boolean) => void;
  selectedRegion: string;
  setSelectedRegion: (val: string) => void;
  selectedArea: string;
  setSelectedArea: (val: string) => void;
  selectedBranch: string;
  setSelectedBranch: (val: string) => void;
  selectedSubBranch: string;
  setSelectedSubBranch: (val: string) => void;
  selectedOutlet: string;
  setSelectedOutlet: (val: string) => void;
  selectedBranchCode: string;
  setSelectedBranchCode: (val: string) => void;
  selectedSymptom: string;
  setSelectedSymptom: (val: string) => void;
  selectedTingkatRisiko: string;
  setSelectedTingkatRisiko: (val: string) => void;
  selectedAlertSource: string;
  setSelectedAlertSource: (val: string) => void;
  activeCif: string;
  setActiveCif: (val: string) => void;
  activeRegion: string;
  setActiveRegion: (val: string) => void;
  activeArea: string;
  setActiveArea: (val: string) => void;
  activeBranch: string;
  setActiveBranch: (val: string) => void;
  activeSubBranch: string;
  setActiveSubBranch: (val: string) => void;
  activeOutlet: string;
  setActiveOutlet: (val: string) => void;
  activeBranchCode: string;
  setActiveBranchCode: (val: string) => void;
  activeSymptom: string;
  setActiveSymptom: (val: string) => void;
  activeTingkatRisiko: string;
  setActiveTingkatRisiko: (val: string) => void;
  activeAlertSource: string;
  setActiveAlertSource: (val: string) => void;
  cif: string;
  setCif: (val: string) => void;
  page: number;
  setPage: (val: number) => void;
  pageSize: number;
  dateRange: any;
  businessFilters: any;
  filteredAreas: any[];
  filteredBranches: any[];
  filteredSubBranches: any[];
  distinctCounts: any;
  isLoadingDistinctCounts: boolean;
  customerSymptomList: any;
  employeeSymptomList: any;
  listData: any;
  listError: any;
  listRefetch: () => void;
  isLoadingCustomers: boolean;
  totalItems: number;
  totalPages: number;
  regionError: boolean;
  setRegionError: (val: boolean) => void;
  flags: Record<string, string>;
  setFlags: (val: Record<string, string>) => void;
  handlePageChange: (newPage: number) => void;
  handleExport: () => Promise<void>;
  formatDate: (dateString?: string) => string;
  emptyState: React.ReactNode;
  notification: any;
  showNotification: (message: string, severity: AlertColor) => void;
  hideNotification: () => void;
  isLoading: boolean;
  setIsLoading: (val: boolean) => void;
  isPageLoading: boolean;
  setIsPageLoading: (val: boolean) => void;
  showStatCards: boolean;
}

export const getDefaultDateRange = (): {
  startDate: string;
  endDate: string;
} => {
  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  const formatDate = (date: Date) => date.toISOString().split("T")[0];
  return { startDate: formatDate(yesterday), endDate: formatDate(today) };
};

export const useDashboardCore = ({
  api,
  useEmployeeApi = false,
  identifierLabel = "CIF",
  showStatCards = true,
}: UseDashboardCoreProps): UseDashboardCoreReturn => {
  const [page, setPage] = useState(1);
  const [pageSize] = useState(15);
  const [isLoading, setIsLoading] = useState(false);
  const [isPageLoading, setIsPageLoading] = useState(false);
  const { notification, showNotification, hideNotification } =
    useInlineNotification();
  const { user } = useAuth();
  const nik = user?.nik ?? "";

  const defaultDates = getDefaultDateRange();

  const [startDate, setStartDate] = useState(defaultDates.startDate);
  const [startTime, setStartTime] = useState("00:00");
  const [endDate, setEndDate] = useState(defaultDates.endDate);
  const [endTime, setEndTime] = useState("23:59");
  const [activeStartDate, setActiveStartDate] = useState<string>("");
  const [activeStartTime, setActiveStartTime] = useState<string>("00:00");
  const [activeEndDate, setActiveEndDate] = useState<string>("");
  const [activeEndTime, setActiveEndTime] = useState<string>("23:59");
  const [dateTimeAlert, setDateTimeAlert] = useState("");
  const [isDateRangeValid, setIsDateRangeValid] = useState(true);
  const [hasSearched, setHasSearched] = useState(false);
  const [regionError, setRegionError] = useState(false);
  const [selectedRegion, setSelectedRegion] = useState("");
  const [selectedArea, setSelectedArea] = useState("");
  const [selectedBranch, setSelectedBranch] = useState("");
  const [selectedSubBranch, setSelectedSubBranch] = useState("");
  const [selectedOutlet, setSelectedOutlet] = useState("");
  const [selectedBranchCode, setSelectedBranchCode] = useState("");
  const [selectedSymptom, setSelectedSymptom] = useState("");
  const [selectedTingkatRisiko, setSelectedTingkatRisiko] = useState("");
  const [selectedAlertSource, setSelectedAlertSource] = useState("");
  const [activeCif, setActiveCif] = useState("");
  const [activeRegion, setActiveRegion] = useState("");
  const [activeArea, setActiveArea] = useState("");
  const [activeBranch, setActiveBranch] = useState("");
  const [activeSubBranch, setActiveSubBranch] = useState("");
  const [activeOutlet, setActiveOutlet] = useState("");
  const [activeBranchCode, setActiveBranchCode] = useState("");
  const [activeSymptom, setActiveSymptom] = useState("");
  const [activeTingkatRisiko, setActiveTingkatRisiko] = useState("");
  const [activeAlertSource, setActiveAlertSource] = useState("");
  const [cif, setCif] = useState("");
  const [flags, setFlags] = useState<Record<string, string>>({});

  const dateRange = useMemo(() => {
    if (!activeStartDate || !activeEndDate || !hasSearched) return null;
    const startDateTime = new Date(
      `${activeStartDate}T${activeStartTime}:00.000Z`,
    );
    const endDateTime = new Date(`${activeEndDate}T${activeEndTime}:59.999Z`);
    return { start: startDateTime, end: endDateTime };
  }, [activeStartDate, activeStartTime, activeEndDate, activeEndTime, hasSearched]);

  const { data: businessFilters } = useQuery({
    queryKey: ["business-filters", nik],
    queryFn: () => api.getBusinessFilters(`nik=${nik}`),
    staleTime: 30 * 60 * 1000,
    enabled: !!nik,
  });

  const filteredAreas = useMemo(() => {
    if (!businessFilters?.regions || !selectedRegion) return [];
    const currentRegion = businessFilters.regions.find(
      (item: any) => item.region === selectedRegion,
    );
    return currentRegion?.areas || [];
  }, [businessFilters, selectedRegion]);

  const filteredBranches = useMemo(() => {
    if (!filteredAreas || !selectedArea) return [];
    const currentArea = filteredAreas.find(
      (item: any) => item.area === selectedArea,
    );
    return currentArea?.branches || [];
  }, [filteredAreas, selectedArea]);

  const filteredSubBranches = useMemo(() => {
    if (!filteredBranches || !selectedBranch) return [];
    const currentBranch = filteredBranches.find(
      (item: any) => item.branch === selectedBranch,
    );
    return currentBranch?.sub_branches || [];
  }, [filteredBranches, selectedBranch]);

  const { data: distinctCounts, isLoading: isLoadingDistinctCounts } = useQuery({
    queryKey: ["distinct-counts", dateRange, activeRegion, activeArea, activeBranch, activeSubBranch, activeOutlet, activeBranchCode, activeSymptom, activeTingkatRisiko,activeAlertSource, activeCif],
    queryFn: () => {
      const params = {
        startDate: dateRange?.start.toISOString(),
        endDate: dateRange?.end.toISOString(),
        symptoms: activeSymptom || undefined,
        branch_code: activeBranchCode || undefined,
        area: activeArea || undefined,
        region: activeRegion || undefined,
        branch: activeBranch || undefined,
        sub_branch: activeSubBranch || undefined,
        outlet: activeOutlet || undefined,
        tingkat_risiko: activeTingkatRisiko || undefined,
        alert_source: activeAlertSource || undefined,
        jumlah_symptoms: undefined,
        cif: activeCif || undefined,
      };
      return api.getDistinctCounts!(params);
    },
    enabled: hasSearched && showStatCards,
    staleTime: 5 * 60 * 1000,
  });

  const { data: customerSymptomList } = useQuery({
    queryKey: ["symptom-list-customer"],
    queryFn: api.getSymptomList!,
    staleTime: 30 * 60 * 1000,
    enabled: !!api.getSymptomList,
  });

  const { data: employeeSymptomList } = useQuery({
    queryKey: ["symptom-list-employee"],
    queryFn: api.getEmployeeSymptomList!,
    staleTime: 30 * 60 * 1000,
    enabled: !!api.getEmployeeSymptomList,
  });

  const {
    data: listData,
    error: listError,
    refetch: listRefetch,
    isLoading: isLoadingCustomers,
  } = useQuery({
    queryKey: [
      "customers",
      "dashboard",
      activeCif,
      activeRegion,
      activeArea,
      activeBranch,
      activeSubBranch,
      activeOutlet,
      activeBranchCode,
      activeSymptom,
      activeTingkatRisiko,
      activeAlertSource,
      dateRange,
    ],
    queryFn: () => {
      const params: any = {
        page: page,
        page_size: pageSize,
        [useEmployeeApi ? "nik_pendek" : "cif"]: activeCif || undefined,
        region: activeRegion || undefined,
        area: activeArea || undefined,
        branch: activeBranch || undefined,
        sub_branch: activeSubBranch || undefined,
        outlet: activeOutlet || undefined,
        branch_code: activeBranchCode || undefined,
        symptoms: activeSymptom || undefined,
        tingkat_risiko: activeTingkatRisiko || undefined,
        alert_source: activeAlertSource || undefined,
        start_date: dateRange?.start.toISOString(),
        end_date: dateRange?.end.toISOString(),
      };
      return useEmployeeApi
        ? api.getEmployeeData!(params)
        : api.getCustomers!(params);
    },
    enabled: hasSearched,
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const totalItems = listData?.data?.total_count;
  const totalPages = listData?.data?.total_pages || 0;

  useEffect(() => {
    if (hasSearched) {
      listRefetch();
    }
  }, [page, activeCif, activeSymptom, hasSearched, listRefetch]);

  useEffect(() => {
    if (!selectedRegion) {
      setSelectedArea("");
      setSelectedBranch("");
      setSelectedSubBranch("");
      setSelectedOutlet("");
    }
  }, [selectedRegion]);

  useEffect(() => {
    if (!selectedArea) {
      setSelectedBranch("");
      setSelectedSubBranch("");
      setSelectedOutlet("");
    }
  }, [selectedArea]);

  useEffect(() => {
    if (!selectedBranch) {
      setSelectedSubBranch("");
      setSelectedOutlet("");
    }
  }, [selectedBranch]);

  useEffect(() => {
    if (!selectedSubBranch) {
      setSelectedOutlet("");
    }
  }, [selectedSubBranch]);

  useEffect(() => {
    setPage(1);
  }, [activeCif, activeRegion, activeArea, activeBranch, activeSubBranch, activeOutlet, activeBranchCode, activeSymptom, dateRange]);

  useEffect(() => {
    if (totalItems > 0) {
      setPage(1);
    }
  }, [totalItems]);

  const handlePageChange = useCallback(
    (newPage: number) => {
      if (newPage >= 1 && newPage <= totalPages) {
        setIsPageLoading(true);
        setTimeout(() => {
          setPage(newPage);
          setIsPageLoading(false);
        }, 1000);
      }
    },
    [totalPages],
  );

  const formatDate = useCallback((dateString?: string) => {
    if (!dateString) return "N/A";
    try {
      return new Date(dateString).toLocaleDateString("id-ID");
    } catch {
      return dateString;
    }
  }, []);

  const emptyState = hasSearched
    ? React.createElement(
        Typography,
        {
          variant: "body2",
          color: "text.secondary",
          align: "center",
          sx: { py: 4 },
        },
        "Data Tidak Ditemukan !!!",
      )
    : React.createElement(
        Typography,
        {
          variant: "body1",
          color: "text.secondary",
          align: "center",
          sx: { py: 8 },
        },
        "Silahkan Klik Cari Untuk Menampilkan Data !!!",
      );

  const handleExport = useCallback(async () => {
    setIsLoading(true);
    try {
      const mod = await import("xlsx");
      const XLSX = mod.default || mod;
      const totalItemsCount = listData?.data?.total_count || 0;
      if (!totalItemsCount) {
        showNotification("Tidak ada data untuk diunduh!", "error");
        setIsLoading(false);
        return;
      }
      const batchSize = 20000;
      const allCustomers: any[] = [];
      let currentPage = 1;
      let hasMoreData = true;
      while (hasMoreData) {
        const params: any = {
          page: currentPage,
          page_size: batchSize,
          [useEmployeeApi ? "nik_pendek" : "cif"]: activeCif || undefined,
          region: activeRegion || undefined,
          area: activeArea || undefined,
          branch: activeBranch || undefined,
          sub_branch: activeSubBranch || undefined,
          outlet: activeOutlet || undefined,
          branch_code: activeBranchCode || undefined,
          symptoms: activeSymptom || undefined,
          tingkat_risiko: activeTingkatRisiko || undefined,
          alert_source: activeAlertSource || undefined,
          start_date: dateRange?.start.toISOString(),
          end_date: dateRange?.end.toISOString(),
        };

       const res = useEmployeeApi
           ? await api.getEmployeeData!(params)
           : await api.getCustomers!(params);
        const items = res?.data?.customers ?? res?.data?.employees ?? res?.customers ?? [];
        allCustomers.push(...items);
        if (items.length < batchSize) {
          hasMoreData = false;
        } else {
          currentPage++;
        }
      }
      if (allCustomers.length === 0) {
        alert("Tidak ada data untuk diunduh!");
        setIsLoading(false);
        return;
      }
      const rows = allCustomers.map((c: any) => ({
        [identifierLabel]: c[useEmployeeApi ? "nik_pendek" : "cif"] || "",
        Symptoms: Array.isArray(c.symptoms) ? c.symptoms.join(", ") : c.symptoms || "",
        Cabang: c.branch_nm || "N/A",
        "Tingkat Risiko": c.tingkat_risiko || "N/A",
        "Tanggal Deteksi": c.detection_date
          ? new Date(c.detection_date).toLocaleDateString("id-ID")
          : "",
      }));
      const ws = XLSX.utils.json_to_sheet(rows);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Filtered Data");
      const now = new Date().toISOString().replaceAll(/[:.]/g, "-");
      XLSX.writeFile(wb, `${identifierLabel}_${allCustomers.length}_Data_${now}.xlsx`);
    } catch (err) {
      console.error("Export failed:", err);
      alert("Gagal mengunduh data!");
    } finally {
      setIsLoading(false);
    }
  }, [listData, api, useEmployeeApi, activeCif, activeSymptom, activeTingkatRisiko, activeAlertSource, activeRegion, activeArea, activeBranch, activeSubBranch, activeOutlet, activeBranchCode, dateRange, showNotification, identifierLabel]);

  return {
    startDate,
    setStartDate,
    startTime,
    setStartTime,
    endDate,
    setEndDate,
    endTime,
    setEndTime,
    activeStartDate,
    setActiveStartDate,
    activeStartTime,
    setActiveStartTime,
    activeEndDate,
    setActiveEndDate,
    activeEndTime,
    setActiveEndTime,
    dateTimeAlert,
    setDateTimeAlert,
    isDateRangeValid,
    setIsDateRangeValid,
    hasSearched,
    setHasSearched,
    selectedRegion,
    setSelectedRegion,
    selectedArea,
    setSelectedArea,
    selectedBranch,
    setSelectedBranch,
    selectedSubBranch,
    setSelectedSubBranch,
    selectedOutlet,
    setSelectedOutlet,
    selectedBranchCode,
    setSelectedBranchCode,
    selectedSymptom,
    setSelectedSymptom,
    selectedTingkatRisiko,
    setSelectedTingkatRisiko,
    selectedAlertSource,
    setSelectedAlertSource,
    activeCif,
    setActiveCif,
    activeRegion,
    setActiveRegion,
    activeArea,
    setActiveArea,
    activeBranch,
    setActiveBranch,
    activeSubBranch,
    setActiveSubBranch,
    activeOutlet,
    setActiveOutlet,
    activeBranchCode,
    setActiveBranchCode,
    activeSymptom,
    setActiveSymptom,
    activeTingkatRisiko,
    setActiveTingkatRisiko,
    activeAlertSource,
    setActiveAlertSource,
    cif,
    setCif,
    page,
    setPage,
    pageSize,
    dateRange,
    businessFilters,
    filteredAreas,
    filteredBranches,
    filteredSubBranches,
     distinctCounts,
    isLoadingDistinctCounts,
    customerSymptomList,
    employeeSymptomList,
    listData,
    listError,
    listRefetch,
    isLoadingCustomers,
    totalItems,
    totalPages,
    regionError,
    setRegionError,
    flags,
    setFlags,
    handlePageChange,
    handleExport,
    formatDate,
    emptyState,
    notification,
    showNotification,
    hideNotification,
    isLoading,
    setIsLoading,
    isPageLoading,
    setIsPageLoading,
    showStatCards,
  };
};
