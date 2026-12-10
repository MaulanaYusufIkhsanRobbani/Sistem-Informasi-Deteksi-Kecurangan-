import { useState, useCallback, useEffect, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../contexts/AuthContext";

export type TrendGroupBy = "day" | "week" | "month";

export interface RegionItem {
  region: string;
  areas?: AreaItem[];
}

export interface AreaItem {
  area: string;
  branches?: BranchItem[];
}

export interface BranchItem {
  branch: string;
  sub_branches?: SubBranchItem[];
}

export interface SubBranchItem {
  sub_branch: string;
  sub_branch_cd?: string;
}

export interface BusinessFiltersResponse {
  regions?: RegionItem[];
}

export interface AnalyticsResponse {
  responseCode?: string | number;
  data: any;
}

export interface TrendAnalysisParams {
  startDate?: Date;
  endDate?: Date;
}

export interface TrendAnalysisLocationFilters {
  kanwil?: string;
  area?: string;
  outlet?: string;
  sub_branch?: string;
  sub_branch_cd?: string;
}

export interface AnalyticsApi {
  getSymptomDistribution: (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    subBranch?: string,
    branchCode?: string
  ) => Promise<AnalyticsResponse>;
  getGeographicAnalysis: (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    subBranch?: string,
    branchCode?: string
  ) => Promise<AnalyticsResponse>;
  getTrendAnalysis: (
    dates: TrendAnalysisParams,
    location: TrendAnalysisLocationFilters,
    groupBy: TrendGroupBy
  ) => Promise<AnalyticsResponse>;
  getRiskAssessment: (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    subBranch?: string,
    branchCode?: string
  ) => Promise<AnalyticsResponse>;
  getBusinessFilters?: (nik?: string) => Promise<BusinessFiltersResponse>;
}

export interface UseAnalyticsCoreProps {
  api: AnalyticsApi;
  activeTab: number;
  setActiveTab: (tab: number) => void;
}

export interface UseAnalyticsCoreReturn {
  startDate: Date | null;
  setStartDate: (date: Date | null) => void;
  endDate: Date | null;
  setEndDate: (date: Date | null) => void;
  trendGroupBy: TrendGroupBy;
  setTrendGroupBy: (groupBy: TrendGroupBy) => void;
  isRefreshingAll: boolean;
  setIsRefreshingAll: (val: boolean) => void;
  iframeError: Error | null;
  setIframeError: (err: Error | null) => void;
  selectedKanwil: string;
  setSelectedKanwil: (val: string) => void;
  selectedArea: string;
  setSelectedArea: (val: string) => void;
  selectedOutlet: string;
  setSelectedOutlet: (val: string) => void;
  selectedSubBranch: string;
  setSelectedSubBranch: (val: string) => void;
  selectedBranchCode: string;
  setSelectedBranchCode: (val: string) => void;
  hasSearched: boolean;
  setHasSearched: (val: boolean) => void;
  businessFilters: BusinessFiltersResponse | undefined;
  filteredAreas: AreaItem[];
  filteredBranches: BranchItem[];
  filteredSubBranches: SubBranchItem[];
  symptomData: AnalyticsResponse | undefined;
  symptomFetching: boolean;
  symptomError: Error | null;
  refetchSymptoms: () => void;
  geoData: AnalyticsResponse | undefined;
  geoFetching: boolean;
  geoError: Error | null;
  refetchGeo: () => void;
  trendData: AnalyticsResponse | undefined;
  trendFetching: boolean;
  trendError: Error | null;
  refetchTrend: () => void;
  riskData: AnalyticsResponse | undefined;
  riskFetching: boolean;
  riskError: Error | null;
  refetchRisk: () => void;
  handleRefresh: () => Promise<void>;
  handleApplyFilters: () => void;
  handleClearFilters: () => void;
  formatCurrency: (value: number) => string;
  formatNumber: (value: number) => string;
  formatTrendTooltip: (value: number, name: string) => [string, string];
  displayLabels: Record<TrendGroupBy, string>;
}

export const displayLabels: Record<TrendGroupBy, string> = {
  day: "Hari",
  week: "Minggu",
  month: "Bulan",
};

export const formatCurrency = (value: number): string => {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
};

export const formatNumber = (value: number): string => {
  return new Intl.NumberFormat("id-ID").format(value);
};

export const formatTrendTooltip = (
  value: number,
  name: string
): [string, string] => {
  if (name === "unique_customers" || name === "unique_employees") {
    return [
      formatNumber(value),
      name === "unique_customers" ? "Nasabah Unik" : "Karyawan Unik",
    ];
  }
  if (name === "count") {
    return [formatNumber(value), "Total Case"];
  }
  return [formatCurrency(value), "Avg Violation"];
};

export const useAnalyticsCore = ({
  api,
  activeTab,
}: UseAnalyticsCoreProps): UseAnalyticsCoreReturn => {
  const [startDate, setStartDate] = useState<Date | null>(
    new Date(Date.now() - 30 * 24 * 60 * 60 * 1000)
  );
  const [endDate, setEndDate] = useState<Date | null>(new Date());
  const [trendGroupBy, setTrendGroupBy] = useState<TrendGroupBy>("day");
  const [isRefreshingAll, setIsRefreshingAll] = useState(false);
  const [iframeError, setIframeError] = useState<Error | null>(null);

  const [selectedKanwil, setSelectedKanwil] = useState("");
  const [selectedArea, setSelectedArea] = useState("");
  const [selectedOutlet, setSelectedOutlet] = useState("");
  const [selectedSubBranch, setSelectedSubBranch] = useState("");
  const [selectedBranchCode, setSelectedBranchCode] = useState("");
  const [hasSearched, setHasSearched] = useState(true);

  const { user } = useAuth();
  const nik = user?.nik ?? "";

  const { data: businessFilters } = useQuery<BusinessFiltersResponse>({
    queryKey: ["business-filters", nik],
    queryFn: () => api.getBusinessFilters?.(`nik=${nik}`) ?? Promise.resolve({ regions: [] } as BusinessFiltersResponse),
    staleTime: 30 * 60 * 1000,
    enabled: !!nik,
  });

  const filteredAreas = useMemo<AreaItem[]>(() => {
    if (!businessFilters?.regions || !selectedKanwil) return [];
    return (
      businessFilters.regions.find((item) => item.region === selectedKanwil)
        ?.areas || []
    );
  }, [businessFilters, selectedKanwil]);

  const filteredBranches = useMemo<BranchItem[]>(() => {
    if (!filteredAreas || !selectedArea) return [];
    return (
      filteredAreas.find((item) => item.area === selectedArea)?.branches || []
    );
  }, [filteredAreas, selectedArea]);

  const filteredSubBranches = useMemo<SubBranchItem[]>(() => {
    if (!filteredBranches || !selectedOutlet) return [];
    return (
      filteredBranches.find((item) => item.branch === selectedOutlet)
        ?.sub_branches || []
    );
  }, [filteredBranches, selectedOutlet]);

  // Consolidated Cascade Resets
  useEffect(() => {
    if (!selectedKanwil) {
      setSelectedArea("");
      setSelectedOutlet("");
      setSelectedSubBranch("");
    } else if (!selectedArea) {
      setSelectedOutlet("");
      setSelectedSubBranch("");
    } else if (!selectedOutlet) {
      setSelectedSubBranch("");
    }
  }, [selectedKanwil, selectedArea, selectedOutlet]);

  const queryFilterKey = useMemo(
    () => [
      startDate,
      endDate,
      selectedKanwil,
      selectedArea,
      selectedOutlet,
      selectedSubBranch,
      selectedBranchCode,
    ],
    [
      startDate,
      endDate,
      selectedKanwil,
      selectedArea,
      selectedOutlet,
      selectedSubBranch,
      selectedBranchCode,
    ]
  );

  const filterArgs = useMemo<
    [
      Date | undefined,
      Date | undefined,
      string | undefined,
      string | undefined,
      string | undefined,
      string | undefined,
      string | undefined
    ]
  >(
    () => [
      startDate || undefined,
      endDate || undefined,
      selectedKanwil || undefined,
      selectedArea || undefined,
      selectedOutlet || undefined,
      selectedSubBranch || undefined,
      selectedBranchCode || undefined,
    ],
    [queryFilterKey]
  );

  const queryDefaults = {
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    refetchOnWindowFocus: false,
  };

  const {
    data: symptomData,
    isFetching: symptomFetching,
    error: symptomError,
    refetch: refetchSymptoms,
  } = useQuery({
    queryKey: ["symptom-distribution", ...queryFilterKey],
    queryFn: () => api.getSymptomDistribution(...filterArgs),
    enabled: hasSearched && activeTab === 1,
    ...queryDefaults,
  });

  const {
    data: geoData,
    isFetching: geoFetching,
    error: geoError,
    refetch: refetchGeo,
  } = useQuery({
    queryKey: ["geographic-analysis", ...queryFilterKey],
    queryFn: () => api.getGeographicAnalysis(...filterArgs),
    enabled: hasSearched && activeTab === 2,
    ...queryDefaults,
  });

  const {
    data: trendData,
    isFetching: trendFetching,
    error: trendError,
    refetch: refetchTrend,
  } = useQuery({
    queryKey: ["trend-analysis", ...queryFilterKey, trendGroupBy],
    queryFn: () =>
      api.getTrendAnalysis(
        { startDate: startDate || undefined, endDate: endDate || undefined },
        {
          kanwil: selectedKanwil || undefined,
          area: selectedArea || undefined,
          outlet: selectedOutlet || undefined,
          sub_branch: selectedSubBranch || undefined,
          sub_branch_cd: selectedBranchCode || undefined,
        },
        trendGroupBy
      ),
    enabled: hasSearched && activeTab === 3,
    ...queryDefaults,
  });

  const {
    data: riskData,
    isFetching: riskFetching,
    error: riskError,
    refetch: refetchRisk,
  } = useQuery({
    queryKey: ["risk-assessment", ...queryFilterKey],
    queryFn: () => api.getRiskAssessment(...filterArgs),
    enabled: hasSearched && activeTab === 4,
    ...queryDefaults,
  });

  const handleRefresh = useCallback(async () => {
    setIsRefreshingAll(true);
    try {
      await Promise.all([
        refetchSymptoms(),
        refetchGeo(),
        refetchTrend(),
        refetchRisk(),
      ]);
    } finally {
      setIsRefreshingAll(false);
    }
  }, [refetchSymptoms, refetchGeo, refetchTrend, refetchRisk]);

  const handleApplyFilters = useCallback(() => {
    setHasSearched(true);
  }, []);

  const handleClearFilters = useCallback(() => {
    setSelectedKanwil("");
    setSelectedArea("");
    setSelectedOutlet("");
    setSelectedSubBranch("");
    setSelectedBranchCode("");
    setHasSearched(false);
  }, []);

  return {
    startDate,
    setStartDate,
    endDate,
    setEndDate,
    trendGroupBy,
    setTrendGroupBy,
    isRefreshingAll,
    setIsRefreshingAll,
    iframeError,
    setIframeError,
    selectedKanwil,
    setSelectedKanwil,
    selectedArea,
    setSelectedArea,
    selectedOutlet,
    setSelectedOutlet,
    selectedSubBranch,
    setSelectedSubBranch,
    selectedBranchCode,
    setSelectedBranchCode,
    hasSearched,
    setHasSearched,
    businessFilters,
    filteredAreas,
    filteredBranches,
    filteredSubBranches,
    symptomData,
    symptomFetching,
    symptomError: symptomError as Error | null,
    refetchSymptoms,
    geoData,
    geoFetching,
    geoError: geoError as Error | null,
    refetchGeo,
    trendData,
    trendFetching,
    trendError: trendError as Error | null,
    refetchTrend,
    riskData,
    riskFetching,
    riskError: riskError as Error | null,
    refetchRisk,
    handleRefresh,
    handleApplyFilters,
    handleClearFilters,
    formatCurrency,
    formatNumber,
    formatTrendTooltip,
    displayLabels,
  };
};
