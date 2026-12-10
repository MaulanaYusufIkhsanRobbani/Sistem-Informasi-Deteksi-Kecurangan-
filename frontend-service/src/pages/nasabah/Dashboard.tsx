import React, { useCallback, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { customerAPI } from "../../services/api";
import CustomerDetailPopup from "../../components/CustomerDetailPopup";
import { SymptomDefinitionPopup } from "../../components/SymptomDefinitionPopup";
import { symptomDefinitionsMap } from "../../components/symptomDefinitions";
import DashboardView from "../../components/dashboard/DashboardView";
import { useDashboardNasabah } from "../../hooks/dashboard/useDashboardNasabah";
import { useSymptomDefinitionPopup } from "../../hooks/useSymptomDefinitionPopup";

const Dashboard: React.FC = () => {
  const [popupOpen, setPopupOpen] = useState(false);
  const [selectedCif, setSelectedCif] = useState<string | null>(null);
  const [selectedPopupStatus, setSelectedPopupStatus] = useState<string | null>(
    null,
  );

  const state = useDashboardNasabah({
    identifierLabel: "CIF",
    showStatCards: true,
  });

  const {
    symptomPopupOpen,
    selectedSymptomDef,
    explainerData,
    isLoadingExplainer,
    openSymptomPopup,
    closeSymptomPopup,
  } = useSymptomDefinitionPopup({
    fetchExplainer: customerAPI.getExplainer,
    definitionsMap: symptomDefinitionsMap,
  });

  const { data: popupCustomerData } = useQuery({
    queryKey: ["customer-detail", selectedCif],
    queryFn: () => {
      if (!selectedCif) return null;
      return customerAPI.getCustomerDetail(selectedCif);
    },
    enabled: !!selectedCif && popupOpen,
    staleTime: 5 * 60 * 1000,
  });

  const popupStatus =
    selectedPopupStatus || popupCustomerData?.customer?.status || "N/A";

  const handleOpenPopup = useCallback((row: any) => {
    setSelectedCif(row.cif);
    setSelectedPopupStatus(row.status);
    setPopupOpen(true);
  }, []);

  const handleClosePopup = useCallback(() => {
    setPopupOpen(false);
    setSelectedCif(null);
    setSelectedPopupStatus(null);
  }, []);

  return (
    <DashboardView
      title="Dashboard Fraud Detection System"
      state={state}
      collectionKey="customers"
      identifierLabel="CIF"
      identifierPlaceholder="Masukkan CIF"
      useAllRegionOption
      getIdentifier={(row: any) => row.cif}
      getOutletCode={(row: any) => row.branch_code}
      getOutletName={(row: any) => row.nama_outlet}
      getSymptomKey={(row: any) => row.cif}
      getSymptomContextId={(row: any) => row.cif}
      onView={handleOpenPopup}
      onOpenSymptom={openSymptomPopup}
    >
      <CustomerDetailPopup
        open={popupOpen}
        onClose={handleClosePopup}
        cif={selectedCif}
        status={popupStatus}
      />

      <SymptomDefinitionPopup
        open={symptomPopupOpen}
        onClose={closeSymptomPopup}
        selectedSymptomDef={selectedSymptomDef}
        isLoadingExplainer={isLoadingExplainer}
        explainerData={explainerData}
      />
    </DashboardView>
  );
};

export default Dashboard;
