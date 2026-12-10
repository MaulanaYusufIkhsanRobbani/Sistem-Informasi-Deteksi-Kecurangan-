import React from "react";
import {
  Box,
  Button,
  Chip,
  IconButton,
  InputAdornment,
  MenuItem,
  Select,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import {
  ArrowDownward as ArrowDownwardIcon,
  ArrowUpward as ArrowUpwardIcon,
  Clear as ClearIcon,
  Search as SearchIcon,
} from "@mui/icons-material";

export interface Transaction {
  [key: string]: any;
}

export interface SearchParams {
  description: string;
  no_kontrak: string;
  no_rek_bank: string;
  up: string;
  up_raw: string;
  search: string;
  isNumericSearch: boolean;
  searchNominal: string;
}

export interface TableColumn {
  label: string;
  sortable?: boolean;
  render: (row: Transaction, index: number) => React.ReactNode;
}

export interface PaginationState {
  page: number;
  rowsPerPage: number;
  rowsPerPageDisplay: string;
}

export const createPaginationState = (
  initialRowsPerPage = 10,
): PaginationState => ({
  page: 1,
  rowsPerPage: initialRowsPerPage,
  rowsPerPageDisplay: "",
});

export const calculatePagination = (
  totalItems: number,
  page: number,
  rowsPerPage: number,
) => {
  const totalPages = Math.ceil(totalItems / rowsPerPage);
  const startIndex = (page - 1) * rowsPerPage;
  const endIndex = startIndex + rowsPerPage;
  return { totalPages, startIndex, endIndex };
};

export const handleRowsPerPageChange = (
  val: string,
  onPaginationChange: (updates: Partial<PaginationState>) => void,
) => {
  onPaginationChange({
    rowsPerPageDisplay: val,
    rowsPerPage: val === "" ? 10 : Number(val),
  });
  onPaginationChange({ page: 1 });
};

export const matchesNumericValue = (
  value: string,
  rawValue: string,
  searchNominal: string,
): boolean => {
  return (
    value.includes(searchNominal) ||
    rawValue.includes(searchNominal) ||
    (searchNominal === "0" && rawValue === "N/A")
  );
};

export const matchesNtSearch = (params: SearchParams): boolean => {
  const {
    description,
    no_kontrak,
    no_rek_bank,
    up,
    up_raw,
    search,
    isNumericSearch,
    searchNominal,
  } = params;
  if (isNumericSearch && matchesNumericValue(up, up_raw, searchNominal)) {
    return true;
  }
  return (
    description.includes(search) ||
    no_kontrak.includes(search) ||
    no_rek_bank.includes(search) ||
    up.includes(search)
  );
};

export const sortTransactionsByDate = (
  transactions: Transaction[],
  dateField: string,
  sortOrder: "asc" | "desc",
): Transaction[] => {
  const sorted = [...transactions];
  sorted.sort((a, b) => {
    const dateA = new Date(a[dateField] || 0).getTime();
    const dateB = new Date(b[dateField] || 0).getTime();
    return sortOrder === "asc" ? dateA - dateB : dateB - dateA;
  });
  return sorted;
};

export const filterTransactionsByFields = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
  dateField: string,
  fields: string[],
): Transaction[] => {
  const search = searchTerm.toLowerCase();
  const filtered = transactions.filter((transaction) =>
    fields.some((field) =>
      String(transaction[field] || "")
        .toLowerCase()
        .includes(search),
    ),
  );

  return sortTransactionsByDate(filtered, dateField, sortOrder);
};

export const filterNonTunaiTransactions = (
  transactions: Transaction[],
  searchTerm: string,
  sortOrder: "asc" | "desc",
  dateField: string,
): Transaction[] => {
  const search = searchTerm.toLowerCase();
  const isNumericSearch = !Number.isNaN(
    Number(searchTerm.replaceAll(/[.,]/g, "")),
  );
  const searchNominal = searchTerm.replaceAll(/[.,]/g, "");

  const filtered = transactions.filter((transaction) => {
    const description = String(transaction.description || "").toLowerCase();
    const no_kontrak = String(transaction.no_kontrak || "").toLowerCase();
    const no_rek_bank = String(transaction.no_rek_bank || "").toLowerCase();
    const up_raw = String(transaction.up ?? "N/A");
    const up = up_raw.replaceAll(/[.,]/g, "").toLowerCase();

    return matchesNtSearch({
      description,
      no_kontrak,
      no_rek_bank,
      up,
      up_raw,
      search,
      isNumericSearch,
      searchNominal,
    });
  });

  return sortTransactionsByDate(filtered, dateField, sortOrder);
};

export const formatCurrency = (value?: number): string => {
  if (!value) return "N/A";
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    minimumFractionDigits: 0,
  }).format(value);
};

export const formatTimestamp = (dateString?: string): string => {
  if (!dateString) return "N/A";
  try {
    return new Date(dateString).toLocaleString("id-ID", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  } catch {
    return dateString;
  }
};

const parseSymptomItems = (symptoms: any): string[] => {
  const raw = symptoms;
  if (Array.isArray(raw)) {
    return raw.map((s: any) => String(s).trim()).filter(Boolean);
  }
  if (typeof raw === "string") {
    return raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  }
  return [];
};

export const renderSymptoms = (
  symptoms: any,
  identifier: string,
): React.ReactNode => {
  const items = parseSymptomItems(symptoms);
  if (items.length === 0) return <Typography variant="body2">N/A</Typography>;

  return items.map((sym, idx) => (
    <Chip
      key={`${identifier}-sym-${idx}`}
      label={`${sym}`}
      size="small"
      color="primary"
      variant="outlined"
    />
  ));
};

export const renderCustomerSymptoms = (
  symptoms: any,
  identifier: string,
): React.ReactNode => {
  const items = parseSymptomItems(symptoms);
  if (items.length === 0) return <Typography variant="body2">N/A</Typography>;

  return items.map((sym, idx) => (
    <Tooltip
      title={sym}
      key={`${identifier}-sym-${idx}`}
      enterDelay={0}
      leaveDelay={0}
    >
      <Chip
        label={sym}
        size="small"
        color="primary"
        variant="outlined"
        sx={{ cursor: "pointer" }}
      />
    </Tooltip>
  ));
};

export const exportToXlsx = async (
  rows: Record<string, any>[],
  sheetName: string,
  filename: string,
) => {
  await new Promise((resolve) => setTimeout(resolve, 2000));
  const mod = await import("xlsx");
  const XLSX = mod.default || mod;
  const ws = XLSX.utils.json_to_sheet(rows);
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, sheetName);
  XLSX.writeFile(wb, filename);
};

export const PaginationControls = ({
  totalPages,
  page,
  onPageChange,
}: {
  totalPages: number;
  page: number;
  onPageChange: (newPage: number) => void;
}) => {
  if (totalPages <= 1) return null;

  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
      <Button
        variant="outlined"
        onClick={() => onPageChange(1)}
        disabled={page === 1}
        sx={{ minWidth: 36 }}
      >
        «
      </Button>
      <Button
        variant="outlined"
        onClick={() => onPageChange(page - 1)}
        disabled={page === 1}
        sx={{ minWidth: 36 }}
      >
        ‹
      </Button>
      {Array.from({ length: totalPages })
        .map((_, i) => i + 1)
        .filter(
          (p) =>
            p === 1 || p === totalPages || (p >= page - 1 && p <= page + 1),
        )
        .map((p, idx, arr) => (
          <React.Fragment key={p}>
            {idx > 0 && arr[idx - 1] !== p - 1 && (
              <Typography variant="body2" sx={{ px: 1 }}>
                …
              </Typography>
            )}
            <Button
              variant={p === page ? "contained" : "outlined"}
              onClick={() => onPageChange(p)}
              sx={{
                minWidth: 36,
                ...(p === page && { backgroundColor: "#FA965A" }),
              }}
            >
              {p}
            </Button>
          </React.Fragment>
        ))}
      <Button
        variant="outlined"
        onClick={() => onPageChange(page + 1)}
        disabled={page === totalPages}
        sx={{ minWidth: 36 }}
      >
        ›
      </Button>
      <Button
        variant="outlined"
        onClick={() => onPageChange(totalPages)}
        disabled={page === totalPages}
        sx={{ minWidth: 36 }}
      >
        »
      </Button>
    </Box>
  );
};

export const RowsPerPageSelector = ({
  value,
  onChange,
}: {
  value: string;
  onChange: (val: string) => void;
}) => (
  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
    <Typography>Tampil</Typography>
    <Select
      size="small"
      displayEmpty
      value={value}
      onChange={(e) => onChange(e.target.value)}
      sx={{
        width: value ? 65 : 50,
        transition: "width 0.3s ease",
        textAlign: "center",
        "& .MuiSelect-select": { textAlign: "center" },
      }}
    >
      {["10", "25", "50", "100"].map((size) => (
        <MenuItem key={size} value={size}>
          {size}
        </MenuItem>
      ))}
    </Select>
    <Typography>Data</Typography>
  </Box>
);

export const SearchInput = ({
  placeholder,
  value,
  onChange,
  onClear,
}: {
  placeholder: string;
  value: string;
  onChange: (val: string) => void;
  onClear: () => void;
}) => (
  <TextField
    size="small"
    placeholder={placeholder}
    value={value}
    onChange={(e) => onChange(e.target.value)}
    sx={{ width: 300 }}
    InputProps={{
      startAdornment: (
        <InputAdornment position="start">
          <SearchIcon />
        </InputAdornment>
      ),
      endAdornment: value && (
        <InputAdornment position="end">
          <IconButton size="small" onClick={onClear}>
            <ClearIcon color="error" />
          </IconButton>
        </InputAdornment>
      ),
    }}
  />
);

export const TablePaginationFooter = ({
  summary,
  totalPages,
  page,
  onPageChange,
}: {
  summary: React.ReactNode;
  totalPages: number;
  page: number;
  onPageChange: (newPage: number) => void;
}) => (
  <Box
    sx={{
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      mt: 2,
    }}
  >
    <Typography variant="body2" color="text.secondary">
      {summary}
    </Typography>
    <PaginationControls
      totalPages={totalPages}
      page={page}
      onPageChange={onPageChange}
    />
  </Box>
);

export const SortableHeader = ({
  label,
  sortOrder,
  onSort,
}: {
  label: string;
  sortOrder: "asc" | "desc";
  onSort: () => void;
}) => (
  <Box
    sx={{ display: "flex", alignItems: "center", cursor: "pointer" }}
    onClick={onSort}
  >
    {label}
    {sortOrder === "asc" ? (
      <ArrowUpwardIcon sx={{ ml: 1, fontSize: 16 }} />
    ) : (
      <ArrowDownwardIcon sx={{ ml: 1, fontSize: 16 }} />
    )}
  </Box>
);
