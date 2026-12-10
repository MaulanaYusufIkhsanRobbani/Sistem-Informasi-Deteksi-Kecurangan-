import { getDefaultDateRange, useDashboardCore } from "./useDashboardCore";
import { customerAPI, employeeAPI } from "../../services/api";

export { getDefaultDateRange };

export interface UseDashboardKaryawanProps {
  identifierLabel?: string;
  showStatCards?: boolean;
}

export const useDashboardKaryawan = ({
  identifierLabel = "Nik Pendek",
  showStatCards = false,
}: UseDashboardKaryawanProps = {}): ReturnType<typeof useDashboardCore> => {
  return useDashboardCore({
    api: {
      getUsersAll: customerAPI.getUsersAll,
      getBusinessFilters: customerAPI.getBusinessFilters,
      getEmployeeSymptomList: employeeAPI.getEmployeeSymptomList,
      getEmployeeData: employeeAPI.getEmployeeData,
      getCustomerDetail: customerAPI.getCustomerDetail,
      getExplainerEmployees: employeeAPI.getExplainerEmployees,
      getDocumentUrl: customerAPI.getDocumentUrl,
      uploadDocument: customerAPI.uploadDocument,
      getEmployeesCaseHistory: employeeAPI.getEmployeesCaseHistory,
      updateEmployeesCaseId: employeeAPI.updateEmployeesCaseId,
    },
    useEmployeeApi: true,
    identifierLabel,
    showStatCards,
  });
};
