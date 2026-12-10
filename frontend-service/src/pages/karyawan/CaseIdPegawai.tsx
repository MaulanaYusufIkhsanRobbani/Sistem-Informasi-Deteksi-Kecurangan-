import React, { useCallback, useState } from "react";
import { Chip, Typography } from "@mui/material";
import { employeeAPI } from "../../services/api";
import CustomerPegawaiDetailPopup from "../../components/CustomerPegawaiDetailPopup";
import CaseIdDashboard from "../../components/caseId/CaseIdDashboard";

const buildExtraParams = (identifier: string) => ({
  nik_pendek: identifier || undefined,
});

const normalizeCurrentStatus = (raw?: string) => raw ?? "null";

const normalizeAssignee = (raw?: string) =>
  raw ? raw.toLowerCase() : "";

const CaseIdPegawai: React.FC = () => {
  const [popupOpen, setPopupOpen] = useState(false);
  const [selectedNik, setSelectedNik] = useState<string | null>(null);

  const handleOpenPopup = useCallback((row: any) => {
    setSelectedNik(row.nik_pendek);
    setPopupOpen(true);
  }, []);

  const handleClosePopup = useCallback(() => {
    setPopupOpen(false);
    setSelectedNik(null);
  }, []);

  return (
    <CaseIdDashboard
      title="Case ID Dashboard Karyawan"
      identifierLabel="Nik Pendek"
      identifierPlaceholder="Masukkan Nik Pendek"
      collectionKey="employees"
      api={{
        fetchList: employeeAPI.getEmployeesCaseId,
        updateStatus: employeeAPI.updateEmployeesCaseId,
        getHistory: employeeAPI.getEmployeesCaseHistory,
        fetchSymptomList: employeeAPI.getEmployeeSymptomList,
      }}
      buildExtraParams={buildExtraParams}
      exportSubBranchParamName="sub_branch_nm"
      showRegionAllOption
      validationMode="inline"
      requireAssignee
      requireKeterangan
      normalizeCurrentStatus={normalizeCurrentStatus}
      normalizeAssignee={normalizeAssignee}
      getIdentifier={(row: any) => row.nik_pendek}
      renderSymptoms={(symptoms: any, key: string) => {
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
            key={`${key}-sym-${idx}`}
            label={sym}
            size="small"
            color="primary"
            variant="outlined"
          />
        ));
      }}
      onDetail={handleOpenPopup}
    >
      <CustomerPegawaiDetailPopup
        open={popupOpen}
        onClose={handleClosePopup}
        nik_pendek={selectedNik}
      />
    </CaseIdDashboard>
  );
};

export default CaseIdPegawai;
