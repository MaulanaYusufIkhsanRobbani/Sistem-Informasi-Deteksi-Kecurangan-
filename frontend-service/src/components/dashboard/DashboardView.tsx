import React, { useCallback } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Grid,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import {
  SaveAltOutlined as SaveAltOutlinedIcon,
  Visibility as VisibilityIcon,
} from "@mui/icons-material";
import { ThreeDot } from "react-loading-indicators";
import InlineNotification from "../Inline";
import StatCard from "../StatCard";
import { DashboardFilters } from "../DashboardFilters";
import { validateDateRange } from "../CaseIdConstants";
import PaginationNav from "../PaginationNav";
import { UseDashboardCoreReturn, getDefaultDateRange } from "../../hooks/dashboard/useDashboardCore";


export interface DashboardViewProps {
  title: string;
  state: UseDashboardCoreReturn;
  collectionKey: "customers" | "employees";
  identifierLabel: string;
  identifierPlaceholder: string;
  filterIdentifierLabel?: string;
  useEmployeeApi?: boolean;
  useAllRegionOption?: boolean;
  getIdentifier: (row: any) => string;
  getOutletCode: (row: any) => string;
  getOutletName: (row: any) => string;
  getSymptomKey: (row: any) => string;
  getSymptomContextId: (row: any) => string;
  onView: (row: any) => void;
  onOpenSymptom: (symptomId: string, contextId: string) => void;
  children?: React.ReactNode;
}

const DashboardView: React.FC<DashboardViewProps> = ({
  title,
  state,
  collectionKey,
  identifierLabel,
  identifierPlaceholder,
  filterIdentifierLabel,
  useEmployeeApi = false,
  useAllRegionOption = true,
  getIdentifier,
  getOutletCode,
  getOutletName,
  getSymptomKey,
  getSymptomContextId,
  onView,
  onOpenSymptom,
  children,
}) => {
  const {
    startDate,
    setStartDate,
    startTime,
    setStartTime,
    endDate,
    setEndDate,
    endTime,
    setEndTime,
    setActiveStartDate,
    setActiveStartTime,
    setActiveEndDate,
    setActiveEndTime,
    dateTimeAlert,
    setDateTimeAlert,
    isDateRangeValid,
    setIsDateRangeValid,
    hasSearched,
    setHasSearched,
    selectedRegion,
    setSelectedRegion,
    selectedArea,
    setSelectedArea,
    selectedBranch,
    setSelectedBranch,
    selectedSubBranch,
    setSelectedSubBranch,
    selectedOutlet,
    setSelectedOutlet,
    selectedBranchCode,
    setSelectedBranchCode,
    selectedSymptom,
    setSelectedSymptom,
    selectedTingkatRisiko,
    setSelectedTingkatRisiko,
    selectedAlertSource,
    setSelectedAlertSource,
    setActiveCif,
    setActiveRegion,
    setActiveArea,
    setActiveBranch,
    setActiveSubBranch,
    setActiveOutlet,
    setActiveBranchCode,
    setActiveSymptom,
    setActiveTingkatRisiko,
    setActiveAlertSource,
    cif,
    setCif,
    page,
    setPage,
    pageSize,
    businessFilters,
    filteredAreas,
    filteredBranches,
    filteredSubBranches,
    distinctCounts,
    customerSymptomList,
    employeeSymptomList,
    listData,
    listError,
    isLoadingCustomers,
    totalItems,
    totalPages,
    regionError,
    setRegionError,
    handlePageChange,
    handleExport,
    formatDate,
    emptyState,
    notification,
    hideNotification,
    isLoading,
    isPageLoading,
    isLoadingDistinctCounts,
    showStatCards,
  } = state;

  const rows = listData?.data?.[collectionKey] ?? [];

  const validate = useCallback(
    (start: string, end: string) =>
      validateDateRange(start, end, setIsDateRangeValid, setDateTimeAlert),
    [setDateTimeAlert, setIsDateRangeValid],
  );

  const handleApplyFilters = useCallback(() => {
    if (!selectedRegion) {
      setRegionError(true);
      return;
    }
    const regionParam = selectedRegion === "ALL" ? "" : selectedRegion;
    setActiveCif(cif);
    setActiveRegion(regionParam);
    setActiveArea(selectedArea);
    setActiveBranch(selectedBranch);
    setActiveSubBranch(selectedSubBranch);
    setActiveOutlet(selectedOutlet);
    setActiveBranchCode(selectedBranchCode);
    setActiveSymptom(selectedSymptom);
    setActiveTingkatRisiko(selectedTingkatRisiko);
    setActiveAlertSource(selectedAlertSource);
    setActiveStartDate(startDate);
    setActiveStartTime(startTime);
    setActiveEndDate(endDate);
    setActiveEndTime(endTime);
    setHasSearched(true);
  }, [
    cif,
    endDate,
    endTime,
    selectedAlertSource,
    selectedArea,
    selectedBranch,
    selectedBranchCode,
    selectedOutlet,
    selectedRegion,
    selectedSubBranch,
    selectedSymptom,
    selectedTingkatRisiko,
    setActiveAlertSource,
    setActiveArea,
    setActiveBranch,
    setActiveBranchCode,
    setActiveCif,
    setActiveEndDate,
    setActiveEndTime,
    setActiveOutlet,
    setActiveRegion,
    setActiveStartDate,
    setActiveStartTime,
    setActiveSubBranch,
    setActiveSymptom,
    setActiveTingkatRisiko,
    setHasSearched,
    startDate,
    startTime,
  ]);

  const handleClearFilters = useCallback(() => {
    const range = getDefaultDateRange();
    setStartDate(range.startDate);
    setEndDate(range.endDate);
    setStartTime("00:00");
    setEndTime("23:59");
    setSelectedRegion("");
    setSelectedArea("");
    setSelectedBranch("");
    setSelectedSubBranch("");
    setSelectedOutlet("");
    setSelectedBranchCode("");
    setSelectedSymptom("");
    setSelectedTingkatRisiko("");
    setSelectedAlertSource("");
    setActiveCif("");
    setActiveRegion("");
    setActiveArea("");
    setActiveBranch("");
    setActiveSubBranch("");
    setActiveOutlet("");
    setActiveBranchCode("");
    setActiveSymptom("");
    setActiveTingkatRisiko("");
    setActiveAlertSource("");
    setActiveStartDate("");
    setActiveStartTime("");
    setActiveEndDate("");
    setActiveEndTime("");
    setHasSearched(false);
    setPage(1);
    setDateTimeAlert("");
    setIsDateRangeValid(true);
    setRegionError(false);
    setCif("");
  }, [
    setActiveAlertSource,
    setActiveArea,
    setActiveBranch,
    setActiveBranchCode,
    setActiveCif,
    setActiveEndDate,
    setActiveEndTime,
    setActiveOutlet,
    setActiveRegion,
    setActiveStartDate,
    setActiveStartTime,
    setActiveSubBranch,
    setActiveSymptom,
    setActiveTingkatRisiko,
    setCif,
    setDateTimeAlert,
    setEndDate,
    setEndTime,
    setHasSearched,
    setIsDateRangeValid,
    setPage,
    setRegionError,
    setSelectedAlertSource,
    setSelectedArea,
    setSelectedBranch,
    setSelectedBranchCode,
    setSelectedOutlet,
    setSelectedRegion,
    setSelectedSubBranch,
    setSelectedSymptom,
    setSelectedTingkatRisiko,
    setStartDate,
    setStartTime,
  ]);

  const renderSymptomChips = (row: any) => {
    const raw = row.symptoms;
    let items: string[] = [];
    if (Array.isArray(raw)) {
      items = raw.map((s: any) => String(s).trim()).filter(Boolean);
    } else if (typeof raw === "string") {
      items = raw
        .split(",")
        .map((s: string) => s.trim())
        .filter(Boolean);
    }
    if (items.length === 0) return <Typography variant="body2">N/A</Typography>;
    return items.map((sym: string, idx: number) => (
      <Chip
        key={`${getSymptomKey(row)}-sym-${idx}`}
        label={sym}
        size="small"
        color="primary"
        variant="outlined"
        clickable
        onClick={() => onOpenSymptom(sym, getSymptomContextId(row))}
        sx={{ cursor: "pointer" }}
      />
    ));
  };

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" component="h1" sx={{ mb: 3 }}>
        {title}
      </Typography>

      <InlineNotification
        message={notification.message}
        severity={notification.severity}
        open={notification.open}
        onClose={hideNotification}
      />

      <DashboardFilters
        startDate={startDate}
        setStartDate={setStartDate}
        startTime={startTime}
        setStartTime={setStartTime}
        endDate={endDate}
        setEndDate={setEndDate}
        endTime={endTime}
        setEndTime={setEndTime}
        dateTimeAlert={dateTimeAlert}
        isDateRangeValid={isDateRangeValid}
        validateDateRange={validate}
        selectedRegion={selectedRegion}
        setSelectedRegion={setSelectedRegion}
        selectedArea={selectedArea}
        setSelectedArea={setSelectedArea}
        selectedBranch={selectedBranch}
        setSelectedBranch={setSelectedBranch}
        selectedSubBranch={selectedSubBranch}
        setSelectedSubBranch={setSelectedSubBranch}
        selectedOutlet={selectedOutlet}
        setSelectedOutlet={setSelectedOutlet}
        selectedBranchCode={selectedBranchCode}
        setSelectedBranchCode={setSelectedBranchCode}
        selectedSymptom={selectedSymptom}
        setSelectedSymptom={setSelectedSymptom}
        selectedTingkatRisiko={selectedTingkatRisiko}
        setSelectedTingkatRisiko={setSelectedTingkatRisiko}
        selectedAlertSource={selectedAlertSource}
        setSelectedAlertSource={setSelectedAlertSource}
        cif={cif}
        setCif={setCif}
        businessFilters={businessFilters}
        customerSymptomList={customerSymptomList}
        employeeSymptomList={employeeSymptomList}
        filteredAreas={filteredAreas}
        filteredBranches={filteredBranches}
        filteredSubBranches={filteredSubBranches}
        useEmployeeApi={useEmployeeApi}
        regionError={regionError}
        setRegionError={setRegionError}
        onApplyFilters={handleApplyFilters}
        onClearFilters={handleClearFilters}
        showCifField
        cifLabel={filterIdentifierLabel ?? identifierLabel}
        cifPlaceholder={identifierPlaceholder}
        useAllRegionOption={useAllRegionOption}
      />

      {showStatCards && (
        <Grid container spacing={3} sx={{ mb: 3 }}>
          <StatCard
            title="Total Nasabah Unik"
            value={distinctCounts?.data?.total_customers?.toLocaleString()}
            isLoading={isLoadingDistinctCounts}
            hasSearched={hasSearched}
          />
          <StatCard
            title="No rekening tabungan emas"
            value={
              distinctCounts?.data?.distinct_rekening_count?.toLocaleString()
            }
            isLoading={isLoadingDistinctCounts}
            hasSearched={hasSearched}
          />
          <StatCard
            title="No Kontrak Kredit"
            value={
              distinctCounts?.data?.distinct_kontrak_count?.toLocaleString()
            }
            isLoading={isLoadingDistinctCounts}
            hasSearched={hasSearched}
          />
        </Grid>
      )}

      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Case Terindikasi
            {hasSearched && totalItems > 0 && ` (${totalItems} total)`}
          </Typography>

          <Box
            sx={{
              display: "flex",
              justifyContent: "flex-end",
              p: 2,
              width: "100%",
            }}
          >
            <Button
              variant="contained"
              color="success"
              size="large"
              onClick={handleExport}
              startIcon={<SaveAltOutlinedIcon />}
              disabled={isLoading || !hasSearched || !rows.length}
            >
              {isLoading ? (
                <ThreeDot color="#32cd32" size="medium" />
              ) : (
                "Unduh"
              )}
            </Button>
          </Box>

          {isLoading && (
            <Box
              sx={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                p: 3,
              }}
            >
              <Typography variant="subtitle1" sx={{ mb: 2 }}>
                Downloading...
              </Typography>
              <CircularProgress />
            </Box>
          )}

          {!isLoading && listError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              Failed to load {collectionKey} data
            </Alert>
          )}

          {listError && (
            <Typography
              variant="body1"
              color="error"
              align="center"
              sx={{ py: 8 }}
            >
              Terjadi kesalahan saat memuat data. Silahkan coba lagi.
            </Typography>
          )}

          {!isLoading &&
            !listError &&
            hasSearched &&
            (isLoadingCustomers || isPageLoading) && (
              <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
                <Typography variant="subtitle1" sx={{ mb: 2 }}>
                  Loading {collectionKey} data...
                </Typography>
                <CircularProgress />
              </Box>
            )}

          {!listError &&
            !isLoading &&
            !(isLoadingCustomers || isPageLoading) &&
            hasSearched &&
            rows.length > 0 && (
              <>
                <TableContainer component={Paper}>
                  <Table>
                    <TableHead>
                      <TableRow>
                        <TableCell>{identifierLabel}</TableCell>
                        <TableCell>Symptom</TableCell>
                        <TableCell>Tanggal Deteksi</TableCell>
                        <TableCell>Kode Outlet</TableCell>
                        <TableCell>Nama Outlet</TableCell>
                        <TableCell>Kantor Cabang</TableCell>
                        <TableCell>Kantor Area</TableCell>
                        <TableCell>Kantor Wilayah</TableCell>
                        <TableCell>Alert Source</TableCell>
                        <TableCell>Tingkat Risiko</TableCell>
                        <TableCell>Aksi</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody key={`page-${page}-${totalItems}`}>
                      {rows.map((row: any, index: number) => (
                        <TableRow key={`${getIdentifier(row)}-${index}`}>
                          <TableCell>{getIdentifier(row)}</TableCell>
                          <TableCell>
                            <Box
                              sx={{
                                display: "flex",
                                flexWrap: "wrap",
                                gap: 0.5,
                              }}
                            >
                              {renderSymptomChips(row)}
                            </Box>
                          </TableCell>
                          <TableCell>{formatDate(row?.detection_date)}</TableCell>
                          <TableCell>{getOutletCode(row) || "N/A"}</TableCell>
                          <TableCell>{getOutletName(row) || "N/A"}</TableCell>
                          <TableCell>{row.branch_nm || "N/A"}</TableCell>
                          <TableCell>{row.area_nm || "N/A"}</TableCell>
                          <TableCell>{row.region_nm || "N/A"}</TableCell>
                          <TableCell>{row.alert_source || "N/A"}</TableCell>
                          <TableCell>{row.tingkat_risiko || "N/A"}</TableCell>
                          <TableCell>
                            <Button
                              variant="outlined"
                              size="small"
                              startIcon={<VisibilityIcon />}
                              sx={{ textTransform: "none" }}
                              onClick={() => onView(row)}
                            >
                              View
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
                {rows.length > 0 && (
                  <Box
                    sx={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      mt: 3,
                    }}
                  >
                    <Typography variant="body2" color="text.secondary">
                      Menampilkan {(page - 1) * pageSize + 1} ke{" "}
                      {(page - 1) * pageSize + rows.length} dari {totalItems} Data
                    </Typography>
                    <PaginationNav
                      page={page}
                      totalPages={totalPages ?? 0}
                      onPageChange={handlePageChange}
                    />
                  </Box>
                )}
              </>
            )}

          {!listError &&
            !isLoading &&
            !(isLoadingCustomers || isPageLoading) &&
            hasSearched &&
            rows.length <= 0 &&
            emptyState}
          {!hasSearched && emptyState}
        </CardContent>
      </Card>

      {children}
    </Box>
  );
};

export default React.memo(DashboardView);
