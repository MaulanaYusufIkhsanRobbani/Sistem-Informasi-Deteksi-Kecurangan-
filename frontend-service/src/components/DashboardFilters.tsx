import React from "react";
import {
  Box,
  Typography,
  Grid,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Button,
  Card,
  CardContent,
} from "@mui/material";
import {
  Search as SearchIcon,
  Delete as DeleteIcon,
} from "@mui/icons-material";
import FilterDateField from "../components/FilterDateField";
import FilterSelect from "../components/FilterSelect";

export interface DashboardFiltersProps {
  startDate: string;
  setStartDate: (val: string) => void;
  startTime: string;
  setStartTime: (val: string) => void;
  endDate: string;
  setEndDate: (val: string) => void;
  endTime: string;
  setEndTime: (val: string) => void;
  dateTimeAlert: string;
  isDateRangeValid: boolean;
  validateDateRange: (start: string, end: string) => void;
  selectedRegion: string;
  setSelectedRegion: (val: string) => void;
  selectedArea: string;
  setSelectedArea: (val: string) => void;
  selectedBranch: string;
  setSelectedBranch: (val: string) => void;
  selectedSubBranch: string;
  setSelectedSubBranch: (val: string) => void;
  selectedOutlet?: string;
  setSelectedOutlet?: (val: string) => void;



  selectedBranchCode: string;
  setSelectedBranchCode: (val: string) => void;
  selectedSymptom: string;
  setSelectedSymptom: (val: string) => void;
  selectedTingkatRisiko: string;
  setSelectedTingkatRisiko: (val: string) => void;
  selectedAlertSource: string;
  setSelectedAlertSource: (val: string) => void;
  cif: string;
  setCif: (val: string) => void;
  businessFilters: any;
  filteredAreas: any[];
  filteredBranches: any[];
  filteredSubBranches: any[];
  customerSymptomList: any;
  employeeSymptomList: any;
  useEmployeeApi?: boolean;
  regionError: boolean;
  setRegionError: (val: boolean) => void;
  onApplyFilters: () => void;
  onClearFilters: () => void;
  showCifField?: boolean;
  cifLabel?: string;
  cifPlaceholder?: string;
  useAllRegionOption?: boolean;
}


export const DashboardFilters: React.FC<DashboardFiltersProps> = ({
  startDate,
  setStartDate,
  startTime,
  setStartTime,
  endDate,
  setEndDate,
  endTime,
  setEndTime,
  dateTimeAlert,
  isDateRangeValid,
  validateDateRange,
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
  cif,
  setCif,
  businessFilters,
  filteredAreas,
  filteredBranches,
  filteredSubBranches,
  customerSymptomList,
  employeeSymptomList,
  useEmployeeApi = false,
  regionError,
  setRegionError,
  onApplyFilters,
  onClearFilters,
  showCifField = true,
  cifLabel = "CIF",
  cifPlaceholder = "Masukkan CIF",
  useAllRegionOption = true,
}) => {
  const symptomList = useEmployeeApi ? employeeSymptomList : customerSymptomList;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h6" sx={{ mb: 2 }}>
          {showCifField ? "Filter Nasabah" : "Filter Karyawan"}
        </Typography>
        <Grid container spacing={2}>
          <Grid item xs={12}>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: "bold" }}>
              Filter Tanggal/Waktu
            </Typography>
          </Grid>
          <FilterDateField
            label="Tanggal Mulai"
            type="date"
            value={startDate}
            onChange={(e) => {
              const value = e.target.value;
              setStartDate(value);
              validateDateRange(value, endDate);
            }}
          />
          <FilterDateField
            label="Waktu Mulai"
            type="time"
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
          />
          <FilterDateField
            label="Tanggal Akhir"
            type="date"
            value={endDate}
            onChange={(e) => {
              const value = e.target.value;
              setEndDate(value);
              validateDateRange(startDate, value);
            }}
          />
          <FilterDateField
            label="Waktu Akhir"
            type="time"
            value={endTime}
            onChange={(e) => setEndTime(e.target.value)}
          />
          {dateTimeAlert && (
            <Grid item xs={12}>
              <Alert severity="error" sx={{ mt: 1 }}>
                {dateTimeAlert}
              </Alert>
            </Grid>
          )}

          <Grid item xs={12} sx={{ mt: 2 }}>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: "bold" }}>
              Filter Bisnis
            </Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Kantor Wilayah"
              value={selectedRegion}
              onChange={(e) => {
                setSelectedRegion(e.target.value as string);
                setRegionError(false);
                setSelectedArea("");
                setSelectedBranch("");
                setSelectedSubBranch("");
              }}
              options={
                businessFilters?.regions
                  ?.filter((item: any) => item.region)
                  .map((item: any) => ({
                    value: item.region,
                    label: item.region,
                  })) ?? []
              }
              allOption={
                useAllRegionOption &&
                businessFilters?.regions &&
                businessFilters.regions.length > 1
              }
              allLabel="Semua Kantor Wilayah"
              allValue="ALL"
              error={regionError}
              helperText={regionError ? "Kantor Wilayah wajib diisi!" : undefined}
            />
          </Grid>

          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Kantor Area"
              value={selectedArea}
              onChange={(e) => setSelectedArea(e.target.value as string)}
              options={
                filteredAreas?.map((item: any) => ({
                  value: item.area,
                  label: item.area,
                })) ?? []
              }
              disabled={!selectedRegion}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Kantor Cabang"
              value={selectedBranch}
              onChange={(e) => setSelectedBranch(e.target.value as string)}
              options={
                filteredBranches?.map((item: any) => ({
                  value: item.branch,
                  label: item.branch,
                })) ?? []
              }
              disabled={!selectedRegion || !selectedArea}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Outlet"
              value={selectedSubBranch}
              onChange={(e) => setSelectedSubBranch(e.target.value as string)}
              options={
                filteredSubBranches?.map((item: any) => ({
                  value: item.sub_branch,
                  label: item.sub_branch,
                })) ?? []
              }
              disabled={!selectedRegion || !selectedArea || !selectedBranch}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label="Kode Outlet"
              value={selectedBranchCode}
              onChange={(e) => setSelectedBranchCode(e.target.value)}
              fullWidth
              size="small"
              placeholder="e.g., 11093"
            />
          </Grid>
          <Grid item xs={12} sm={6} md={4}>
            <FormControl fullWidth size="small">
              <InputLabel>Symptom</InputLabel>
              <Select
                value={selectedSymptom}
                onChange={(e) => setSelectedSymptom(e.target.value)}
                label="Symptom"
                fullWidth
                size="small"
              >
                <MenuItem value="">
                  <em>All Symptoms</em>
                </MenuItem>
                {symptomList?.responseCode &&
                  Array.isArray(symptomList.data.symptoms) &&
                  Array.from(
                    new Set(
                      (symptomList.data.symptoms as string[]).flatMap(
                        (s: string) =>
                          typeof s === "string"
                            ? s.split(",").map((v: string) => v.trim())
                            : [],
                      ),
                    ),
                  ).map((symptom: string) => (
                    <MenuItem key={symptom} value={symptom}>
                      {symptom}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>
          </Grid>

          {showCifField && (
            <Grid item xs={12} sm={6} md={2}>
              <TextField
                label={cifLabel}
                value={cif}
                onChange={(e) => setCif(e.target.value)}
                placeholder={cifPlaceholder}
                fullWidth
                size="small"
              />
            </Grid>
          )}

          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Tingkat Risiko"
              value={selectedTingkatRisiko}
              onChange={(e) => setSelectedTingkatRisiko(e.target.value as string)}
              options={[
                { value: "Moderate", label: "Moderate" },
                { value: "Moderate to High", label: "Moderate to High" },
                { value: "High", label: "High" },
              ]}
            />
          </Grid>

          <Grid item xs={12} sm={6} md={2}>
            <FilterSelect
              label="Alert Source"
              value={selectedAlertSource}
              onChange={(e) => setSelectedAlertSource(e.target.value as string)}
              options={[
                { value: "Rule-Based", label: "Rule-Based" },
                { value: "Machine Learning", label: "Machine Learning" },
              ]}
            />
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
                disabled={!isDateRangeValid}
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
        </Grid>
      </CardContent>
    </Card>
  );
};
