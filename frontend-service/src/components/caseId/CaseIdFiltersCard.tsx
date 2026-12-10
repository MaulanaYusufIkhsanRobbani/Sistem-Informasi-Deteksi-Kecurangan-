import React from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Typography,
} from "@mui/material";
import { Delete as DeleteIcon, Search as SearchIcon } from "@mui/icons-material";
import { validateDateRange } from "../CaseIdConstants";
import { CASE_STATUS_OPTIONS, CaseIdFilterValues } from "./caseIdShared";

export interface CaseIdFiltersCardProps {
  values: CaseIdFilterValues;
  onChange: (patch: Partial<CaseIdFilterValues>) => void;
  onSearch: () => void;
  onReset: () => void;
  identifierLabel: string;
  identifierPlaceholder: string;
  symptomOptions: string[];
  regions: any[];
  areas: any[];
  branches: any[];
  subBranches: any[];
  showRegionAllOption?: boolean;
}

const CaseIdFiltersCard: React.FC<CaseIdFiltersCardProps> = ({
  values,
  onChange,
  onSearch,
  onReset,
  identifierLabel,
  identifierPlaceholder,
  symptomOptions,
  regions,
  areas,
  branches,
  subBranches,
  showRegionAllOption = false,
}) => {
  const [dateTimeAlert, setDateTimeAlert] = React.useState("");
  const [isDateRangeValid, setIsDateRangeValid] = React.useState(true);

  const validate = (start: string, end: string) =>
    validateDateRange(start, end, setIsDateRangeValid, setDateTimeAlert);

  const handleReset = () => {
    setDateTimeAlert("");
    setIsDateRangeValid(true);
    onReset();
  };

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Grid container spacing={2}>
          <Grid item xs={12}>
            <Typography
              variant="subtitle2"
              sx={{ mb: 1, fontWeight: "bold" }}
            >
              Filter Tanggal/Waktu
            </Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label="Tanggal Mulai"
              type="date"
              value={values.startDate}
              onChange={(e) => {
                const value = e.target.value;
                onChange({ startDate: value });
                validate(value, values.endDate);
              }}
              InputLabelProps={{ shrink: true }}
              fullWidth
              size="small"
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label="Waktu Mulai"
              type="time"
              value={values.startTime}
              onChange={(e) => onChange({ startTime: e.target.value })}
              InputLabelProps={{ shrink: true }}
              fullWidth
              size="small"
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label="Tanggal Akhir"
              type="date"
              value={values.endDate}
              onChange={(e) => {
                const value = e.target.value;
                onChange({ endDate: value });
                validate(values.startDate, value);
              }}
              InputLabelProps={{ shrink: true }}
              fullWidth
              size="small"
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label="Waktu Akhir"
              type="time"
              value={values.endTime}
              onChange={(e) => onChange({ endTime: e.target.value })}
              InputLabelProps={{ shrink: true }}
              fullWidth
              size="small"
            />
          </Grid>
        </Grid>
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
        <Grid container spacing={2} mt={1}>
          <Grid item xs={12} sm={6} md={2}>
            <FormControl fullWidth size="small">
              <InputLabel>Kantor Wilayah</InputLabel>
              <Select
                value={values.region}
                onChange={(e) => onChange({ region: e.target.value })}
                label="Kantor Wilayah"
              >
                {showRegionAllOption && regions.length > 1 && (
                  <MenuItem value="ALL">
                    <em>Semua Kantor Wilayah</em>
                  </MenuItem>
                )}
                {!showRegionAllOption && (
                  <MenuItem value="">
                    <em>Semua Kantor Wilayah</em>
                  </MenuItem>
                )}
                {regions.length > 0 &&
                  regions.map((item: any) => (
                    <MenuItem key={item.region} value={item.region}>
                      {item.region}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FormControl fullWidth size="small">
              <InputLabel>Kantor Area</InputLabel>
              <Select
                value={values.area}
                onChange={(e) => onChange({ area: e.target.value })}
                label="Kantor Area"
                disabled={!values.region}
              >
                <MenuItem value="">
                  <em>Semua Kantor Area</em>
                </MenuItem>
                {areas.length > 0 &&
                  areas.map((item: any) => (
                    <MenuItem key={item.area} value={item.area}>
                      {item.area}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FormControl fullWidth size="small">
              <InputLabel>Kantor Cabang</InputLabel>
              <Select
                value={values.branch}
                onChange={(e) => onChange({ branch: e.target.value })}
                label="Kantor Cabang"
                disabled={!values.region || !values.area}
              >
                <MenuItem value="">
                  <em>Semua Kantor Cabang</em>
                </MenuItem>
                {branches.length > 0 &&
                  branches.map((item: any) => (
                    <MenuItem key={item.branch} value={item.branch}>
                      {item.branch}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FormControl fullWidth size="small">
              <InputLabel>Outlet</InputLabel>
              <Select
                value={values.subBranch}
                onChange={(e) => onChange({ subBranch: e.target.value })}
                label="Sub Branch"
                disabled={!values.region || !values.area || !values.branch}
              >
                <MenuItem value="">
                  <em>Semua Outlet</em>
                </MenuItem>
                {subBranches.length > 0 &&
                  subBranches.map((item: any) => (
                    <MenuItem key={item.sub_branch} value={item.sub_branch}>
                      {item.sub_branch}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>
          </Grid>
        </Grid>

        <Grid container spacing={2} mt={1}>
          <Grid item xs={12} sm={6} md={4}>
            <FormControl fullWidth size="small">
              <InputLabel>Symptom</InputLabel>
              <Select
                value={values.symptom}
                onChange={(e) => onChange({ symptom: e.target.value })}
                label="Symptom"
              >
                <MenuItem value="">
                  <em>All Symptoms</em>
                </MenuItem>
                {symptomOptions.map((symptom: string) => (
                  <MenuItem key={symptom} value={symptom}>
                    {symptom}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              label={identifierLabel}
              value={values.identifier}
              onChange={(e) => onChange({ identifier: e.target.value })}
              placeholder={identifierPlaceholder}
              fullWidth
              size="small"
            />
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <FormControl fullWidth size="small">
              <InputLabel>Status</InputLabel>
              <Select
                value={values.status}
                onChange={(e) => onChange({ status: e.target.value })}
                label="Status"
              >
                <MenuItem value="">
                  <em>All Status</em>
                </MenuItem>
                {CASE_STATUS_OPTIONS.map((status) => (
                  <MenuItem key={status} value={status}>
                    {status}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
        </Grid>

        <Grid item xs={12} sx={{ mt: 2 }}>
          <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
            <Button
              variant="contained"
              onClick={onSearch}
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
              onClick={handleReset}
              sx={{ height: "45px", width: "150px" }}
            >
              Hapus
            </Button>
          </Box>
        </Grid>
      </CardContent>
    </Card>
  );
};

export default React.memo(CaseIdFiltersCard);
