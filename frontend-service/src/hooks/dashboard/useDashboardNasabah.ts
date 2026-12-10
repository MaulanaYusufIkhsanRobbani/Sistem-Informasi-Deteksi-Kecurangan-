import { getDefaultDateRange, useDashboardCore } from "./useDashboardCore";
import { customerAPI } from "../../services/api";

export { getDefaultDateRange };

export interface UseDashboardNasabahProps {
  identifierLabel?: string;
  showStatCards?: boolean;
}

export const useDashboardNasabah = ({
  identifierLabel = "CIF",
  showStatCards = true,
}: UseDashboardNasabahProps = {}): ReturnType<typeof useDashboardCore> => {
  return useDashboardCore({
    api: {
      getUsersAll: customerAPI.getUsersAll,
      getBusinessFilters: customerAPI.getBusinessFilters,
      getSymptomList: customerAPI.getSymptomList,
      getCustomers: customerAPI.getCustomers,
      getDistinctCounts: customerAPI.getDistinctCounts,
      getCustomerDetail: customerAPI.getCustomerDetail,
      getExplainer: customerAPI.getExplainer,
      getDocumentUrl: customerAPI.getDocumentUrl,
      uploadDocument: customerAPI.uploadDocument,
      getCaseHistory: customerAPI.getCaseHistory,
      updateCaseId: customerAPI.updateCaseId,
    },
    useEmployeeApi: false,
    identifierLabel,
    showStatCards,
  });
};
