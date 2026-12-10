import React, { useState, useMemo, useEffect } from "react";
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
  ButtonGroup,
  CircularProgress,
} from "@mui/material";
import PersonIcon from "@mui/icons-material/Person";
import StoreIcon from "@mui/icons-material/Store";
import { SaveAltOutlined as SaveAltOutlinedIcon } from "@mui/icons-material";
import { useQuery } from "@tanstack/react-query";
import { employeeAPI } from "../../services/api";
import { ThreeDot } from "react-loading-indicators";
import {
  TablePaginationFooter,
  RowsPerPageSelector,
  SearchInput,
  SortableHeader,
  Transaction,
  PaginationState,
  calculatePagination,
  createPaginationState,
  filterNonTunaiTransactions,
  filterTransactionsByFields,
  formatCurrency,
  formatTimestamp,
  handleRowsPerPageChange,
  renderCustomerSymptoms,
} from "../../components/customerDetail/customerDetailShared";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  Legend,
  ResponsiveContainer,
  Label,
} from "recharts";

const filterTransaksiKredit = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
): Transaction[] =>
  filterTransactionsByFields(
    transactions,
    searchTerm,
    sortOrder,
    "tgl_transaksi",
    ["no_kontrak", "cif"],
  );

const filterKreditNasabah = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
): Transaction[] =>
  filterNonTunaiTransactions(
    transactions,
    searchTerm,
    sortOrder,
    "tgl_transaksi",
  );

// Format date helper
const formatDate = (dateString?: string): string => {
  if (!dateString) return "N/A";
  try {
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return "Invalid Date";
    const day = String(date.getDate()).padStart(2, "0");
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const year = date.getFullYear();
    return `${day}/${month}/${year}`;
  } catch {
    return dateString;
  }
};

// Extracted symptoms rendering helper

// Transaksi Kredit Pegawai
const TransaksiKreditPegawaiTable = ({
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
  const { totalPages, startIndex, endIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );

  const paginatedData = data.slice(startIndex, endIndex);

  const cellStyle = {
    borderRight: "1px solid #e0e0e0",
    borderBottom: "1px solid #e0e0e0",
  };

  const cellHeaderStyle = {
    ...cellStyle,
    backgroundColor: "#FFFFFF",
    color: "black",
    fontWeight: 700,
    whiteSpace: "nowrap" as const,
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        Transaksi Kredit Pegawai ({data.length})
      </Typography>
      <Box
        sx={{ display: "flex", justifyContent: "space-between", mb: 2, gap: 1 }}
      >
        <RowsPerPageSelector
          value={pagination.rowsPerPageDisplay}
          onChange={(val) => handleRowsPerPageChange(val, onPaginationChange)}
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
          placeholder="CIF/No Kontrak"
          value={searchTerm}
          onChange={onSearchChange}
          onClear={() => onSearchChange("")}
        />
      </Box>

      {isExportLoading ? (
        <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
          <Typography variant="subtitle1" sx={{ mb: 2 }}>
            Downloading...
          </Typography>
          <CircularProgress />
        </Box>
      ) : (
        (() => {
          if (paginatedData.length > 0) {
            return (
              <TableContainer component={Paper}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell sx={cellHeaderStyle}>No</TableCell>
                      <TableCell sx={cellHeaderStyle}>Dibuat Oleh</TableCell>
                      <TableCell sx={cellHeaderStyle}>
                        Diperbarui Oleh
                      </TableCell>
                      <TableCell sx={cellHeaderStyle}>Disetujui Oleh</TableCell>
                      <TableCell sx={cellHeaderStyle}>
                        Dianalisis Oleh
                      </TableCell>
                      <TableCell sx={cellHeaderStyle}>
                        <SortableHeader
                          label="Tgl Transaksi"
                          sortOrder={sortOrder}
                          onSort={onSortChange}
                        />
                      </TableCell>
                      <TableCell sx={cellHeaderStyle}>Tanggal Dibuat</TableCell>
                      <TableCell sx={cellHeaderStyle}>
                        Tanggal Diperbarui
                      </TableCell>
                      <TableCell sx={cellHeaderStyle}>CIF</TableCell>
                      <TableCell sx={cellHeaderStyle}>No Kontrak</TableCell>
                      <TableCell sx={cellHeaderStyle}>Deskripsi </TableCell>
                      <TableCell sx={cellHeaderStyle}>Up</TableCell>
                      <TableCell sx={cellHeaderStyle}>Nama Outlet</TableCell>
                      <TableCell sx={cellHeaderStyle}>Nama Cabang</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {paginatedData.map((transaction, index) => (
                      <TableRow
                        key={`${transaction.no_kontrak}-${transaction.create_date}`}
                      >
                        <TableCell
                          sx={{
                            ...cellStyle,
                            minWidth: "70px",
                            width: "70px",
                            whiteSpace: "nowrap",
                            textAlign: "center",
                          }}
                        >
                          {startIndex + index + 1}
                        </TableCell>

                        <TableCell sx={cellStyle}>
                          {transaction.create_by}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.update_by}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.approval_by)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.analyzed_by)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.tgl_transaksi)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.create_date)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.update_date)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.cif || "N/A"}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.no_kontrak || "N/A"}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.description || "N/A"}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatCurrency(transaction.up)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.sub_branch_nm || "N/A"}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.branch_nm || "N/A"}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            );
          }
          return (
            <Typography
              variant="body2"
              color="text.secondary"
              align="center"
              sx={{ py: 4 }}
            >
              Tidak Ditemukan Transaksi Kredit Pegawai
            </Typography>
          );
        })()
      )}
      <TablePaginationFooter
        summary={`Menampilkan ${startIndex + 1} ke ${Math.min(endIndex, data.length)} dari ${data.length} Data`}
        totalPages={totalPages}
        page={pagination.page}
        onPageChange={(p) => onPaginationChange({ page: p })}
      />
    </Box>
  );
};

// Kredit Nasabah Sebagai Pegawai
const KreditNasabahTable = ({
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
  const { totalPages, startIndex, endIndex } = calculatePagination(
    data.length,
    pagination.page,
    pagination.rowsPerPage,
  );
  const paginatedData = data.slice(startIndex, endIndex);

  const cellStyle = {
    borderRight: "1px solid #e0e0e0",
    borderBottom: "1px solid #e0e0e0",
  };

  const cellHeaderStyle = {
    ...cellStyle,
    backgroundColor: "#FFFFFF",
    color: "black",
    fontWeight: 700,
    whiteSpace: "nowrap" as const,
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        Kredit Nasabah ({data.length})
      </Typography>

      <Box
        sx={{ display: "flex", justifyContent: "space-between", mb: 2, gap: 1 }}
      >
        <RowsPerPageSelector
          value={pagination.rowsPerPageDisplay}
          onChange={(val) => handleRowsPerPageChange(val, onPaginationChange)}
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
          placeholder="Nomor Kontrak/Kode Outlet"
          value={searchTerm}
          onChange={onSearchChange}
          onClear={() => onSearchChange("")}
        />
      </Box>

      {(() => {
        if (isExportLoading) {
          return (
            <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
              <Typography variant="subtitle1" sx={{ mb: 2 }}>
                Downloading...
              </Typography>
              <CircularProgress />
            </Box>
          );
        }
        if (paginatedData.length > 0) {
          return (
            <TableContainer component={Paper}>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell sx={cellHeaderStyle}>No</TableCell>
                    <TableCell sx={cellHeaderStyle}>No Kontrak</TableCell>
                    <TableCell sx={cellHeaderStyle}>Jumlah Transaksi Kredit</TableCell>
                    <TableCell sx={cellHeaderStyle}>
                      <SortableHeader
                        label="Tgl_Transaksi"
                        sortOrder={sortOrder}
                        onSort={onSortChange}
                      />
                    </TableCell>
                    <TableCell sx={cellHeaderStyle}>Nama Outlet</TableCell>
                    <TableCell sx={cellHeaderStyle}>Kode Outlet</TableCell>
                  </TableRow>
                </TableHead>
<TableBody>
                  {paginatedData.map((transaction, index) => {
                    const transactionKey = `${transaction.cif}-${transaction.no_kontrak}-${transaction.create_date}`;
                    return (
                      <TableRow key={transactionKey}>
                           <TableCell
                           sx={{
                             ...cellStyle,
                             minWidth: "70px",
                             width: "70px",
                             whiteSpace: "nowrap",
                             textAlign: "center",
                           }}
                         >
                           {startIndex + index + 1}
                         </TableCell>
                        <TableCell sx={cellStyle}>{transaction.no_kontrak || "N/A"}</TableCell>
                        <TableCell sx={cellStyle}>
                          {formatCurrency(transaction.nilai_up)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {formatTimestamp(transaction.tgl_transaksi)}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.nama_outlet || "N/A"}
                        </TableCell>
                        <TableCell sx={cellStyle}>
                          {transaction.kode_outlet || "N/A"}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </TableContainer>
          );
        }
        return (
          <Typography
            variant="body2"
            color="text.secondary"
            align="center"
            sx={{ py: 4 }}
          >
            Tidak Ditemukan Kredit Nasabah
          </Typography>
        );
      })()}

      <TablePaginationFooter
        summary={`Showing ${startIndex + 1} to ${Math.min(endIndex, data.length)} of ${data.length} entries`}
        totalPages={totalPages}
        page={pagination.page}
        onPageChange={(p) => onPaginationChange({ page: p })}
      />
    </Box>
  );
};

// Customer Info Cards Component
const CustomerInfoCards = ({ data }: { data: any }) => (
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
                NIK
              </Typography>
              <Typography variant="body1" fontWeight="medium">
                {data?.nik_pendek || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Symptoms
              </Typography>
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
                {renderCustomerSymptoms(data?.symptoms, data?.nik_pendek)}
              </Box>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Tanggal Deteksi
              </Typography>
              <Typography variant="body1">
                {formatDate(data?.detection_date)}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                CIF
              </Typography>
              <Typography variant="body1">{data?.cif || "N/A"}</Typography>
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
                {data?.sub_branch_nm || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Nama Cabang
              </Typography>
              <Typography variant="body1">
                {data?.branch_nm || "N/A"}
              </Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Daerah
              </Typography>
              <Typography variant="body1">{data?.area_nm || "N/A"}</Typography>
            </Grid>
            <Grid item xs={6}>
              <Typography variant="body2" color="text.secondary">
                Wilayah
              </Typography>
              <Typography variant="body1">
                {data?.region_nm || "N/A"}
              </Typography>
            </Grid>
          </Grid>
        </CardContent>
      </Card>
    </Grid>
  </Grid>
);

// CustomerDetail Component
interface CustomerPegawaiDetailProps {
  nik_pendek?: string;
}

const CustomerPegawaiDetail: React.FC<CustomerPegawaiDetailProps> = ({
  nik_pendek: nik_pendekProp,
}) => {
  const { nik_pendek: nik_pendekFromParams } = useParams<{
    nik_pendek: string;
  }>();
  const nik_pendek = nik_pendekProp || nik_pendekFromParams;
  const [activeTab, setActiveTab] = useState(0);

  const [trendGroupBy, setTrendGroupBy] = useState<
    "harian" | "mingguan" | "bulanan"
  >("harian");

  const [bjGroupBy, setBjGroupBy] = useState<"harian" | "mingguan" | "bulanan">(
    "harian",
  );

  // Transaksi Kredit Pegawai state
  const [tePagination, setTePagination] = useState<PaginationState>(
    createPaginationState(),
  );
  const [searchTransaksiKredit, setSearchTransaksiKredit] = useState("");
  const [teSortOrder, setTeSortOrder] = useState<"asc" | "desc">("desc");
  const [teExportLoading, setTeExportLoading] = useState(false);

  // Transaksi Nasabah state
  const [ntPagination, setNtPagination] = useState<PaginationState>(
    createPaginationState(),
  );
  const [searchKreditNasabah, setSearchKreditNasabah] = useState("");
  const [kreditNasabahSortOrder, setKreditNasabahSortOrder] = useState<
    "asc" | "desc"
  >("desc");
  const [ntExportLoading, setNtExportLoading] = useState(false);

  const [minLoading, setMinLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setMinLoading(false), 2000);
    return () => clearTimeout(timer);
  }, []);

  // Fetch customer detail
  const { data: employeesData, isLoading: isCustomerLoading } = useQuery({
    queryKey: ["employee-detail", nik_pendek],
    queryFn: () => {
      if (!nik_pendek) {
        throw new Error("NIK Pendek is required");
      }
      return employeeAPI.getEmployeeDetail(nik_pendek);
    },
    enabled: !!nik_pendek,
    retry: 2,
    retryDelay: 1000,
  });

  const { data: karyawanCreditData } = useQuery({
    queryKey: ["employee-detail-karyawan", nik_pendek],
    queryFn: () => {
      if (!nik_pendek) {
        throw new Error("NIK Pendek is required");
      }
      return employeeAPI.getCreditDataEmployee(nik_pendek);
    },
    enabled: !!nik_pendek,
    retry: 2,
    retryDelay: 1000,
  });

  const cif = employeesData?.[0]?.cif || employeesData?.cif;

  const { data: chartData, isLoading: chartLoading } = useQuery({
    queryKey: ["credit-trend-chart", nik_pendek, trendGroupBy],
    queryFn: () => {
      if (!nik_pendek) {
        throw new Error("NIK Pendek is required");
      }
      return employeeAPI.getUpKontrak(nik_pendek, trendGroupBy);
    },
    enabled: !!nik_pendek,
    retry: 2,
    retryDelay: 1000,
  });

  const sortedChartData = useMemo(() => {
    if (!chartData?.[trendGroupBy] || chartData[trendGroupBy].length === 0)
      return chartData;

    const data = chartData[trendGroupBy];
    const first = new Date(data[0].terakhir_date).getTime();
    const last = new Date(data[data.length - 1].terakhir_date).getTime();

    if (first > last) {
      return {
        ...chartData,
        [trendGroupBy]: [...data].reverse(),
      };
    }

    return chartData;
  }, [chartData, trendGroupBy]);

  const { data: bjData, isLoading: bjLoading } = useQuery({
    queryKey: ["bj-chart", bjGroupBy],
    queryFn: () => {
      if (!nik_pendek) {
        throw new Error("NIK Pendek is required");
      }
      return employeeAPI.getBj(bjGroupBy);
    },
    enabled: !!nik_pendek,
    retry: 2,
    retryDelay: 1000,
  });

  const bjChartData = bjData?.[bjGroupBy] || [];

  const { data: nasabahCreditData } = useQuery({
    queryKey: ["credit-data-nasabah", cif],
    queryFn: () => {
      if (!cif) {
        throw new Error("CIF is required");
      }
      return employeeAPI.getCreditDataNasabahEmployee(cif);
    },
    enabled: !!cif,
    retry: 2,
    retryDelay: 1000,
  });

  const nasabahCreditTransactions = Array.isArray(nasabahCreditData)
    ? nasabahCreditData
    : [];

  const pegawaiCreditTransactions = Array.isArray(karyawanCreditData)
    ? karyawanCreditData
    : [];

  const employees = employeesData?.[0] || {};

  const handleTeExport = async () => {
    setTeExportLoading(true);
    try {
      const mod = await import("xlsx");
      const XLSX = mod.default || mod;
      const rows = pegawaiCreditTransactions.map((c: any) => ({
        "Dibuat Oleh": c.create_by || "N/A",
        "Diperbarui Oleh": c.update_by || "N/A",
        "Disetujui Oleh": c.approval_by || "N/A",
        "Dianalisis Oleh": c.analyzed_by || "N/A",
        "Tgl Transaksi": c.tgl_transaksi
          ? new Date(c.tgl_transaksi).toLocaleString("id-ID")
          : "N/A",
        "Tanggal Dibuat": c.create_date
          ? new Date(c.create_date).toLocaleString("id-ID")
          : "N/A",
        "Tanggal Diperbarui": c.update_date
          ? new Date(c.update_date).toLocaleString("id-ID")
          : "N/A",
        CIF: c.cif || "N/A",
        "No Kontrak": c.no_kontrak || "N/A",
        Deskripsi: c.description || "N/A",
        Up: c.up ? formatCurrency(c.up) : "N/A",
        "Nama Outlet": c.sub_branch_nm || "N/A",
        "Nama Cabang": c.branch_nm || "N/A",
      }));
      const ws = XLSX.utils.json_to_sheet(rows);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Transaksi Kredit Pegawai");
      XLSX.writeFile(wb, `Transaksi_Kredit_Pegawai_${nik_pendek}.xlsx`);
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
      const mod = await import("xlsx");
      const XLSX = mod.default || mod;
      const rows = nasabahCreditTransactions.map((c: any) => ({
        "No Kontrak": c.no_kontrak || "N/A",
        "Jumlah Transaksi Kredit": c.nilai_up
          ? formatCurrency(c.nilai_up)
          : "N/A",
        "Tanggal & Waktu": c.tgl_transaksi
          ? new Date(c.tgl_transaksi).toLocaleString("id-ID")
          : "N/A",
        "Nama Outlet": c.nama_outlet || "N/A",
        "Kode Outlet": c.kode_outlet || "N/A",
      }));
      const ws = XLSX.utils.json_to_sheet(rows);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Kredit Nasabah");
      XLSX.writeFile(wb, `Kredit_Nasabah_${nik_pendek}.xlsx`);
    } catch (err) {
      console.error("Export failed:", err);
      alert("Gagal mengunduh data!");
    } finally {
      setNtExportLoading(false);
    }
  };

  // Filter Transaksi kredit pegawai
  const filteredTransaksiKredit = useMemo(() => {
    return filterTransaksiKredit(
      pegawaiCreditTransactions,
      searchTransaksiKredit,
      teSortOrder,
    );
  }, [pegawaiCreditTransactions, searchTransaksiKredit, teSortOrder]);

  // Filter Transaksi Nasabah
  const filteredKreditNasabah = useMemo(() => {
    return filterKreditNasabah(
      nasabahCreditTransactions,
      searchKreditNasabah,
      kreditNasabahSortOrder,
    );
  }, [nasabahCreditTransactions, searchKreditNasabah, kreditNasabahSortOrder]);

  return isCustomerLoading || !employees || minLoading ? (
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
        Memuat data karyawan...
      </Typography>
    </Box>
  ) : (
    <Box sx={{ p: 3, width: "100%", boxSizing: "border-box" }}>
      {/* Customer masi Cards */}
      <CustomerInfoCards data={employees} />
      {/* Tabs for different views */}
      <Card>
        <CardContent>
          <Tabs
            value={activeTab}
            onChange={(_, newValue) => setActiveTab(newValue)}
            sx={{ mb: 3 }}
          >
            <Tab label="Chart Transaksi Kredit" />
            <Tab label="Transaksi Kredit Sebagai Pegawai" />
            <Tab label="Kredit Sebagai Nasabah" />
          </Tabs>

          {/* Chart Transaksi Kredit */}
          {activeTab === 0 && (
            <Box>
              <Box sx={{ mb: 2 }}>
                <ButtonGroup variant="outlined" size="small">
                  <Button
                    variant={
                      trendGroupBy === "harian" ? "contained" : "outlined"
                    }
                    onClick={() => {
                      setTrendGroupBy("harian");
                      setBjGroupBy("harian"); // atau nilai lain sesuai kebutuhanmu
                    }}
                  >
                    Hari
                  </Button>
                  <Button
                    variant={
                      trendGroupBy === "mingguan" ? "contained" : "outlined"
                    }
                    onClick={() => {
                      setTrendGroupBy("mingguan");
                      setBjGroupBy("mingguan");
                    }}
                  >
                    Minggu
                  </Button>
                  <Button
                    variant={
                      trendGroupBy === "bulanan" ? "contained" : "outlined"
                    }
                    onClick={() => {
                      setTrendGroupBy("bulanan");
                      setBjGroupBy("bulanan");
                    }}
                  >
                    Bulan
                  </Button>
                </ButtonGroup>
              </Box>
              {chartLoading && (
                <Typography variant="body2" color="text.secondary">
                  Memuat data chart...
                </Typography>
              )}
              {chartData?.[trendGroupBy]?.length > 0 && (
                <Box sx={{ width: "100%", height: 400 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Total UP
                  </Typography>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={sortedChartData[trendGroupBy]}
                      // PERBAIKAN 1: left diubah ke 60 (atau 80 jika masih mepet) agar angka Rp tidak terpotong
                      margin={{ top: 30, right: 30, left: 60, bottom: 60 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis
                        dataKey="terakhir_date"
                        angle={-45}
                        textAnchor="end"
                        height={80}
                        tickFormatter={(value) => formatDate(value)}
                      />

                      {/* PERBAIKAN 2: Mengubah domain dan mempersingkat teks skala sumbu Y */}
                      <YAxis
                        yAxisId="left"
                        orientation="left"
                        domain={[0, (dataMax: number) => dataMax * 1.15]} // Memberikan ruang 15% di atas bar tertinggi
                        tickFormatter={(value) => {
                          if (value >= 1_000_000_000)
                            return `Rp ${(value / 1_000_000_000).toFixed(1)} M`;
                          if (value >= 1_000_000)
                            return `Rp ${(value / 1_000_000).toFixed(1)} Jt`;
                          return `Rp ${value}`;
                        }}
                      >
                        {/* Menggeser posisi judul label sumbu Y agar tidak saling bertubrukan */}
                        <Label
                          value="Total UP"
                          angle={-90}
                          position="insideLeft"
                          offset={-40}
                          style={{ textAnchor: "middle" }}
                        />
                      </YAxis>

                      <RechartsTooltip
                        labelFormatter={(value) =>
                          `Tanggal: ${formatDate(value)}`
                        }
                        formatter={(value: number, name: string) => [
                          formatCurrency(value), // Di sini data yang disorot (Tooltip) tetap memuat angka penuh asli
                          name,
                        ]}
                      />
                      <Legend />
                      <Bar
                        yAxisId="left"
                        dataKey="total_up"
                        name="Total UP"
                        fill="#FA965A"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </Box>
              )}
              {chartData?.[trendGroupBy]?.length > 0 && (
                <Box sx={{ width: "100%", height: 400, mt: 4 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Jumlah Kontrak
                  </Typography>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={sortedChartData[trendGroupBy]}
                      // Margin left dinaikkan sedikit (ke 40 atau 50) agar angka "Jumlah Kontrak" tidak terpotong di kiri
                      margin={{ top: 20, right: 30, left: 40, bottom: 60 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis
                        dataKey="terakhir_date"
                        angle={-45}
                        textAnchor="end"
                        height={80}
                        tickFormatter={(value) => formatDate(value)}
                      />

                      {/* PERUBAHAN DI SINI: Mengubah right menjadi left */}
                      <YAxis
                        yAxisId="left"
                        orientation="left"
                        domain={[0, "dataMax"]}
                      >
                        <Label
                          value="Jumlah Kontrak"
                          angle={-90}
                          position="insideLeft"
                          offset={-10} // Mengatur jarak teks agar tidak menempel dengan angka skala
                          style={{ textAnchor: "middle" }}
                        />
                      </YAxis>

                      <RechartsTooltip
                        labelFormatter={(value) =>
                          `Tanggal: ${formatDate(value)}`
                        }
                        formatter={(value: number, name: string) => [
                          value,
                          name,
                        ]}
                      />
                      <Legend />

                      {/* PERUBAHAN DI SINI: SINKRONKAN yAxisId menjadi left */}
                      <Bar
                        yAxisId="left"
                        dataKey="jumlah_kontrak"
                        name="Jumlah Kontrak"
                        fill="#8884d8"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </Box>
              )}
              {bjChartData.length > 0 && (
                <Box sx={{ width: "100%", height: 400, mt: 4 }}>
                  <Box
                    sx={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      mb: 1,
                    }}
                  >
                    <Typography variant="subtitle2" gutterBottom>
                      Jumlah Barang Jaminan
                    </Typography>
                  </Box>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={bjChartData}
                      margin={{ top: 20, right: 30, left: 40, bottom: 60 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis
                        dataKey="terakhir_date"
                        angle={-45}
                        textAnchor="end"
                        height={80}
                        tickFormatter={(value) => formatDate(value)}
                      />
                      <YAxis
                        yAxisId="left"
                        orientation="left"
                        domain={[0, "dataMax"]}
                      >
                        <Label
                          value="Jumlah Barang Jaminan"
                          angle={-90}
                          position="insideLeft"
                          offset={-10}
                          style={{ textAnchor: "middle" }}
                        />
                      </YAxis>
                      <RechartsTooltip
                        labelFormatter={(value) =>
                          `Tanggal: ${formatDate(value)}`
                        }
                        formatter={(value: number, name: string) => [
                          value,
                          name,
                        ]}
                      />
                      <Legend />
                      <Bar
                        yAxisId="left"
                        dataKey="tot_bj"
                        name="Jumlah Barang Jaminan"
                        fill="#eb0c0c"
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </Box>
              )}
              {!bjLoading && !bjChartData.length && (
                <Typography variant="body2" color="text.secondary">
                  Tidak ada data chart Barang Jaminan
                </Typography>
              )}
              {!chartLoading && !chartData?.[trendGroupBy]?.length && (
                <Typography variant="body2" color="text.secondary">
                  Tidak ada data chart
                </Typography>
              )}
            </Box>
          )}

          {/* Transaksi Kredit Sebagai Pegawai */}
          {activeTab === 1 && (
            <TransaksiKreditPegawaiTable
              data={filteredTransaksiKredit}
              pagination={tePagination}
              onPaginationChange={(updates) =>
                setTePagination((prev) => ({ ...prev, ...updates }))
              }
              searchTerm={searchTransaksiKredit}
              onSearchChange={setSearchTransaksiKredit}
              sortOrder={teSortOrder}
              onSortChange={() =>
                setTeSortOrder((prev) => (prev === "asc" ? "desc" : "asc"))
              }
              onExport={handleTeExport}
              isExportLoading={teExportLoading}
            />
          )}

          {/* Transaksi Kredit Sebagai Nasabah */}
          {activeTab === 2 && (
            <KreditNasabahTable
              data={filteredKreditNasabah}
              pagination={ntPagination}
              onPaginationChange={(updates) =>
                setNtPagination((prev) => ({ ...prev, ...updates }))
              }
              searchTerm={searchKreditNasabah}
              onSearchChange={setSearchKreditNasabah}
              sortOrder={kreditNasabahSortOrder}
              onSortChange={() =>
                setKreditNasabahSortOrder((prev) =>
                  prev === "asc" ? "desc" : "asc",
                )
              }
              onExport={handleNtExport}
              isExportLoading={ntExportLoading}
            />
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default CustomerPegawaiDetail;
