import React from "react";
import {
  Grid,
  Typography,
  Paper,
  Card,
  CardContent,
  CircularProgress,
  Alert,
} from "@mui/material";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

export interface SymptomDistributionTabProps {
  symptomFetching: boolean;
  symptomError: any;
  chartData: any[];
  maxUniqueCustomers: number;
  formatNumber: (value: number) => string;
  uniqueLabel: string;
  tooltipValueFormatter: (value: any, name: string) => [string, string];
  tooltipLabelFormatter: (label: string, payload: any[]) => React.ReactNode;
}

export const SymptomDistributionTab: React.FC<SymptomDistributionTabProps> = ({
  symptomFetching,
  symptomError,
  chartData,
  maxUniqueCustomers,
  formatNumber,
  uniqueLabel,
  tooltipValueFormatter,
  tooltipLabelFormatter,
}) => {
  if (symptomFetching) {
    return <CircularProgress />;
  }

  if (symptomError) {
    return (
      <Alert severity="error">
        Error loading syptom data: {symptomError.message}
      </Alert>
    );
  }

  if (!chartData || chartData.length === 0) {
    return null;
  }

  return (
    <Grid container spacing={3}>
      <Grid item xs={12}>
        <Typography
          variant="h6"
          gutterBottom
          sx={{ fontWeight: "bold" }}
        >
          Distribusi Symptom Chart
        </Typography>
        <Paper sx={{ p: 3, height: 600, borderRadius: 2 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{
                top: 20,
                right: 30,
                left: 60,
                bottom: 120,
              }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
              />
              <XAxis
                dataKey="displayName"
                interval={0}
                angle={-45}
                textAnchor="end"
                tick={{ fontSize: 10 }}
                height={100}
              />
              <YAxis
                domain={[0, Math.ceil(maxUniqueCustomers * 1.1)]}
                tickFormatter={(v) => formatNumber(Math.round(v))}
                width={80}
              />
              <Tooltip
                formatter={tooltipValueFormatter}
                labelFormatter={tooltipLabelFormatter}
              />
              <Legend
                verticalAlign="top"
                align="center"
                iconType="square"
              />
              <Bar
                dataKey="moderate"
                name="Moderate"
                stackId="stk"
                fill="#FFD700"
              />
              <Bar
                dataKey="moderate_to_high"
                name="Moderate to High"
                stackId="stk"
                fill="#FF8C00"
              />
              <Bar
                dataKey="high"
                name="High"
                stackId="stk"
                fill="#FF0000"
              />
            </BarChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>

      <Grid item xs={12}>
        <Typography
          variant="h6"
          sx={{ mb: 2, fontWeight: "bold" }}
        >
          Statistik Symptom
        </Typography>
        <Grid container spacing={2}>
          {chartData.map((item: any, index: number) => {
            const totalCases =
              (item.moderate || 0) +
              (item.moderate_to_high || 0) +
              (item.high || 0);

            return (
              <Grid
                item
                xs={12}
                sm={6}
                md={4}
                key={`${item.symptoms}-${index}`}
              >
                <Card
                  variant="outlined"
                  sx={{ borderRadius: 2, height: "100%" }}
                >
                  <CardContent>
                    <Typography
                      variant="subtitle1"
                      sx={{
                        fontWeight: "bold",
                        mb: 1,
                        minHeight: "3em",
                      }}
                    >
                      {item.symptoms}
                    </Typography>
                    <Typography>
                      Total Case : {formatNumber(item.count)}
                    </Typography>
                    <Typography>
                      {uniqueLabel} : {formatNumber(totalCases)}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            );
          })}
        </Grid>
      </Grid>
    </Grid>
  );
};
