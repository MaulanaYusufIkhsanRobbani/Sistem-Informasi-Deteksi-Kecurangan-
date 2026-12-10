import React from "react";
import { customerAPI } from "../../services/api";
import AnalyticsDashboard from "../../components/AnalyticsDashboard";
import { useAnalyticNasabah } from "../../hooks/analytic/useAnalyticNasabah";

const analyticsApi = {
  ...customerAPI,
  getBusinessFilters: (nik?: string) => customerAPI.getBusinessFilters(nik ?? ""),
};

const Analytics: React.FC = () => (
  <AnalyticsDashboard
    api={analyticsApi}
    iframeSrc="https://datastudio.google.com/embed/reporting/fdac8b4b-d1c9-48f0-a047-d4b11429496c/page/qxktF"
    iframeTitle="Peta Risiko Nasabah Mencurigakan"
    title="Dasbord Analisis Pelanggan"
    subtitle="Analisis dan wawasan tingkat lanjut untuk pola pelanggan yang mencurigakan"
    uniqueWord="Customers"
    uniqueLabel="Jumlah Nasabah Unik"
    uniqueDataKey="unique_customers"
    uniqueCountKey="unique_customers"
    labelSingular="Nasabah Unik"
    useAnalytics={useAnalyticNasabah}
  />
);

export default Analytics;
