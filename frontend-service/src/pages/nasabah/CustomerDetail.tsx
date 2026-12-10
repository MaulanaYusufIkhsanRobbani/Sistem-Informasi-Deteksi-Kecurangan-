import React, {
  useState,
  useMemo,
  useEffect,
  useRef,
  useCallback,
} from "react";
import { useParams } from "react-router-dom";
import {
  Box,
  Card,
  CardContent,
  Grid,
  Typography,
  Button,
  Tabs,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  CircularProgress,
} from "@mui/material";
import PersonIcon from "@mui/icons-material/Person";
import StoreIcon from "@mui/icons-material/Store";
import PsychologyIcon from "@mui/icons-material/Psychology";
import {
  SaveAltOutlined as SaveAltOutlinedIcon,
} from "@mui/icons-material";
import { useQuery } from "@tanstack/react-query";
import { customerAPI } from "../../services/api";
import { chatService } from "../../services/chatService";
import EvidenceGraph from "../../components/EvidenceGraph";
import CommunityEvidenceGraph from "../../components/CommunityEvidenceGraph";
import AIAnalysis from "../../components/AIAnalysis";
import { ThreeDot } from "react-loading-indicators";
import {
  TablePaginationFooter,
  RowsPerPageSelector,
  SearchInput,
  SortableHeader,
  TableColumn,
  Transaction,
  PaginationState,
  calculatePagination,
  createPaginationState,
  exportToXlsx,
  filterNonTunaiTransactions,
  filterTransactionsByFields,
  formatCurrency,
  formatTimestamp,
  handleRowsPerPageChange as handleRowsPerPageChangeShared,
  renderCustomerSymptoms,
  renderSymptoms,
} from "../../components/customerDetail/customerDetailShared";

const filterTeTransactions = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
): Transaction[] =>
  filterTransactionsByFields(
    transactions,
    searchTerm,
    sortOrder,
    "create_date",
    ["berat_emas"],
  );

const filterNtTransactions = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
): Transaction[] =>
  filterNonTunaiTransactions(transactions, searchTerm, sortOrder, "create_date");

const filterCreditTransactions = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
): Transaction[] =>
  filterTransactionsByFields(
    transactions,
    searchTerm,
    sortOrder,
    "tgl_transaksi",
    ["no_kontrak", "kode_outlet"],
  );


// Format date helper
const formatDate = (dateString?: string): string => {
  if (!dateString) return "N/A";
  try {
    return new Date(dateString).toLocaleDateString("id-ID");
  } catch {
    return dateString;
  }
};

// Generic reusable transaction table component
const TransactionTable = ({
  title,
  data,
  pagination,
  onPaginationChange,
  searchTerm,
  onSearchChange,
  onSearchClear,
  sortOrder,
  onSortChange,
  onExport,
  isExportLoading,
  searchPlaceholder,
  emptyMessage,
  columns,
}: {
  title: string;
  data: Transaction[];
  pagination: PaginationState;
  onPaginationChange: (updates: Partial<PaginationState>) => void;
  searchTerm: string;
  onSearchChange: (val: string) => void;
  onSearchClear: () => void;
  sortOrder: "asc" | "desc";
  onSortChange: () => void;
  onExport: () => void;
  isExportLoading: boolean;
  searchPlaceholder: string;
  emptyMessage: string;
  columns: TableColumn[];
}) => {
  const { totalPages, startIndex, endIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );
  const paginatedData = data.slice(startIndex, endIndex);

  const handleRowsPerPage = (val: string) => {
    handleRowsPerPageChangeShared(val, onPaginationChange);
  };

  const cellStyle = {
    borderRight: "1px solid #e0e0e0",
    borderBottom: "1px solid #e0e0e0",
  };

  const cellHeaderStyle = {
    ...cellStyle,
    backgroundColor: "#FFFFF",
    color: "black",
    fontWeight: 700,
    whiteSpace: "nowrap" as const,
  };

  let tableContent;
  if (isExportLoading) {
    tableContent = (
      <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
        <Typography variant="subtitle1" sx={{ mb: 2 }}>
          Downloading...
        </Typography>
        <CircularProgress />
      </Box>
    );
  } else if (paginatedData.length > 0) {
    tableContent = (
      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              {columns.map((col) => (
                <TableCell key={col.label} sx={cellHeaderStyle}>
                  {col.sortable ? (
                    <SortableHeader
                      label={col.label}
                      sortOrder={sortOrder}
                      onSort={onSortChange}
                    />
                  ) : (
                    col.label
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {paginatedData.map((transaction, idx) => (
              <TableRow
                key={`${transaction.no_kontrak || transaction.no_rekening || transaction.cif || idx}-${transaction.tgl_transaksi || transaction.create_date || idx}`}
              >
                {columns.map((col) => (
                  <TableCell key={col.label} sx={cellStyle}>
                    {col.render(transaction, idx)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    );
  } else {
    tableContent = (
      <Typography
        variant="body2"
        color="text.secondary"
        align="center"
        sx={{ py: 4 }}
      >
        {emptyMessage}
      </Typography>
    );
  }

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        {title} ({data.length})
      </Typography>
      <Box
        sx={{ display: "flex", justifyContent: "space-between", mb: 2, gap: 1 }}
      >
        <RowsPerPageSelector
          value={pagination.rowsPerPageDisplay}
          onChange={handleRowsPerPage}
        />
        <Button
          variant="contained"
          color="success"
          size="large"
          onClick={onExport}
          startIcon={<SaveAltOutlinedIcon />}
          disabled={isExportLoading || data.length === 0}
          sx={{ ml: "auto" }}
        >
          {isExportLoading ? (
            <ThreeDot color="#32cd32" size="medium" />
          ) : (
            "Unduh"
          )}
        </Button>

        <SearchInput
          placeholder={searchPlaceholder}
          value={searchTerm}
          onChange={onSearchChange}
          onClear={onSearchClear}
        />
      </Box>

      {tableContent}

      <TablePaginationFooter
        summary={`Menampilkan ${startIndex + 1} ke ${Math.min(endIndex, data.length)} dari ${data.length} Data`}
        totalPages={totalPages}
        page={pagination.page}
        onPageChange={(p) => onPaginationChange({ page: p })}
      />
    </Box>
  );
};


// Credit Transactions Table Component
const CreditTransactionsTable = ({
  data,
  pagination,
  onPaginationChange,
  searchTerm,
  onSearchChange,
  sortOrder,
  onSortChange,
  onExport,
  isExportLoading,
}: {
  data: Transaction[];
  pagination: PaginationState;
  onPaginationChange: (updates: Partial<PaginationState>) => void;
  searchTerm: string;
  onSearchChange: (val: string) => void;
  sortOrder: "asc" | "desc";
  onSortChange: () => void;
  onExport: () => void;
  isExportLoading: boolean;
}) => {
  const { startIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );

  const columns: TableColumn[] = [
    {
      label: "No",
      render: (t, idx) => startIndex + idx + 1,
    },
    { label: "No Kontrak", render: (t) => t.no_kontrak || "N/A" },
    { label: "Status", render: (t) => t.status_rek || "N/A" },
    {
      label: "Tanggal & Waktu",
      sortable: true,
      render: (t) => formatTimestamp(t.tgl_transaksi),
    },
    {
      label: "Jumlah Transaksi Kredit",
      render: (t) => formatCurrency(t.nilai_up),
    },
    { label: "Kode Outlet", render: (t) => t.kode_outlet || "N/A" },
    { label: "Nama Outlet", render: (t) => t.nama_outlet || "N/A" },
    { label: "Kantor Cabang", render: (t) => t.branch_nm || "N/A" },
    { label: "Kantor Area", render: (t) => t.area_nm || "N/A" },
    { label: "Kantor Wilayah", render: (t) => t.region_nm || "N/A" },
    {
      label: "Symptoms",
      render: (t) => renderSymptoms(t.symptoms, t.cif),
    },
  ];

  return (
    <TransactionTable
      title="Transaksi Kredit"
      data={data}
      pagination={pagination}
      onPaginationChange={onPaginationChange}
      searchTerm={searchTerm}
      onSearchChange={onSearchChange}
      onSearchClear={() => onSearchChange("")}
      sortOrder={sortOrder}
      onSortChange={onSortChange}
      onExport={onExport}
      isExportLoading={isExportLoading}
      searchPlaceholder="Nomor Kontrak/Kode Outlet"
      emptyMessage="Tidak Ditemukan Transaksi Kredit"
      columns={columns}
    />
  );
};

// TE Transactions Table Component
const TeTransactionsTable = ({
  data,
  pagination,
  onPaginationChange,
  searchTerm,
  onSearchChange,
  sortOrder,
  onSortChange,
  onExport,
  isExportLoading,
}: {
  data: Transaction[];
  pagination: PaginationState;
  onPaginationChange: (updates: Partial<PaginationState>) => void;
  searchTerm: string;
  onSearchChange: (val: string) => void;
  sortOrder: "asc" | "desc";
  onSortChange: () => void;
  onExport: () => void;
  isExportLoading: boolean;
}) => {
  const { startIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );

  const columns: TableColumn[] = [
    {
      label: "No",
      render: (t, idx) => startIndex + idx + 1,
    },
    { label: "Jenis Transaksi", render: (t) => t.jenis_transaksi || "N/A" },
    {
      label: "Tanggal & Waktu",
      sortable: true,
      render: (t) => formatTimestamp(t.create_date),
    },
    { label: "CIF Awal", render: (t) => t.cif || "N/A" },
    { label: "No Rekening Awal", render: (t) => t.no_rekening || "N/A" },
    {
      label: "No Rekening Tujuan",
      render: (t) => t.no_rekening_penerima || "N/A",
    },
    { label: "CIF Tujuan", render: (t) => t.cif_penerima || "N/A" },
    {
      label: "Nominal Transaksi (Rp)",
      render: (t) => formatCurrency(t.nominal_trx),
    },
    {
      label: "Nominal Gramasi",
      render: (t) => `${t.berat_emas || "N/A"} gram`,
    },
    { label: "Kode Outlet", render: (t) => t.kode_outlet || "N/A" },
    { label: "Nama Outlet", render: (t) => t.nama_outlet || "N/A" },
    { label: "Symptoms ", render: (t) => t.symptoms_chip || "N/A" },
  ];

  return (
    <TransactionTable
      title="Transaksi TE"
      data={data}
      pagination={pagination}
      onPaginationChange={onPaginationChange}
      searchTerm={searchTerm}
      onSearchChange={onSearchChange}
      onSearchClear={() => onSearchChange("")}
      sortOrder={sortOrder}
      onSortChange={onSortChange}
      onExport={onExport}
      isExportLoading={isExportLoading}
      searchPlaceholder="Nominal Gramasi"
      emptyMessage="Tidak Ditemukan Transaksi TE"
      columns={columns}
    />
  );
};

// Non Tunai Transactions Table Component
const NonTunaiTransactionsTable = ({
  data,
  pagination,
  onPaginationChange,
  searchTerm,
  onSearchChange,
  sortOrder,
  onSortChange,
  onExport,
  isExportLoading,
}: {
  data: Transaction[];
  pagination: PaginationState;
  onPaginationChange: (updates: Partial<PaginationState>) => void;
  searchTerm: string;
  onSearchChange: (val: string) => void;
  sortOrder: "asc" | "desc";
  onSortChange: () => void;
  onExport: () => void;
  isExportLoading: boolean;
}) => {
  const { startIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );

  const columns: TableColumn[] = [
    {
      label: "No",
      render: (t, idx) => startIndex + idx + 1,
    },
    { label: "CIF", render: (t) => t.cif || "N/A" },
    { label: "No Kontrak", render: (t) => t.no_kontrak || "N/A" },
    {
      label: "Tanggal & Waktu",
      sortable: true,
      render: (t) => formatTimestamp(t.create_date),
    },
    { label: "No Rek Bank", render: (t) => t.no_rek_bank || "N/A" },
    {
      label: " No Rek Bank Karyawan",
      render: (t) => t.no_rek_bank_karyawan || "N/A",
    },
    { label: "Jumlah UP", render: (t) => formatCurrency(t.up) },
    { label: "Nama Outlet", render: (t) => t.sub_branch_nm || "N/A" },
    { label: "Kode Outlet", render: (t) => t.kode_outlet || "N/A" },
    {
      label: "Symptoms",
      render: (t) => renderSymptoms(t.symptoms, t.cif),
    },
  ];

  return (
    <TransactionTable
      title="Transaksi Non Tunai"
      data={data}
      pagination={pagination}
      onPaginationChange={onPaginationChange}
      searchTerm={searchTerm}
      onSearchChange={onSearchChange}
      onSearchClear={() => onSearchChange("")}
      sortOrder={sortOrder}
      onSortChange={onSortChange}
      onExport={onExport}
      isExportLoading={isExportLoading}
      searchPlaceholder="Nomor Kontrak/Kode Outlet"
      emptyMessage="Tidak Ditemukan Non Tunai Transaksi"
      columns={columns}
    />
  );
};

 // Evidence Graph Tab Component
const EvidenceGraphTab = ({
  cif,
  customerData,
  evidenceGraphData,
  showAIAnalysis,
  onToggleAIAnalysis,
  graphBackgroundTheme,
  onBackgroundThemeChange,
  aiAnalysis,
  aiLoading,
  aiError,
  onGenerateAIAnalysis,
  creditTransactions = [],
  teTransactions = [],
  nonTunaiTransactions = [],
}: {
  cif: string;
  customerData: any;
  evidenceGraphData: any;
  showAIAnalysis: boolean;
  onToggleAIAnalysis: () => void;
  graphBackgroundTheme: "dark" | "transparent";
  onBackgroundThemeChange: (theme: "dark" | "transparent") => void;
  aiAnalysis: {
    summary: string;
    evidenceAnalysis?: string;
  } | null;
  aiLoading: boolean;
  aiError: string | null;
  onGenerateAIAnalysis: () => void;
  creditTransactions?: any[];
  teTransactions?: any[];
  nonTunaiTransactions?: any[];
}) => (
  <Box>
    <Box
      sx={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        mb: 3,
      }}
    >
      <Typography variant="h6">
        Grafik Bukti & Analisis AI untuk CIF: {cif}
      </Typography>
      <Button
        variant={showAIAnalysis ? "contained" : "outlined"}
        onClick={onToggleAIAnalysis}
        startIcon={<PsychologyIcon />}
      >
        {showAIAnalysis ? "Hide AI Analysis" : "Show AI Analysis"}
      </Button>
    </Box>

    <Box sx={{ mb: showAIAnalysis ? 4 : 0 }}>
      <Typography
        variant="subtitle1"
        gutterBottom
        sx={{ fontWeight: "medium" }}
      >
        Visualisasi Grafik Bukti
      </Typography>
      <EvidenceGraph
        cif={cif}
        backgroundTheme={graphBackgroundTheme}
        onBackgroundThemeChange={onBackgroundThemeChange}
        customerData={customerData}
        evidenceGraphData={evidenceGraphData}
        creditTransactions={creditTransactions}
        teTransactions={teTransactions}
        nonTunaiTransactions={nonTunaiTransactions}
      />
    </Box>

    {showAIAnalysis && (
      <Box
        sx={{ mt: 4, pt: 3, borderTop: "1px solid", borderColor: "divider" }}
      >
        <AIAnalysis
          customerData={customerData}
          showHeader={false}
          analysis={aiAnalysis}
          loading={aiLoading}
          error={aiError}
          onGenerate={onGenerateAIAnalysis}
        />
      </Box>
    )}
  </Box>
);

const CommunityEvidenceGraphTab = ({
  cif,
  customerData,
  communityGraphData,
  graphBackgroundTheme,
  onBackgroundThemeChange,
}: {
  cif: string;
  customerData: any;
  communityGraphData: any;
  graphBackgroundTheme: "dark" | "transparent";
  onBackgroundThemeChange: (theme: "dark" | "transparent") => void;
}) => (
  <Box>
    <Box
      sx={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        mb: 3,
      }}
    >
      <Typography variant="h6">
        Grafik Community Detection untuk CIF: {cif}
      </Typography>
    </Box>

    <Box>
      <Typography
        variant="subtitle1"
        gutterBottom
        sx={{ fontWeight: "medium" }}
      >
        Visualisasi Grafik Bukti
      </Typography>
      <CommunityEvidenceGraph
        cif={cif}
        customerData={customerData}
        communityGraphData={communityGraphData}
        backgroundTheme={graphBackgroundTheme}
        onBackgroundThemeChange={onBackgroundThemeChange}
      />
    </Box>
  </Box>
);

// Customer Info Cards Component
const CustomerInfoCards = ({ customer }: { customer: any }) => (
  <Grid container spacing={3} sx={{ mb: 3 }}>
    <Grid item xs={12} md={6}>
      <Card>
        <CardContent>
          <Box sx={{ display: "flex", alignItems: "center", mb: 2 }}>
            <PersonIcon sx={{ mr: 1, color: "primary.main" }} />
            <Typography variant="h6">Informasi Nasabah</Typography>
          </Box>
          <Grid container spacing={2}>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                CIF
              </Typography>
              <Typography variant="body1" fontWeight="medium">
                {customer?.cif || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Symptoms
              </Typography>
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
                {renderCustomerSymptoms(customer.symptoms, customer.cif)}
              </Box>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Tanggal Deteksi
              </Typography>
              <Typography variant="body1">
                {formatDate(customer?.detection_date)}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                NIK Pegawai
              </Typography>
              <Typography variant="body1" sx={{ textTransform: "capitalize" }}>
                {customer?.nik_karyawan ?? "N/A"}
              </Typography>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Grid>

    <Grid item xs={12} md={6}>
      <Card>
        <CardContent>
          <Box sx={{ display: "flex", alignItems: "center", mb: 2 }}>
            <StoreIcon sx={{ mr: 1, color: "primary.main" }} />
            <Typography variant="h6">Informasi Cabang</Typography>
          </Box>
          <Grid container spacing={2}>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Nama Outlet
              </Typography>
              <Typography variant="body1">
                {customer?.nama_outlet || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Nama Cabang
              </Typography>
              <Typography variant="body1">
                {customer?.branch_nm || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Daerah
              </Typography>
              <Typography variant="body1">
                {customer?.area_nm || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Wilayah
              </Typography>
              <Typography variant="body1">
                {customer?.region_nm || "N/A"}
              </Typography>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Grid>
  </Grid>
);

 // Evidence Summary Component
const EvidenceSummary = ({
  customer,
  statistics,
}: {
  customer: any;
  statistics?: {
    credit_transaction_count?: number;
    te_transaction_count?: number;
    non_tunai_transaction_count?: number;
    transaction_count?: number;
    credit_query_loaded?: boolean;
    te_query_loaded?: boolean;
    non_tunai_query_loaded?: boolean;
  };
}) => {
  const creditCount = statistics?.credit_transaction_count ?? 0;
  const teCount = statistics?.te_transaction_count ?? 0;
  const nonTunaiCount = statistics?.non_tunai_transaction_count ?? 0;
  
  const totalCount = creditCount + teCount + nonTunaiCount;
  
  const allQueriesLoaded =
    statistics?.credit_query_loaded &&
    statistics?.te_query_loaded &&
    statistics?.non_tunai_query_loaded;


  return (
    <Grid container spacing={3} sx={{ mb: 3 }}>
      <Grid item xs={12} sm={6} md={4}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Jumlah Transaksi
            </Typography>
            <Typography variant="h5">
              {customer?.violation_value_trx || "N/A"}
            </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={4}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Jumlah Nominal
            </Typography>
            <Typography variant="h5">
              {customer?.violation_value_nominal || "N/A"}
            </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={4}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Jumlah Gram
            </Typography>
            <Typography variant="h5">
              {customer?.violation_value_gram || "N/A"}
            </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Transaksi Kredit
            </Typography>
             <Typography variant="h5">
               {statistics?.credit_query_loaded ? (creditCount || "N/A") : "------"}
             </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Transaksi TE
            </Typography>
             <Typography variant="h5">
               {statistics?.te_query_loaded ? (teCount || "N/A") : "------"}
             </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Transaksi Non Tunai
            </Typography>
             <Typography variant="h5">
               {statistics?.non_tunai_query_loaded ? (nonTunaiCount || "N/A") : "------"}
             </Typography>
          </CardContent>
        </Card>
      </Grid>
      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Typography color="textSecondary" gutterBottom>
              Total Transaksi
            </Typography>
             <Typography variant="h5">
               {allQueriesLoaded ? (totalCount || 0) : "------"}
             </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={6}>
        <Card>
          <CardContent>
            <Typography variant="h6" mb={2}>
              Status CIF
            </Typography>
            <Grid container spacing={2}>
              <Grid item xs={6}>
                <Typography variant="body2" color="text.secondary">
                  Status
                </Typography>
                <Typography
                  variant="body1"
                  fontWeight="medium"
                  sx={{ textTransform: "capitalize" }}
                >
                  {customer?.status || "N/A"}
                </Typography>
              </Grid>
              <Grid item xs={6}>
                <Typography variant="body2" color="text.secondary">
                  Diperbarui Oleh
                </Typography>
                <Typography variant="body1" fontWeight="medium">
                  {customer?.updated_by || "N/A"}
                </Typography>
              </Grid>
              <Grid item xs={6}>
                <Typography variant="body2" color="text.secondary">
                  Waktu
                </Typography>
                <Typography variant="body1" fontWeight="medium">
                  {customer?.update_time
                    ? formatTimestamp(customer.update_time)
                    : "N/A"}
                </Typography>
              </Grid>
              <Grid item xs={6}>
                <Typography variant="body2" color="text.secondary">
                  Keterangan
                </Typography>
                <Typography
                  variant="body1"
                  fontWeight="medium"
                  sx={{ textTransform: "capitalize" }}
                >
                  {customer?.keterangan || "N/A"}
                </Typography>
              </Grid>
            </Grid>
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );
};

// CustomerDetail Component
interface CustomerDetailProps {
  cif?: string;
  customerData?: any;
}

const CustomerDetail: React.FC<CustomerDetailProps> = ({
  cif: cifProp,
  customerData: externalCustomerData,
}) => {
  const { cif: cifFromParams } = useParams<{ cif: string }>();
  const cif = cifProp || cifFromParams;
   const [activeTab, setActiveTab] = useState(-1);
  const [visitedTabs, setVisitedTabs] = useState({
    credit: false,
    te: false,
    nonTunai: false,
    evidenceGraph: false,
  });
  const [graphBackgroundTheme, setGraphBackgroundTheme] = useState<
    "dark" | "transparent"
  >("transparent");
  const [showAIAnalysis, setShowAIAnalysis] = useState(false);
  const [evidenceGraphData, setEvidenceGraphData] = useState<any>(null);
  const [communityGraphData, setCommunityGraphData] = useState<any>(null);
  const communityFetchedRef = useRef(false);

  const [aiAnalysis, setAiAnalysis] = useState<{
    summary: string;
    evidenceAnalysis?: string;
  } | null>(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);

  // Export loading states
  const [creditExportLoading, setCreditExportLoading] = useState(false);
  const [teExportLoading, setTeExportLoading] = useState(false);
  const [ntExportLoading, setNtExportLoading] = useState(false);

  // Credit Transactions state
  const [creditPagination, setCreditPagination] = useState<PaginationState>(
    createPaginationState(),
  );
  const [searchTerm, setSearchTerm] = useState("");
  const [creditSortOrder, setCreditSortOrder] = useState<"asc" | "desc">(
    "desc",
  );

  // TE Transactions state
  const [tePagination, setTePagination] = useState<PaginationState>(
    createPaginationState(),
  );
  const [searchTe, setSearchTe] = useState("");
  const [teSortOrder, setTeSortOrder] = useState<"asc" | "desc">("desc");

  // Non Tunai Transactions state
  const [ntPagination, setNtPagination] = useState<PaginationState>(
    createPaginationState(),
  );
  const [searchNt, setSearchNt] = useState("");
  const [ntSortOrder, setNtSortOrder] = useState<"asc" | "desc">("desc");

  // Fetch customer detail
  const { data: fetchedCustomerData, isLoading: isCustomerLoading } = useQuery({
    queryKey: ["customer-detail", cif],
    queryFn: () => {
      if (!cif) {
        throw new Error("CIF is required");
      }
      return customerAPI.getCustomerDetail(cif);
    },
    enabled: !!cif && !externalCustomerData,
    retry: 2,
    retryDelay: 1000,
  });

  // Fetch credit
  const { data: kreditQueryData } = useQuery({
    queryKey: ["customer-detail-kredit", cif],
    queryFn: () => {
      if (!cif) {
        throw new Error("CIF is required");
      }
      return customerAPI.getCustomerDetailKredit(cif);
    },
    enabled: !!cif && visitedTabs.credit,
    retry: 2,
    retryDelay: 1000,
    refetchOnMount: true,
    gcTime: 0,
  });

  // Fetch TE
  const { data: teQueryData } = useQuery({
    queryKey: ["customer-detail-te", cif],
    queryFn: () => {
      if (!cif) {
        throw new Error("CIF is required");
      }
      return customerAPI.getCustomerDetailTE(cif);
    },
    enabled: !!cif && visitedTabs.te,
    retry: 2,
    retryDelay: 1000,
    refetchOnMount: true,
    gcTime: 0,
  });

  const { data : nonTunaiQueryData } = useQuery({
    queryKey: ["customer-detail-non-tunai", cif],
    queryFn: () => {
      if (!cif) {
        throw new Error("CIF is required");
      }
      return customerAPI.getCustomerDetailNT(cif);
    },
    enabled: !!cif && visitedTabs.nonTunai,
    retry: 2,
    retryDelay: 1000,
    refetchOnMount: true,
    gcTime: 0,
  });

  const customerData = externalCustomerData || fetchedCustomerData;
  const customer = customerData?.customer || {};

  const creditTransactions = kreditQueryData?.data?.records || [];
  const teTransactions = teQueryData?.data?.records || [];
  const nonTunaiTransactions = nonTunaiQueryData?.data?.records || [];

  // Filter TE Transactions
  const filteredTransactions = useMemo(() => {
    return filterTeTransactions(teTransactions, searchTe, teSortOrder);
  }, [teTransactions, searchTe, teSortOrder]);

  // Filter Non Tunai Transactions
  const filteredNt = useMemo(() => {
    return filterNtTransactions(nonTunaiTransactions, searchNt, ntSortOrder);
  }, [nonTunaiTransactions, searchNt, ntSortOrder]);

  // Filter Credit Transactions
  const filteredData = useMemo(() => {
    return filterCreditTransactions(
      creditTransactions,
      searchTerm,
      creditSortOrder,
    );
  }, [creditTransactions, searchTerm, creditSortOrder]);

  const { data: evidenceGraphQueryData } = useQuery({
    queryKey: ["evidence-graph", cif],
    queryFn: () => customerAPI.getCustomerEvidenceGraph(cif as string),
    enabled: !!cif && visitedTabs.evidenceGraph,
    retry: 1,
    staleTime: Infinity,
  });

  useEffect(() => {
    setEvidenceGraphData(evidenceGraphQueryData ?? null);
  }, [evidenceGraphQueryData]);

  // Community graph
  const handleCommunityGraphFetch = useCallback(async () => {
    if (!cif) return;
    try {
      const result = await customerAPI.getCommunityEvidenceGraph(cif);
      setCommunityGraphData(result);
    } catch (error) {
      console.error("Failed to fetch community graph:", error);
    }
  }, [cif]);

  useEffect(() => {
    communityFetchedRef.current = false;
    setCommunityGraphData(null);
  }, [cif]);

  const generateAIAnalysis = async () => {
    if (aiAnalysis || aiLoading) return;
    if (!cif) {
      setAiError("CIF tidak tersedia");
      return;
    }
    if (!customerData) {
      setAiError("Customer data tidak tersedia");
      return;
    }

    setAiLoading(true);
    setAiError(null);

    try {
      const result = await chatService.fetchChatDataByCif(
        cif,
        evidenceGraphData?.data,
      );
      const data = result.data;
      const responses = Array.isArray(data) ? data : [data];
      const summary = responses
        .map((r) => {
          if (typeof r.response === "string") return r.response;
          if (Array.isArray(r.response))
            return r.response.map((s) => s.content).join("\n");
          if (typeof r.chatbot_response === "string") {
            try {
              const parsed = JSON.parse(r.chatbot_response);
              if (Array.isArray(parsed.response)) {
                return parsed.response.map((s: any) => s.content).join("\n");
              }
              if (typeof parsed.response === "string") return parsed.response;
            } catch {
              return r.chatbot_response;
            }
          }
          return "";
        })
        .filter((v: string) => !!v)
        .join("\n");
      setAiAnalysis({
        summary,
        evidenceAnalysis: evidenceGraphData?.data ? summary : undefined,
      });
    } catch (err) {
      console.error("Error generating AI analysis:", err);
      setAiError("Gagal menghasilkan analisis AI. Silakan coba lagi.");
    } finally {
      setAiLoading(false);
    }
  };

  useEffect(() => {
    if (showAIAnalysis) {
      generateAIAnalysis();
    }
  }, [showAIAnalysis]);

  const handleCreditExport = async () => {
    setCreditExportLoading(true);
    try {
      const rows = creditTransactions.map((c: any) => ({
        "No Kontrak": c.no_kontrak || "N/A",
        Status: c.status_rek || "N/A",
        "Tanggal & Waktu": c.tgl_transaksi
          ? new Date(c.tgl_transaksi).toLocaleString("id-ID")
          : "N/A",
        "Jumlah Transaksi Kredit": c.nilai_up
          ? new Intl.NumberFormat("id-ID", {
              style: "currency",
              currency: "IDR",
            }).format(c.nilai_up)
          : "N/A",
        "Kode Outlet": c.kode_outlet || "N/A",
        "Nama Outlet": c.nama_outlet || "N/A",
        "Kantor Cabang": c.branch_nm || "N/A",
        "Kantor Area": c.area_nm || "N/A",
        "Kantor Wilayah": c.region_nm || "N/A",
        Symptoms: c.symptoms || "N/A",
      }));
      await exportToXlsx(
        rows,
        "Transaksi Kredit",
        `Transaksi_Kredit_${cif}.xlsx`,
      );
    } catch (err) {
      console.error("Export failed:", err);
      alert("Gagal mengunduh data!");
    } finally {
      setCreditExportLoading(false);
    }
  };

  const handleTeExport = async () => {
    setTeExportLoading(true);
    try {
      const rows = teTransactions.map((c: any) => ({
        "Jenis Transaksi": c.jenis_transaksi || "N/A",
        "Tanggal & Waktu": c.create_date
          ? new Date(c.create_date).toLocaleString("id-ID")
          : "N/A",
        "CIF Awal": c.cif_awal || "N/A",
        "No Rekening Awal": c.no_rekening || "N/A",
        "No Rekening Tujuan": c.no_rekening_tujuan || "N/A",
        "CIF Tujuan": c.cif_tujuan || "N/A",
        "Nominal Transaksi (Rp)": c.nominal_trx
          ? new Intl.NumberFormat("id-ID", {
              style: "currency",
              currency: "IDR",
            }).format(c.nominal_trx)
          : "N/A",
        "Nominal Gramasi": c.berat_emas ? `${c.berat_emas} gram` : "N/A",
        Outlet: c.kode_outlet || "N/A",
        "Nama Outlet": c.nama_outlet || "N/A",
        "Symptoms ": c.symptoms_chip || "N/A",
      }));
      await exportToXlsx(rows, "Transaksi TE", `Transaksi_TE_${cif}.xlsx`);
    } catch (err) {
      console.error("Export failed:", err);
      alert("Gagal mengunduh data!");
    } finally {
      setTeExportLoading(false);
    }
  };

  const handleNtExport = async () => {
    setNtExportLoading(true);
    try {
      const rows = nonTunaiTransactions.map((c: any) => ({
        CIF: c.cif || "N/A",
        "No Kontrak": c.no_kontrak || "N/A",
        "Tanggal & Waktu": c.create_date
          ? new Date(c.create_date).toLocaleString("id-ID")
          : "N/A",
        "No Rek Bank": c.no_rek_bank || "N/A",
        "No Rek Bank Karyawan": c.no_rek_bank_karyawan || "N/A",
        "Jumlah UP": c.up
          ? new Intl.NumberFormat("id-ID", {
              style: "currency",
              currency: "IDR",
            }).format(c.up)
          : "N/A",

        "Nama Outlet": c.sub_branch_nm || "N/A",
        "Kode Outlet": c.kode_outlet || "N/A",
        Symptoms: c.symptoms || "N/A",
      }));
      await exportToXlsx(
        rows,
        "Transaksi Non Tunai",
        `Transaksi_NonTunai_${cif}.xlsx`,
      );
    } catch (err) {
      console.error("Export failed:", err);
      alert("Gagal mengunduh data!");
    } finally {
      setNtExportLoading(false);
    }
  };

  return (
    <Box sx={{ p: 3, width: "100%", boxSizing: "border-box" }}>
      {isCustomerLoading || !customerData ? (
        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            gap: 2,
            minHeight: "70vh",
          }}
        >
          <CircularProgress />
          <Typography variant="body2" color="text.secondary">
            Memuat data nasabah...
          </Typography>
        </Box>
      ) : (
        <>
          {/* Customer Info Cards */}
          <CustomerInfoCards customer={customer} />

          {/* Evidence Summary */}
          <EvidenceSummary
            customer={customer}
            statistics={{
              ...customerData?.statistics,
              credit_transaction_count:
                kreditQueryData?.data?.statistics?.total_credit_count ??
                creditTransactions.length,
              te_transaction_count: teTransactions.length,
              non_tunai_transaction_count: nonTunaiTransactions.length,
              credit_query_loaded: !!kreditQueryData,
              te_query_loaded: !!teQueryData,
              non_tunai_query_loaded: !!nonTunaiQueryData,
            }}
          />

          {/* Tabs for different views */}
          <Card>
            <CardContent>
              <Tabs
                value={activeTab}
                onChange={(_, newValue) => {
                  const tabIndex = Number(newValue);
                  setActiveTab(tabIndex);
                  setVisitedTabs((prev) => ({
                    ...prev,
                    ...(tabIndex === 0 ? { credit: true } : {}),
                    ...(tabIndex === 1 ? { te: true } : {}),
                    ...(tabIndex === 2 ? { nonTunai: true } : {}),
                    ...(tabIndex === 3 ? { evidenceGraph: true } : {}),
                  }));
                  if (tabIndex === 4 && !communityFetchedRef.current) {
                    communityFetchedRef.current = true;
                    handleCommunityGraphFetch();
                  }
                }}
                sx={{ mb: 3 }}
                textColor="primary"
                indicatorColor="primary"
              >
                <Tab
                  label="Transaksi Kredit"
                  sx={{
                    '& .MuiTab-textColor': { color: 'black' },
                    '&.Mui-selected .MuiTab-textColor': { color: 'primary.main' },
                  }}
                />
                <Tab
                  label="Transaksi TE"
                  sx={{
                    '& .MuiTab-textColor': { color: 'black' },
                    '&.Mui-selected .MuiTab-textColor': { color: 'primary.main' },
                  }}
                />
                <Tab
                  label="Transaksi Non Tunai"
                  sx={{
                    '& .MuiTab-textColor': { color: 'black' },
                    '&.Mui-selected .MuiTab-textColor': { color: 'primary.main' },
                  }}
                />
                <Tab
                  label="Grafik Bukti & Analisis AI"
                  sx={{
                    '& .MuiTab-textColor': { color: 'black' },
                    '&.Mui-selected .MuiTab-textColor': { color: 'primary.main' },
                  }}
                />
                <Tab
                  label="Grafik Bukti Komunitas"
                  sx={{
                    '& .MuiTab-textColor': { color: 'black' },
                    '&.Mui-selected .MuiTab-textColor': { color: 'primary.main' },
                  }}
                />
              </Tabs>
              {activeTab === -1 && (
                <Box sx={{ mt: 1, textAlign: 'center', typography: 'body2', color: 'text.secondary' }}>
                  Silahkan Klik Menu Label Untuk Menampilkan Data !!!
                </Box>
              )}

              {/* Credit Transactions Tab */}
              {activeTab === 0 && (
                <CreditTransactionsTable
                  data={filteredData}
                  pagination={creditPagination}
                  onPaginationChange={(updates) =>
                    setCreditPagination((prev) => ({ ...prev, ...updates }))
                  }
                  searchTerm={searchTerm}
                  onSearchChange={setSearchTerm}
                  sortOrder={creditSortOrder}
                  onSortChange={() =>
                    setCreditSortOrder((prev) =>
                      prev === "asc" ? "desc" : "asc",
                    )
                  }
                  onExport={handleCreditExport}
                  isExportLoading={creditExportLoading}
                />
              )}

              {/* TE Transactions Tab */}
              {activeTab === 1 && (
                <TeTransactionsTable
                  data={filteredTransactions}
                  pagination={tePagination}
                  onPaginationChange={(updates) =>
                    setTePagination((prev) => ({ ...prev, ...updates }))
                  }
                  searchTerm={searchTe}
                  onSearchChange={setSearchTe}
                  sortOrder={teSortOrder}
                  onSortChange={() =>
                    setTeSortOrder((prev) => (prev === "asc" ? "desc" : "asc"))
                  }
                  onExport={handleTeExport}
                  isExportLoading={teExportLoading}
                />
              )}

              {/* Non Tunai Transactions Tab */}
              {activeTab === 2 && (
                <NonTunaiTransactionsTable
                  data={filteredNt}
                  pagination={ntPagination}
                  onPaginationChange={(updates) =>
                    setNtPagination((prev) => ({ ...prev, ...updates }))
                  }
                  searchTerm={searchNt}
                  onSearchChange={setSearchNt}
                  sortOrder={ntSortOrder}
                  onSortChange={() =>
                    setNtSortOrder((prev) => (prev === "asc" ? "desc" : "asc"))
                  }
                  onExport={handleNtExport}
                  isExportLoading={ntExportLoading}
                />
              )}

              {/* Evidence Graph & AI Analysis Tab */}
              {activeTab === 3 && cif && (
                 <EvidenceGraphTab
                   cif={cif}
                   customerData={customerData}
                   evidenceGraphData={evidenceGraphData}
                   showAIAnalysis={showAIAnalysis}
                   onToggleAIAnalysis={() => {
                     setShowAIAnalysis((prev) => !prev);
                   }}
                   graphBackgroundTheme={graphBackgroundTheme}
                   onBackgroundThemeChange={setGraphBackgroundTheme}
                   aiAnalysis={aiAnalysis}
                   aiLoading={aiLoading}
                   aiError={aiError}
                   onGenerateAIAnalysis={generateAIAnalysis}
                   creditTransactions={creditTransactions}
                   teTransactions={teTransactions}
                   nonTunaiTransactions={nonTunaiTransactions}
                 />
              )}

              {/* Community Evidence Graph Tab */}
              {activeTab === 4 && cif && (
                <CommunityEvidenceGraphTab
                  cif={cif}
                  customerData={customerData}
                  communityGraphData={communityGraphData}
                  graphBackgroundTheme={graphBackgroundTheme}
                  onBackgroundThemeChange={setGraphBackgroundTheme}
                />
              )}
            </CardContent>
          </Card>
        </>
      )}
    </Box>
  );
};

export default CustomerDetail;
