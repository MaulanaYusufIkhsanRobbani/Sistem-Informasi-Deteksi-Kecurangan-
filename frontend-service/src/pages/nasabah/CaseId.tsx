import React, { useCallback, useState } from "react";
import { Chip, Typography } from "@mui/material";
import { customerAPI } from "../../services/api";
import CustomerDetailPopup from "../../components/CustomerDetailPopup";
import { SymptomDefinitionPopup } from "../../components/SymptomDefinitionPopup";
import { symptomDefinitionsMap } from "../../components/symptomDefinitions";
import CaseIdDashboard from "../../components/caseId/CaseIdDashboard";
import { useSymptomDefinitionPopup } from "../../hooks/useSymptomDefinitionPopup";

const buildExtraParams = (identifier: string) => ({
  cif: identifier || undefined,
});



const normalizeCurrentStatus = (raw?: string) => raw ?? "null";

const normalizeAssignee = (raw?: string) =>
  raw ? raw.toLowerCase() : "";

const CaseId: React.FC = () => {
  const [popupOpen, setPopupOpen] = useState(false);
  const [selectedCif, setSelectedCif] = useState<string | null>(null);
  const [selectedPopupStatus, setSelectedPopupStatus] = useState<string | null>(
    null,
  );
  const {
    symptomPopupOpen,
    selectedSymptomDef,
    explainerData,
    isLoadingExplainer,
    openSymptomPopup: handleOpenSymptomPopup,
    closeSymptomPopup: handleCloseSymptomPopup,
  } = useSymptomDefinitionPopup({
    fetchExplainer: customerAPI.getExplainer,
    definitionsMap: symptomDefinitionsMap,
  });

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
    <CaseIdDashboard
      title="Case ID Dashboard Nasabah"
      identifierLabel="CIF"
      identifierPlaceholder="Masukkan CIF"
      collectionKey="customers"
      api={{
        fetchList: customerAPI.getCustomersCaseId,
        updateStatus: customerAPI.updateCaseId,
        getHistory: customerAPI.getCaseHistory,
        fetchSymptomList: customerAPI.getSymptomList,
      }}
      buildExtraParams={buildExtraParams}
      showRegionAllOption
      validationMode="inline"
      requireAssignee
      requireKeterangan
      normalizeCurrentStatus={normalizeCurrentStatus}
      normalizeAssignee={normalizeAssignee}
      getIdentifier={(row: any) => row.cif}
      renderSymptoms={(symptoms: any, cif: string) => {
        let items: string[] = [];

        if (Array.isArray(symptoms)) {
          items = symptoms.map((s: any) => String(s).trim()).filter(Boolean);
        } else if (typeof symptoms === "string") {
          items = symptoms
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean);
        }
        if (items.length === 0) {
          return <Typography variant="body2">N/A</Typography>;
        }
        return items.map((sym: string, idx: number) => (
          <Chip
            key={`${cif}-sym-${idx}`}
            label={sym}
            size="small"
            color="primary"
            variant="outlined"
            clickable
            onClick={() => handleOpenSymptomPopup(sym, cif)}
            sx={{ cursor: "pointer" }}
          />
        ));
      }}
      onDetail={handleOpenPopup}
    >
      <SymptomDefinitionPopup
        open={symptomPopupOpen}
        onClose={handleCloseSymptomPopup}
        selectedSymptomDef={selectedSymptomDef}
        isLoadingExplainer={isLoadingExplainer}
        explainerData={explainerData}
      />

      <CustomerDetailPopup
        open={popupOpen}
        onClose={handleClosePopup}
        cif={selectedCif}
        status={selectedPopupStatus}
      />
    </CaseIdDashboard>
  );
};

export default CaseId;
