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
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { COLORS, getRiskColor } from "./AnalyticsConstants";

export interface RiskAssessmentTabProps {
  riskData: any;
  riskFetching: boolean;
  riskError: any;
  formatNumber: (value: number) => string;
  showExtendedStats?: boolean;
}

export const RiskAssessmentTab: React.FC<RiskAssessmentTabProps> = ({
  riskData,
  riskFetching,
  riskError,
  formatNumber,
  showExtendedStats = false,
}) => {
  if (riskFetching) {
    return <Typography>Loading risk data...</Typography>;
  }

  if (riskError) {
    return (
      <Typography color="error">
        Error loading risk data: {riskError.message}
      </Typography>
    );
  }

  if (!riskData?.responseCode || !riskData.data) {
    return null;
  }

  const pieData = riskData.data.risk_levels
    ?.filter(
      (item: any) => item.tingkat_risiko && item.tingkat_risiko.trim() !== "",
    )
    .map((item: any) => ({
      name: item.tingkat_risiko,
      value: item.count,
      fill: getRiskColor(item.tingkat_risiko),
    }));

  return (
    <Grid container spacing={3}>
      <Grid item xs={12} md={showExtendedStats ? 6 : 12}>
        <Typography variant="h6" gutterBottom>
          Risk Level Distribution
        </Typography>
        <Paper sx={{ p: 2, height: 400 }}>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) =>
                  `${name}: ${(percent * 100).toFixed(0)}%`
                }
                outerRadius={80}
                dataKey="value"
              />
              <Tooltip
                formatter={(value: number) => formatNumber(value)}
              />
            </PieChart>
          </ResponsiveContainer>
        </Paper>
        <Paper sx={{ mt: 2, p: 2 }}>
          <Typography variant="h6" gutterBottom>
            Legend
          </Typography>
          <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
            {riskData.data.risk_levels
              ?.filter(
                (item: any) =>
                  item.tingkat_risiko && item.tingkat_risiko.trim() !== "",
              )
              .map((item: any) => (
                <Box
                  key={item.tingkat_risiko}
                  sx={{
                    display: "flex",
                    alignItems: "center",
                    gap: 1,
                  }}
                >
                  <Box
                    sx={{
                      width: 16,
                      height: 16,
                      borderRadius: "50%",
                      bgcolor: getRiskColor(item.tingkat_risiko),
                    }}
                  />
                  <Typography variant="body2">
                    {item.tingkat_risiko}
                  </Typography>
                </Box>
              ))}
          </Box>
        </Paper>
      </Grid>

      {showExtendedStats && (
        <>
          <Grid item xs={12} md={6}>
            <Typography variant="h6" gutterBottom>
              Risk Statistics
            </Typography>
            <Grid container spacing={2}>
              {riskData.data.risk_levels
                ?.filter(
                  (item: any) =>
                    item.tingkat_risiko && item.tingkat_risiko.trim() !== "",
                )
                .map((item: any, index: number) => {
                  return (
                    <Grid item xs={12} key={item.tingkat_risiko}>
                      <Card
                        variant="outlined"
                        sx={{
                          borderLeft: 4,
                          borderLeftColor: getRiskColor(
                            item.tingkat_risiko,
                          ),
                        }}
                      >
                        <CardContent>
                          <Typography variant="h6" color="primary">
                            {item.tingkat_risiko}
                          </Typography>
                          <Typography
                            variant="body2"
                            color="text.secondary"
                          >
                            Jumlah Case: {formatNumber(item.count)}
                          </Typography>
                          <Typography
                            variant="body2"
                            color="text.secondary"
                          >
                            Rata-Rata Skor Risiko:{" "}
                            {formatNumber(item.avg_skor_risiko)}
                          </Typography>
                        </CardContent>
                      </Card>
                    </Grid>
                  );
                })}
            </Grid>
          </Grid>

          <Grid item xs={12}>
            <Typography variant="h6" gutterBottom>
              Top Risk Symptoms
            </Typography>
            <Paper sx={{ p: 2, height: 300 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={riskData.data.top_risk_symptoms?.map(
                    (item: any) => ({
                      symptoms:
                        item.symptoms && item.symptoms.length > 12
                          ? item.symptoms.substring(0, 12) + "..."
                          : item.symptoms || "Unknown",
                      rata_rata_skor_risiko: item.avg_skor_risiko || 0,
                    }),
                  )}
                  margin={{ top: 20, right: 30, left: 20, bottom: 80 }}
                >
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis
                    dataKey="symptoms"
                    angle={-45}
                    textAnchor="end"
                    height={20}
                    fontSize={12}
                  />
                  <YAxis />
                  <Tooltip
                    formatter={(value: number) => formatNumber(value)}
                    labelFormatter={(label: string) => {
                      const originalItem =
                        riskData.data.top_risk_symptoms?.find(
                          (item: any) => {
                            const truncated =
                              item.symptoms && item.symptoms.length > 12
                                ? item.symptoms.substring(0, 12) + "..."
                                : item.symptoms || "Unknown";
                            return truncated === label;
                          },
                        );
                      return originalItem
                        ? originalItem.symptoms
                        : label;
                    }}
                  />
                  <Bar dataKey="rata_rata_skor_risiko">
                    {riskData.data.top_risk_symptoms?.map(
                      (item: any, index: number) => (
                        <Cell
                          key={item.symptoms}
                          fill={COLORS[index % COLORS.length]}
                        />
                      ),
                    )}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Paper>
            <Paper sx={{ mt: 2, p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Legend
              </Typography>
              <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
                {riskData.data.top_risk_symptoms?.map(
                  (item: any, index: number) => (
                    <Box
                      key={item.symptoms}
                      sx={{
                        display: "flex",
                        alignItems: "center",
                        gap: 1,
                      }}
                    >
                      <Box
                        sx={{
                          width: 16,
                          height: 16,
                          borderRadius: "50%",
                          bgcolor: COLORS[index % COLORS.length],
                        }}
                      />
                      <Typography variant="body2">
                        {item.symptoms}
                      </Typography>
                    </Box>
                  ),
                )}
              </Box>
            </Paper>
          </Grid>
        </>
      )}
    </Grid>
  );
};
