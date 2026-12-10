import React, { useCallback, useMemo, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Typography,
} from "@mui/material";
import { SaveAltOutlined as SaveAltOutlinedIcon } from "@mui/icons-material";
import { useQuery } from "@tanstack/react-query";
import { ThreeDot } from "react-loading-indicators";
import { customerAPI } from "../../services/api";
import InlineNotification, { useInlineNotification } from "../Inline";
import { useAuth } from "../../contexts/AuthContext";
import {
  CaseHistoryEntry,
  getAllowedStatuses,
  getStatusLabel,
} from "../CaseIdConstants";
import CaseIdFiltersCard from "./CaseIdFiltersCard";
import CaseIdResultsTable from "./CaseIdResultsTable";
import CaseIdEditModal from "./CaseIdEditModal";
import { MAX_FILE_SIZE } from "./CaseIdDocumentUpload";
import { requiresDocument } from "./caseIdShared";
import {
  useBusinessFilterOptions,
  useCaseIdExport,
  useCaseIdFilters,
  useCaseIdList,
  useCaseIdPagination,
  useCaseIdSortedRows,
  useCaseIdStatusMutation,
} from "./useCaseIdPage";

export interface CaseIdApi {
  fetchList: (params: Record<string, any>) => Promise<any>;
  updateStatus: (
    caseId: string,
    status: string,
    keterangan: string | undefined,
    assignee: string,
    userRole: string | undefined,
    userNik: string | undefined,
    logId: string | undefined,
  ) => Promise<any>;
  getHistory: (caseId: string) => Promise<any>;
  fetchSymptomList: () => Promise<any>;
}

export interface CaseIdDashboardProps {
  title: string;
  identifierLabel: string;
  identifierPlaceholder: string;
  collectionKey: "customers" | "employees";
  api: CaseIdApi;
  buildExtraParams: (identifier: string) => Record<string, string | undefined>;
  exportSubBranchParamName?: "sub_branch" | "sub_branch_nm";
  showRegionAllOption?: boolean;
  validationMode: "notification" | "inline";
  requireAssignee?: boolean;
  requireKeterangan?: boolean;
  normalizeCurrentStatus: (raw: string | undefined) => string;
  normalizeAssignee: (raw: string | undefined) => string;
  getIdentifier: (row: any) => string;
  renderSymptoms: (symptoms: any, key: string) => React.ReactNode;
  onDetail: (row: any) => void;
  children?: React.ReactNode;
}

const CaseIdDashboard: React.FC<CaseIdDashboardProps> = ({
  title,
  identifierLabel,
  identifierPlaceholder,
  collectionKey,
  api,
  buildExtraParams,
  exportSubBranchParamName,
  showRegionAllOption = false,
  validationMode,
  requireAssignee = false,
  requireKeterangan = false,
  normalizeCurrentStatus,
  normalizeAssignee,
  getIdentifier,
  renderSymptoms,
  onDetail,
  children,
}) => {
  const { user, userRole } = useAuth();
  const nik = user?.nik ?? "";
  const { notification, showNotification, hideNotification } =
    useInlineNotification();

  const {
    filters,
    active,
    hasSearched,
    page,
    pageSize,
    dateRange,
    patch,
    search,
    reset,
    setPage,
  } = useCaseIdFilters();

  const [flags, setFlags] = useState<Record<string, string>>({});
  const [keterangan, setKeterangan] = useState<Record<string, string>>({});
  const [recentlyEditedCaseId, setRecentlyEditedCaseId] = useState<
    string | null
  >(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingCaseId, setEditingCaseId] = useState<string | null>(null);
  const [currentStatus, setCurrentStatus] = useState("");
  const [assigneeError, setAssigneeError] = useState(false);
  const [keteranganError, setKeteranganError] = useState(false);
  const [modalStatus, setModalStatus] = useState("");
  const [modalKeterangan, setModalKeterangan] = useState("");
  const [modalAssignee, setModalAssignee] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [fileValidationError, setFileValidationError] = useState("");
  const [caseHistoryData, setCaseHistoryData] = useState<CaseHistoryEntry[]>(
    [],
  );

  const { data: userData } = useQuery({
    queryKey: ["current-user-role"],
    queryFn: () => customerAPI.getUsersAll(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });

  const currentUser = userData?.users?.find(
    (u: any) => u.nik === user?.nik || u.nik === user?.username,
  );

  const { data: businessFilters } = useQuery({
    queryKey: ["business-filters", nik],
    queryFn: () => customerAPI.getBusinessFilters(`nik=${nik}`),
    staleTime: 30 * 60 * 1000,
    enabled: !!nik,
  });

  const { data: symptomList } = useQuery({
    queryKey: ["symptom-list", collectionKey],
    queryFn: api.fetchSymptomList,
    staleTime: 30 * 60 * 1000,
  });

  const { areas, branches, subBranches } = useBusinessFilterOptions(
    businessFilters,
    filters.region,
    filters.area,
    filters.branch,
  );

  const extraParams = useMemo(
    () => buildExtraParams(active.identifier),
    [active.identifier, buildExtraParams],
  );

  const {
    data: listData,
    error,
    refetch,
    isLoading: isLoadingCustomers,
    queryKey,
  } = useCaseIdList({
    active,
    page,
    pageSize,
    hasSearched,
    dateRange,
    extraParams,
    collectionKey,
    fetchList: api.fetchList,
  });

  const totalItems = listData?.data?.total_count;
  const totalPages = listData?.data?.total_pages;

  const { isPageLoading, handlePageChange } = useCaseIdPagination(
    totalPages,
    setPage,
  );

  const updateStatusMutation = useCaseIdStatusMutation({
    queryKey,
    collectionKey,
    currentRole: currentUser?.role_code,
    updateStatus: (variables) =>
      api.updateStatus(
        variables.case_id,
        variables.newStatus,
        variables.keterangan,
        variables.assignee,
        variables.userRole,
        variables.userNiK,
        variables.logId,
      ),
    showNotification,
    onStatusApplied: (caseId, status, newKeterangan) => {
      setFlags((prev) => ({ ...prev, [caseId]: status }));
      if (newKeterangan !== undefined) {
        setKeterangan((prev) => ({ ...prev, [caseId]: newKeterangan }));
      }
    },
    onStatusFailed: (caseId) => {
      setFlags((prev) => {
        const next = { ...prev };
        delete next[caseId];
        return next;
      });
    },
    onRecentlyEdited: setRecentlyEditedCaseId,
  });

  const { isExporting, handleExport } = useCaseIdExport({
    active,
    hasSearched,
    dateRange,
    totalItems: totalItems || 0,
    extraParams,
    subBranchParamName: exportSubBranchParamName,
    collectionKey,
    fetchList: api.fetchList,
    showNotification,
  });

  const handleViewDocument = useCallback(
    async (case_id: string, logId?: string) => {
      try {
        const blob = await customerAPI.getDocumentUrl(case_id, logId);
        const filename = `${logId}_${case_id}.pdf`;
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = filename;
        link.click();
        window.URL.revokeObjectURL(url);
      } catch (error: any) {
        showNotification(error.message || "Gagal membuka dokumen", "error");
      }
    },
    [showNotification],
  );

  const handleEdit = useCallback(
    async (row: any) => {
      setEditingCaseId(row.case_id);
      setCaseHistoryData([]);
      const current = normalizeCurrentStatus(
        flags[row.case_id] ?? row.status,
      );
      setCurrentStatus(current);
      setModalStatus(current);

      setModalKeterangan(keterangan[row.case_id] ?? row.keterangan ?? "");
      setModalAssignee(normalizeAssignee(row.assignee));

      try {
        const history = await api.getHistory(row.case_id);
        setCaseHistoryData(history?.data || history || []);
      } catch (err) {
        console.error("Failed to fetch case history:", err);
        setCaseHistoryData([]);
      }

      setModalOpen(true);
    },
    [api, flags, keterangan, normalizeAssignee, normalizeCurrentStatus],
  );

  const handleModalClose = useCallback(() => {
    setModalOpen(false);
    setEditingCaseId(null);
    setModalStatus("");
    setModalKeterangan("");
    setModalAssignee("");
    setCurrentStatus("");
    setSelectedFile(null);
    setIsUploading(false);
  }, []);

  const validateBeforeSubmit = useCallback(() => {
    if (validationMode === "inline") {
      let hasError = false;
      setAssigneeError(false);
      setKeteranganError(false);

      if (!modalAssignee) {
        setAssigneeError(true);
        hasError = true;
      }

      if (!modalKeterangan?.trim()) {
        setKeteranganError(true);
        hasError = true;
      }

      if (hasError) {
        showNotification(
          "Status, Assignee, dan Keterangan harus diisi sebelum submit",
          "error",
        );
        return false;
      }
      return true;
    }

    if (!modalStatus || !modalKeterangan || modalKeterangan.trim() === "") {
      showNotification(
        "Status dan Keterangan harus diisi sebelum submit",
        "error",
      );
      return false;
    }
    return true;
  }, [modalAssignee, modalKeterangan, modalStatus, showNotification, validationMode]);

  const handleModalSubmit = useCallback(async () => {
    if (!editingCaseId) return;
    if (!validateBeforeSubmit()) return;

    if (requiresDocument(modalStatus) && !selectedFile) {
      showNotification(
        `Status '${getStatusLabel(modalStatus)}' mewajibkan upload dokumen!`,
        "error",
      );
      return;
    }

    if (
      validationMode === "notification" &&
      selectedFile &&
      selectedFile.size > MAX_FILE_SIZE
    ) {
      showNotification("Ukuran file tidak boleh lebih dari 10 MB!", "error");
      return;
    }

    try {
      let logId: string | undefined;

      if (selectedFile) {
        setIsUploading(true);
        const uploadResult = await customerAPI.uploadDocument(
          selectedFile,
          editingCaseId,
        );
        logId = uploadResult.logId;
        setIsUploading(false);
      }

      updateStatusMutation.mutate({
        case_id: editingCaseId,
        assignee: modalAssignee,
        newStatus: modalStatus,
        keterangan: modalKeterangan || "",
        currentStatus: currentStatus,
        showNotification: true,
        userRole: currentUser?.role_code,
        userNiK: nik,
        logId,
      });

      handleModalClose();
    } catch (error: any) {
      setIsUploading(false);
      showNotification(
        error.message || "Terjadi kesalahan saat mengunggah dokumen",
        "error",
      );
    }
  }, [
    currentStatus,
    currentUser?.role_code,
    editingCaseId,
    handleModalClose,
    modalAssignee,
    modalKeterangan,
    modalStatus,
    nik,
    selectedFile,
    showNotification,
    updateStatusMutation,
    validateBeforeSubmit,
  ]);

  const rows = listData?.data?.[collectionKey] ?? [];
  const sortedList = useCaseIdSortedRows(rows, flags, recentlyEditedCaseId);

  const renderContent = () => {
    if (!hasSearched) {
      return (
        <Typography
          variant="body1"
          color="text.secondary"
          align="center"
          sx={{ py: 8 }}
        >
          Silahkan Klik Cari Untuk Menampilkan Data !!!
        </Typography>
      );
    } else if (isExporting) {
      return (
        <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
          <Typography variant="subtitle1" sx={{ mb: 2 }}>
            Downloading...
          </Typography>
          <CircularProgress />
        </Box>
      );
    } else if (error) {
      return (
        <Alert severity="error" sx={{ mb: 2 }}>
          Failed to load {collectionKey} data
        </Alert>
      );
    } else if (
      isLoadingCustomers ||
      isPageLoading ||
      updateStatusMutation.isPending
    ) {
      return (
        <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
          <Typography variant="subtitle1" sx={{ mb: 2 }}>
            Loading {collectionKey} data...
          </Typography>
          <CircularProgress />
        </Box>
      );
    } else if (rows.length > 0) {
      return (
        <CaseIdResultsTable
          rows={sortedList}
          totalItems={totalItems}
          totalPages={totalPages}
          page={page}
          pageSize={pageSize}
          onPageChange={handlePageChange}
          identifierLabel={identifierLabel}
          getIdentifier={getIdentifier}
          renderSymptoms={renderSymptoms}
          flags={flags}
          keterangan={keterangan}
          onEdit={handleEdit}
          onDetail={onDetail}
          onViewDocument={handleViewDocument}
        />
      );
    } else {
      return (
        <Typography
          variant="body2"
          color="text.secondary"
          align="center"
          sx={{ py: 4 }}
        >
          Data Tidak Ditemukan !!!
        </Typography>
      );
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" component="h1" sx={{ mb: 3 }}>
        {title}
      </Typography>

      <CaseIdFiltersCard
        values={filters}
        onChange={patch}
        onSearch={search}
        onReset={() => {
          reset();
          setPage(1);
          refetch();
        }}
        identifierLabel={identifierLabel}
        identifierPlaceholder={identifierPlaceholder}
        symptomOptions={symptomList?.data?.symptoms ?? []}
        regions={businessFilters?.regions ?? []}
        areas={areas}
        branches={branches}
        subBranches={subBranches}
        showRegionAllOption={showRegionAllOption}
      />

      <Card sx={{ mt: 3 }}>
        <CardContent>
          <Box>
            <Typography variant="h6" gutterBottom>
              Case Id Transaksi
              {hasSearched && ` (${error ? 0 : (totalItems ?? 0)} total)`}
            </Typography>

            <InlineNotification
              message={notification.message}
              severity={notification.severity}
              open={notification.open}
              onClose={hideNotification}
            />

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
                disabled={isExporting || !hasSearched || !rows.length}
              >
                {isExporting ? (
                  <ThreeDot color="#32cd32" size="medium" />
                ) : (
                  "Unduh"
                )}
              </Button>
            </Box>

            {renderContent()}
          </Box>
        </CardContent>
      </Card>

      <CaseIdEditModal
        open={modalOpen}
        onClose={handleModalClose}
        editingCaseId={editingCaseId}
        currentStatus={currentStatus}
        modalStatus={modalStatus}
        onStatusChange={setModalStatus}
        modalKeterangan={modalKeterangan}
        onKeteranganChange={(value) => {
          setModalKeterangan(value);
          if (value.trim()) setKeteranganError(false);
        }}
        modalAssignee={modalAssignee}
        onAssigneeChange={(value) => {
          setModalAssignee(value);
          if (value) setAssigneeError(false);
        }}
        statusOptions={getAllowedStatuses(currentStatus, userRole)}
        selectedFile={selectedFile}
        onFileChange={setSelectedFile}
        fileValidationError={fileValidationError}
        onFileValidationError={setFileValidationError}
        isUploading={isUploading}
        isSubmitting={updateStatusMutation.isPending}
        onSubmit={handleModalSubmit}
        history={caseHistoryData}
        onViewDocument={handleViewDocument}
        requireAssignee={requireAssignee}
        requireKeterangan={requireKeterangan}
        assigneeError={assigneeError}
        keteranganError={keteranganError}
      />

      {children}
    </Box>
  );
};

export default React.memo(CaseIdDashboard);
