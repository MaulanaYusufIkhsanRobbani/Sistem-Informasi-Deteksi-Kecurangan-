import React from "react";
import {
  Grid,
  Typography,
  Paper,
  Card,
  CardContent,
  Box,
} from "@mui/material";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export interface GeographicAnalysisTabProps {
  geoData: any;
  geoFetching: boolean;
  geoError: any;
  formatNumber: (value: number) => string;
  formatCurrency: (value: number) => string;
}

export const GeographicAnalysisTab: React.FC<GeographicAnalysisTabProps> = ({
  geoData,
  geoFetching,
  geoError,
  formatNumber,
  formatCurrency,
}) => {
  if (geoFetching) {
    return (
      <Grid item xs={12}>
        <Typography>Loading geographic data...</Typography>
      </Grid>
    );
  }

  if (geoError) {
    return (
      <Grid item xs={12}>
        <Typography color="error">Error loading geographic data: {geoError.message}</Typography>
      </Grid>
    );
  }

  if (!geoData?.responseCode || !geoData.data) {
    return null;
  }

  const tooltipFormatter = (value: number, name: string) => [
    name === "count" ? formatNumber(value) : formatCurrency(value),
    name === "count" ? "Count" : "Avg Violation",
  ];

  return (
    <Grid container spacing={3}>
      <Grid item xs={12} md={6}>
        <Typography variant="h6" gutterBottom>
          Persebaran Jumlah Case Berdasarkan Kanwil
        </Typography>
        <Paper sx={{ p: 2, height: 400 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={geoData.data.regions
                .slice(0, 10)
                .map((regionItem: any) => ({
                  kanwil:
                    regionItem.region &&
                    regionItem.region.length > 12
                      ? regionItem.region.substring(0, 12) + "..."
                      : regionItem.region || "Unknown",
                  count: regionItem.count,
                  avgViolation: regionItem.avg_violation_value || 0,
                }))}
              margin={{ top: 20, right: 30, left: 20, bottom: 80 }}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="kanwil"
                angle={-45}
                textAnchor="end"
                height={100}
                fontSize={11}
              />
              <YAxis />
              <Tooltip formatter={tooltipFormatter} />
              <Bar dataKey="count" fill="#2196f3" />
            </BarChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      <Grid item xs={12} md={6}>
        <Typography variant="h6" gutterBottom>
          Persebaran Jumlah Case Berdasarkan Kantor Area
        </Typography>
        <Paper sx={{ p: 2, height: 400 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={geoData.data.areas
                .slice(0, 10)
                .map((areaItem: any) => ({
                  area:
                    areaItem.area && areaItem.area.length > 12
                      ? areaItem.area.substring(0, 12) + "..."
                      : areaItem.area || "Unknown",
                  count: areaItem.count,
                  avgViolation: areaItem.avg_violation_value || 0,
                }))}
              margin={{ top: 20, right: 30, left: 20, bottom: 80 }}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="area"
                angle={-45}
                textAnchor="end"
                height={100}
                fontSize={11}
              />
              <YAxis />
              <Tooltip formatter={tooltipFormatter} />
              <Bar dataKey="count" fill="#4caf50" />
            </BarChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      <Grid item xs={12} mt={4}>
        <Typography variant="h6" gutterBottom>
          Persebaran Jumlah Case Berdasarkan Kantor Cabang
        </Typography>
        <Paper sx={{ p: 2, height: 400 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={geoData.data.branches
                .slice(0, 15)
                .map((branchItem: any) => ({
                  branch:
                    branchItem.branch &&
                    branchItem.branch.length > 8
                      ? branchItem.branch.substring(0, 8) + "..."
                      : branchItem.branch || "Unknown",
                  count: branchItem.count,
                  avgViolation: branchItem.avg_violation_value || 0,
                }))}
              margin={{ top: 50, right: 30, left: 20, bottom: 20 }}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="branch"
                angle={-45}
                textAnchor="end"
                height={120}
                fontSize={10}
              />
              <YAxis />
              <Tooltip formatter={tooltipFormatter} />
              <Bar dataKey="count" fill="#ff9800" />
            </BarChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      <Grid item xs={12}>
        <Typography variant="h6" gutterBottom>
          Rekap Persebaran Jumlah Case berdasrkan Wilayah
        </Typography>
        <Grid container spacing={2}>
          <Grid item xs={12} md={4}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" color="primary">
                  Regions (Kanwil)
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Total: {geoData.data.regions ? geoData.data.regions.length : 0}
                </Typography>
                {geoData.data.regions
                  .slice(0, 3)
                  .map((regionItem: any) => (
                    <Box key={regionItem.region} sx={{ mt: 1 }}>
                      <Typography variant="body2">
                        <strong>{regionItem.region}:</strong>{" "}
                        {formatNumber(regionItem.count)}
                      </Typography>
                    </Box>
                  ))}
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" color="success.main">
                  Areas
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Total: {geoData.data.areas ? geoData.data.areas.length : 0}
                </Typography>
                {geoData.data.areas
                  .slice(0, 3)
                  .map((areaItem: any) => (
                    <Box key={areaItem.area} sx={{ mt: 1 }}>
                      <Typography variant="body2">
                        <strong>{areaItem.area}:</strong>{" "}
                        {formatNumber(areaItem.count)}
                      </Typography>
                    </Box>
                  ))}
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" color="warning.main">
                  Branches
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Total:{" "}
                  {geoData.data.branches
                    ? geoData.data.branches.length
                    : 0}
                </Typography>
                {geoData.data.branches
                  .slice(0, 3)
                  .map((branchItem: any) => (
                    <Box key={branchItem.branch} sx={{ mt: 1 }}>
                      <Typography variant="body2">
                        <strong>{branchItem.branch}:</strong>{" "}
                        {formatNumber(branchItem.count)}
                      </Typography>
                    </Box>
                  ))}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </Grid>
    </Grid>
  );
};
