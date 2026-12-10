import React from "react";
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  Button,
  TextField,
  MenuItem,
  FormControl,
  InputLabel,
  Select,
  CircularProgress,
} from "@mui/material";
import {
  Refresh as RefreshIcon,
  Search as SearchIcon,
  Delete as DeleteIcon,
  DateRange as DateRangeIcon,
} from "@mui/icons-material";
import { DatePicker, LocalizationProvider } from "@mui/x-date-pickers";
import { AdapterDateFns } from "@mui/x-date-pickers/AdapterDateFns";
import { id } from "date-fns/locale";

export interface AnalyticsFiltersProps {
  startDate: Date | null;
  setStartDate: (date: Date | null) => void;
  endDate: Date | null;
  setEndDate: (date: Date | null) => void;
  selectedKanwil: string;
  setSelectedKanwil: (val: string) => void;
  selectedArea: string;
  setSelectedArea: (val: string) => void;
  selectedOutlet: string;
  setSelectedOutlet: (val: string) => void;
  selectedSubBranch: string;
  setSelectedSubBranch: (val: string) => void;
  selectedBranchCode: string;
  setSelectedBranchCode: (val: string) => void;
  hasSearched: boolean;
  setHasSearched: (val: boolean) => void;
  businessFilters: any;
  filteredAreas: any[];
  filteredBranches: any[];
  filteredSubBranches: any[];
  isRefreshingAll: boolean;
  onRefresh: () => void;
  onApplyFilters: () => void;
  onClearFilters: () => void;
}

export const AnalyticsFilters: React.FC<AnalyticsFiltersProps> = ({
  startDate,
  setStartDate,
  endDate,
  setEndDate,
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
  isRefreshingAll,
  onRefresh,
  onApplyFilters,
  onClearFilters,
}) => {
  return (
    <>
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Box
            sx={{
              display: "flex",
              alignItems: "center",
              gap: 2,
              flexWrap: "wrap",
            }}
          >
            <DateRangeIcon />
            <Typography variant="h6">Filter Rentang Tanggal</Typography>
            <LocalizationProvider
              dateAdapter={AdapterDateFns}
              adapterLocale={id}
            >
              <DatePicker
                label="Tanggal Mulai"
                value={startDate}
                onChange={setStartDate}
                format="dd/MM/yyyy"
                slotProps={{ textField: { size: "small" } }}
              />
              <DatePicker
                label="Tanggal Akhir"
                value={endDate}
                onChange={setEndDate}
                format="dd/MM/yyyy"
                slotProps={{ textField: { size: "small" } }}
              />
            </LocalizationProvider>
          </Box>

          <Box sx={{ mt: 2 }}>
            <Button
              variant="contained"
              startIcon={<RefreshIcon />}
              onClick={onRefresh}
              size="small"
              disabled={isRefreshingAll}
            >
              Refresh All
            </Button>
            {isRefreshingAll && (
              <Box
                sx={{ mt: 1, display: "flex", alignItems: "center", gap: 1 }}
              >
                <CircularProgress size={16} />
                <Typography variant="body2" color="text.secondary">
                  Refreshing all data...
                </Typography>
              </Box>
            )}
          </Box>
        </CardContent>
      </Card>
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Filter Bisnis
          </Typography>
          <Grid container spacing={2}>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Kantor Wilayah</InputLabel>
                <Select
                  value={selectedKanwil}
                  onChange={(e) => {
                    setSelectedKanwil(e.target.value);
                    setSelectedArea("");
                    setSelectedOutlet("");
                    setSelectedSubBranch("");
                    setHasSearched(false);
                  }}
                  label="Kantor Wilayah"
                >
                  <MenuItem value="">
                    <em>Semua Kantor Wilayah</em>
                  </MenuItem>
                  {businessFilters?.regions &&
                    businessFilters.regions.length > 0 &&
                    businessFilters.regions.map((item: any) => (
                      <MenuItem key={item.region} value={item.region}>
                        {item.region}
                      </MenuItem>
                    ))}
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Kantor Area</InputLabel>
                <Select
                  value={selectedArea}
                  onChange={(e) => {
                    setSelectedArea(e.target.value);
                    setSelectedOutlet("");
                    setSelectedSubBranch("");
                    setHasSearched(false);
                  }}
                  label="Area"
                  disabled={!selectedKanwil}
                >
                  <MenuItem value="">
                    <em>Semua Kantor Area</em>
                  </MenuItem>
                  {filteredAreas &&
                    filteredAreas.length > 0 &&
                    filteredAreas.map((item: any) => (
                      <MenuItem key={item.area} value={item.area}>
                        {item.area}
                      </MenuItem>
                    ))}
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Kantor Cabang</InputLabel>
                <Select
                  value={selectedOutlet}
                  onChange={(e) => {
                    setSelectedOutlet(e.target.value);
                    setSelectedSubBranch("");
                    setHasSearched(false);
                  }}
                  label="Kantor Cabang"
                  disabled={!selectedKanwil || !selectedArea}
                >
                  <MenuItem value="">
                    <em>Semua Kantor Cabang</em>
                  </MenuItem>
                  {filteredBranches &&
                    filteredBranches.length > 0 &&
                    filteredBranches.map((item: any) => (
                      <MenuItem key={item.branch} value={item.branch}>
                        {item.branch}
                      </MenuItem>
                    ))}
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} md={3}>
              <FormControl fullWidth size="small">
                <InputLabel>Outlet</InputLabel>
                <Select
                  value={selectedSubBranch}
                  onChange={(e) => {
                    setSelectedSubBranch(e.target.value);
                    setHasSearched(false);
                  }}
                  label="Outlet"
                  disabled={!selectedKanwil || !selectedArea || !selectedOutlet}
                >
                  <MenuItem value="">
                    <em>Semua Outlet</em>
                  </MenuItem>
                  {filteredSubBranches &&
                    filteredSubBranches.length > 0 &&
                    filteredSubBranches.map((item: any) => (
                      <MenuItem key={item.sub_branch} value={item.sub_branch}>
                        {item.sub_branch}
                      </MenuItem>
                    ))}
                </Select>
              </FormControl>
            </Grid>

            <Grid item xs={12} sm={6} md={2}>
              <TextField
                label="Kode Outlet"
                value={selectedBranchCode}
                onChange={(e) => {
                  setSelectedBranchCode(e.target.value);
                  setHasSearched(false);
                }}
                fullWidth
                size="small"
                placeholder="e.g., 11093"
              />
            </Grid>
          </Grid>

          <Grid item xs={12} sx={{ mt: 2 }}>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
              <Button
                variant="contained"
                onClick={onApplyFilters}
                startIcon={<SearchIcon />}
                sx={{
                  height: "45px",
                  width: "150px",
                  backgroundColor: "#FA965A",
                  "&:hover": { backgroundColor: "#FA965A" },
                }}
              >
                Cari
              </Button>
              <Button
                variant="outlined"
                color="error"
                startIcon={<DeleteIcon />}
                onClick={onClearFilters}
                sx={{ height: "45px", width: "150px" }}
              >
                Hapus
              </Button>
            </Box>
          </Grid>
        </CardContent>
      </Card>
    </>
  );
};
