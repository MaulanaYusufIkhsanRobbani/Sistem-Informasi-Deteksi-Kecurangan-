import { useAnalyticsCore } from "./useAnalyticCore";
import { employeeAPI , customerAPI } from "../../services/api";

export interface UseAnalyticKaryawanProps {
  activeTab: number;
  setActiveTab: (tab: number) => void;
}

export const useAnalyticKaryawan = ({
  activeTab,
  setActiveTab,
}: UseAnalyticKaryawanProps): ReturnType<typeof useAnalyticsCore> => {
  return useAnalyticsCore({
     api: {
          ...employeeAPI,
          getBusinessFilters: (nik?: string) => customerAPI.getBusinessFilters(nik ?? ""),
        }, 
    activeTab,
    setActiveTab,
  });
};
