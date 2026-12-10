import React, { useState, useCallback, useEffect } from "react";
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Tabs,
  Tab,
  CircularProgress,
  Alert,
} from "@mui/material";
import {
  BarChart as BarChartIcon,
  PieChart as PieChartIcon,
  Timeline as TimelineIcon,
  Assessment as AssessmentIcon,
  Map as MapIcon,
} from "@mui/icons-material";
import {
  AnalyticsApi,
  useAnalyticsCore,
  UseAnalyticsCoreProps,
  UseAnalyticsCoreReturn,
} from "../hooks/analytic/useAnalyticCore";
import { AnalyticsFilters } from "./AnalyticsFilters";
import { GeographicAnalysisTab } from "./GeographicAnalysisTab";
import { TrendAnalysisTab } from "./TrendAnalysisTab";
import { RiskAssessmentTab } from "./RiskAssessmentTab";
import { SymptomDistributionTab } from "./SymptomDistributionTab";
import { SymptomTooltip } from "./AnalyticsConstants";
import { useAuth } from "../contexts/AuthContext";

export interface AnalyticsDashboardProps {
  api?: AnalyticsApi;
  iframeSrc: string;
  iframeTitle: string;
  title: string;
  subtitle: string;
  uniqueWord: string;
  uniqueLabel: string;
  uniqueDataKey: string;
  uniqueCountKey: string;
  labelSingular: string;
  useAnalytics?: (props: UseAnalyticsCoreProps) => UseAnalyticsCoreReturn;
}

const AnalyticsDashboard: React.FC<AnalyticsDashboardProps> = ({
  api,
  iframeSrc,
  iframeTitle,
  title,
  subtitle,
  uniqueWord,
  uniqueLabel,
  uniqueDataKey,
  uniqueCountKey,
  labelSingular,
  useAnalytics = useAnalyticsCore,
}) => {
  const [activeTab, setActiveTab] = useState(0);
  const [isIframeLoading, setIsIframeLoading] = useState(true);

  const analytics = useAnalytics({ api: api!, activeTab, setActiveTab });

  const {
    startDate,
    setStartDate,
    endDate,
    setEndDate,
    trendGroupBy,
    setTrendGroupBy,
    selectedKanwil,
    setSelectedKanwil,
    selectedArea,
    setSelectedArea,
    selectedOutlet,
    setSelectedOutlet,
    selectedSubBranch,
    setSelectedSubBranch,
    selectedBranchCode,
    setSelectedBranchCode,
    hasSearched,
    setHasSearched,
    businessFilters,
    filteredAreas,
    filteredBranches,
    filteredSubBranches,
    symptomData,
    symptomFetching,
    symptomError,
    geoData,
    geoFetching,
    geoError,
    trendData,
    trendFetching,
    trendError,
    riskData,
    riskFetching,
    riskError,
    handleRefresh,
    handleApplyFilters,
    handleClearFilters,
    isRefreshingAll,
    iframeError,
    setIframeError,
    formatCurrency,
    formatNumber,
    displayLabels,
  } = analytics;

  useAuth();

  const symptomTooltipValueFormatter = useCallback(
    (value: any, name: string): [string, string] => {
      return [`${formatNumber(value)} Unique ${uniqueWord}`, name];
    },
    [formatNumber, uniqueWord],
  );

  const symptomTooltipLabelFormatter = useCallback(
    (label: string, payload: any[]) => {
      const item = payload?.[0]?.payload;
      return (
        <SymptomTooltip
          item={item}
          label={label}
          formatNumber={formatNumber}
        />
      );
    },
    [formatNumber],
  );

  const groupedData: Record<string, any> = {};

  const symptomItems: any = symptomData?.data;
  const rawSymptomData: any[] = Array.isArray(symptomItems) ? symptomItems : [];
  const isObjectShape = !Array.isArray(symptomItems) && !!symptomItems;

  const createGroup = (symptom: string) => {
    if (!groupedData[symptom]) {
      groupedData[symptom] = {
        symptoms: symptom,
        displayName:
          symptom.length > 20 ? symptom.substring(0, 20) + "..." : symptom,
        count: 0,
        moderate: 0,
        moderate_to_high: 0,
        high: 0,
      };
    }
    return groupedData[symptom];
  };

  rawSymptomData
    .filter(
      (item: any) =>
        item.symptoms &&
        !String(item.symptoms).toLowerCase().includes("total"),
    )
    .forEach((item: any) => {
      const symptom = item.symptoms;
      const group = createGroup(symptom);

      if (item.tingkat_risiko === "Moderate")
        group.moderate = item[uniqueCountKey] || 0;
      if (item.tingkat_risiko === "Moderate to High")
        group.moderate_to_high = item[uniqueCountKey] || 0;
      if (item.tingkat_risiko === "High") group.high = item[uniqueCountKey] || 0;

      group.count += item.count || 0;
    });

  if (isObjectShape) {
    const symptomsObj = symptomItems.symptoms || {};
    Object.keys(symptomsObj).forEach((key) => {
      const symptom = symptomsObj[key];
      if (!symptom || String(symptom).toLowerCase().includes("total")) return;

      const group = createGroup(symptom);
      const riskLevel = symptomItems.tingkat_risiko?.[key];
      const uniqueCount = symptomItems[uniqueCountKey]?.[key] || 0;
      const countValue = symptomItems.count?.[key] || 0;

      group.count += countValue;

      if (riskLevel === "Moderate") group.moderate += uniqueCount;
      else if (riskLevel === "Moderate to High")
        group.moderate_to_high += uniqueCount;
      else if (riskLevel === "High") group.high += uniqueCount;
    });
  }

  const chartData = Object.values(groupedData);

  const maxUniqueCustomers = Math.max(
    ...chartData.map(
      (item: any) =>
        (item.moderate || 0) +
        (item.moderate_to_high || 0) +
        (item.high || 0),
    ),
    100,
  );

  const renderTabContent = () => {
    if (iframeError) {
      return (
        <Grid item xs={12}>
          <Alert severity="error">
            Error loading peta risiko data: {iframeError.message}
          </Alert>
        </Grid>
      );
    }

    return (
      <Grid item xs={12} sx={{ position: "relative" }}>
        {isIframeLoading && (
          <Box
            sx={{
              display: "flex",
              justifyContent: "center",
              py: 10,
              width: "100%",
            }}
          >
            <CircularProgress />
          </Box>
        )}

        <iframe
          width="100%"
          height="950"
          src={iframeSrc}
          title={iframeTitle}
          onLoad={() => setIsIframeLoading(false)}
          style={{
            border: 0,
            clipPath: "inset(0px 0px 36px 0px)",
            marginBottom: "-36px",
            display: isIframeLoading ? "none" : "block",
          }}
          allowFullScreen
          sandbox="allow-storage-access-by-user-activation allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox"
        >
          <title>{iframeTitle}</title>
        </iframe>
      </Grid>
    );
  };

  useEffect(() => {
    const handleAuthExpired = () => {
      setIframeError(
        new Error(
          "Autentikasi telah kedaluwarsa. Silakan masuk kembali.",
        ),
      );
    };
    globalThis.addEventListener("auth-expired", handleAuthExpired);
    return () => {
      globalThis.removeEventListener("auth-expired", handleAuthExpired);
    };
  }, []);

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          {title}
        </Typography>
        <Typography variant="body1" color="text.secondary">
          {subtitle}
        </Typography>
      </Box>

      <AnalyticsFilters
        startDate={startDate}
        setStartDate={setStartDate}
        endDate={endDate}
        setEndDate={setEndDate}
        selectedKanwil={selectedKanwil}
        setSelectedKanwil={setSelectedKanwil}
        selectedArea={selectedArea}
        setSelectedArea={setSelectedArea}
        selectedOutlet={selectedOutlet}
        setSelectedOutlet={setSelectedOutlet}
        selectedSubBranch={selectedSubBranch}
        setSelectedSubBranch={setSelectedSubBranch}
        selectedBranchCode={selectedBranchCode}
        setSelectedBranchCode={setSelectedBranchCode}
        hasSearched={hasSearched}
        setHasSearched={setHasSearched}
        businessFilters={businessFilters}
        filteredAreas={filteredAreas}
        filteredBranches={filteredBranches}
        filteredSubBranches={filteredSubBranches}
        isRefreshingAll={isRefreshingAll}
        onRefresh={handleRefresh}
        onApplyFilters={handleApplyFilters}
        onClearFilters={handleClearFilters}
      />

      <Card>
        <CardContent>
          <Tabs
            value={activeTab}
            onChange={(_, newValue) => setActiveTab(newValue)}
            variant="fullWidth"
            sx={{ mb: 3 }}
          >
            <Tab icon={<MapIcon />} label="Peta Risiko" />
            <Tab icon={<BarChartIcon />} label="Distribusi Symptom" />
            <Tab icon={<PieChartIcon />} label="Analisis Geografis" />
            <Tab icon={<TimelineIcon />} label="Analisis Tren" />
            <Tab icon={<AssessmentIcon />} label="Asesmen Risiko" />
          </Tabs>

          {activeTab === 0 && (
            <Box>
              <Grid container spacing={2}>
                {renderTabContent()}
              </Grid>
            </Box>
          )}

          {activeTab === 1 && (
            <Box sx={{ mt: 2 }}>
              {!hasSearched ? (
                <Typography
                  variant="body1"
                  color="text.secondary"
                  align="center"
                  sx={{ py: 8 }}
                >
                  Silahkan Klik Cari Untuk Menampilkan Data !!!
                </Typography>
              ) : (
                <SymptomDistributionTab
                  symptomFetching={symptomFetching}
                  symptomError={symptomError}
                  chartData={chartData}
                  maxUniqueCustomers={maxUniqueCustomers}
                  formatNumber={formatNumber}
                  uniqueLabel={uniqueLabel}
                  tooltipValueFormatter={symptomTooltipValueFormatter}
                  tooltipLabelFormatter={symptomTooltipLabelFormatter}
                />
              )}
            </Box>
          )}

          {activeTab === 2 && (
            <Box>
              {!hasSearched ? (
                <Typography
                  variant="body1"
                  color="text.secondary"
                  align="center"
                  sx={{ py: 8 }}
                >
                  Silahkan Klik Cari Untuk Menampilkan Data !!!
                </Typography>
              ) : (
                <GeographicAnalysisTab
                  geoData={geoData}
                  geoFetching={geoFetching}
                  geoError={geoError}
                  formatNumber={formatNumber}
                  formatCurrency={formatCurrency}
                />
              )}
            </Box>
          )}

          {activeTab === 3 && (
            <Box>
              {!hasSearched ? (
                <Typography
                  variant="body1"
                  color="text.secondary"
                  align="center"
                  sx={{ py: 8 }}
                >
                  Silahkan Klik Cari Untuk Menampilkan Data !!!
                </Typography>
              ) : (
                <TrendAnalysisTab
                  trendData={trendData}
                  trendFetching={trendFetching}
                  trendError={trendError}
                  trendGroupBy={trendGroupBy}
                  setTrendGroupBy={setTrendGroupBy}
                  formatNumber={formatNumber}
                  formatCurrency={formatCurrency}
                  displayLabels={displayLabels}
                  uniqueDataKey={uniqueDataKey}
                  labelSingular={labelSingular}
                />
              )}
            </Box>
          )}

          {activeTab === 4 && (
            <Box>
              {!hasSearched ? (
                <Typography
                  variant="body1"
                  color="text.secondary"
                  align="center"
                  sx={{ py: 8 }}
                >
                  Silahkan Klik Cari Untuk Menampilkan Data !!!
                </Typography>
              ) : (
                <RiskAssessmentTab
                  riskData={riskData}
                  riskFetching={riskFetching}
                  riskError={riskError}
                  formatNumber={formatNumber}
                  showExtendedStats
                />
              )}
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default AnalyticsDashboard;
