import React, { useCallback, useState } from "react";
import { employeeAPI } from "../../services/api";
import CustomerPegawaiDetailPopup from "../../components/CustomerPegawaiDetailPopup";
import { SymptomDefinitionPopup } from "../../components/SymptomDefinitionPopup";
import DashboardView from "../../components/dashboard/DashboardView";
import { useDashboardKaryawan } from "../../hooks/dashboard/useDashboardKaryawan";
import { useSymptomDefinitionPopup } from "../../hooks/useSymptomDefinitionPopup";
import { SymptomDefinition } from "../../components/symptomDefinitions";

const employeeSymptomDefinitionsList: SymptomDefinition[] = [
  {
    no: 1,
    id: "JML_REK_HARI",
    name: "Karyawan Melakukan Pencairan Lebih dari 1 Unit Kerja",
    definition: "Karyawan Melakukan Pencairan >1 Unit Kerja",
  },
];

const employeeSymptomDefinitionsMap = new Map<string, SymptomDefinition>(
  employeeSymptomDefinitionsList.map((symptom) => [symptom.name, symptom]),
);

const DashboardPegawai: React.FC = () => {
  const [popupOpen, setPopupOpen] = useState(false);
  const [selectedNik, setSelectedNik] = useState<string | null>(null);

  const state = useDashboardKaryawan({
    identifierLabel: "Nik Pendek",
    showStatCards: false,
  });

  const {
    symptomPopupOpen,
    selectedSymptomDef,
    explainerData,
    isLoadingExplainer,
    openSymptomPopup,
    closeSymptomPopup,
  } = useSymptomDefinitionPopup({
    fetchExplainer: employeeAPI.getExplainerEmployees,
    definitionsMap: employeeSymptomDefinitionsMap,
  });

  const handleOpenPopup = useCallback((row: any) => {
    setSelectedNik(row.nik_pendek);
    setPopupOpen(true);
  }, []);

  const handleClosePopup = useCallback(() => {
    setPopupOpen(false);
    setSelectedNik(null);
  }, []);

  return (
    <DashboardView
      title="Dashboard Karyawan Fraud Detection System"
      state={state}
      collectionKey="employees"
      identifierLabel="NIK"
      identifierPlaceholder="Masukkan Nik Pendek"
      filterIdentifierLabel="Nik Pendek"
      useEmployeeApi
      getIdentifier={(row: any) => row.nik_pendek}
      getOutletCode={(row: any) => row.sub_branch_cd}
      getOutletName={(row: any) => row.sub_branch_nm}
      getSymptomKey={(row: any) => row.nik}
      getSymptomContextId={(row: any) => row.nik_pendek}
      onView={handleOpenPopup}
      onOpenSymptom={openSymptomPopup}
    >
      <CustomerPegawaiDetailPopup
        open={popupOpen}
        onClose={handleClosePopup}
        nik_pendek={selectedNik}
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

export default DashboardPegawai;
