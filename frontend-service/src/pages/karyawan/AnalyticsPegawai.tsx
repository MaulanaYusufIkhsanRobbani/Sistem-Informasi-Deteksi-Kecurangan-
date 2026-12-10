import React from "react";
import { employeeAPI, customerAPI } from "../../services/api";
import AnalyticsDashboard from "../../components/AnalyticsDashboard";
import { useAnalyticKaryawan } from "../../hooks/analytic/useAnalyticKaryawan";

const employeeAnalyticsApi = {
  ...employeeAPI,
  getBusinessFilters: (nik?: string) => customerAPI.getBusinessFilters(nik ?? ""),
};

const AnalyticsPegawai: React.FC = () => (
  <AnalyticsDashboard
    api={employeeAnalyticsApi}
    iframeSrc="https://datastudio.google.com/embed/reporting/96d6ca21-1664-4c81-85c2-1acdf190234e/page/qxktF"
    iframeTitle="Peta Risiko Nasabah Mencurigakan"
    title="Dasbord Analisis Karyawan"
    subtitle="Analisis dan wawasan tingkat lanjut untuk pola karyawan yang mencurigakan"
    uniqueWord="Employees"
    uniqueLabel="Jumlah Karyawan Unik"
    uniqueDataKey="unique_employees"
    uniqueCountKey="unique_employees"
    labelSingular="Karyawan Unik"
    useAnalytics={useAnalyticKaryawan}
  />
);

export default AnalyticsPegawai;
