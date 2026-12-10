import { useAnalyticsCore } from "./useAnalyticCore";
import { customerAPI } from "../../services/api";

export interface UseAnalyticNasabahProps {
  activeTab: number;
  setActiveTab: (tab: number) => void;
}

export const useAnalyticNasabah = ({
  activeTab,
  setActiveTab,
}: UseAnalyticNasabahProps): ReturnType<typeof useAnalyticsCore> => {
  return useAnalyticsCore({
   api: {
      ...customerAPI,
      getBusinessFilters: (nik?: string) => customerAPI.getBusinessFilters(nik ?? ""),
    }, 
    activeTab,
    setActiveTab,
  });
};
