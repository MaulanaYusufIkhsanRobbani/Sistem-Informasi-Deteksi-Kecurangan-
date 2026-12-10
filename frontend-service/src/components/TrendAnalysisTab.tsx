import React from "react";
import {
  Grid,
  Typography,
  Paper,
  Box,
  Chip,
  ButtonGroup,
  Button,
  CircularProgress,
  Alert,
} from "@mui/material";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export type TrendGroupBy = "day" | "week" | "month";

export interface TrendAnalysisTabProps {
  trendData: any;
  trendFetching: boolean;
  trendError: any;
  trendGroupBy: TrendGroupBy;
  setTrendGroupBy: (groupBy: TrendGroupBy) => void;
  formatNumber: (value: number) => string;
  formatCurrency: (value: number) => string;
  displayLabels: Record<TrendGroupBy, string>;
  uniqueDataKey: string;
  labelSingular: string;
}

export const TrendAnalysisTab: React.FC<TrendAnalysisTabProps> = ({
  trendData,
  trendFetching,
  trendError,
  trendGroupBy,
  setTrendGroupBy,
  formatNumber,
  formatCurrency,
  displayLabels,
  uniqueDataKey,
  labelSingular,
}) => {
  const formatTrendTooltip = (value: number, name: string) => {
    let formattedValue;
    let label;
    if (name === uniqueDataKey) {
      formattedValue = formatNumber(value);
      label = labelSingular;
    } else if (name === "count") {
      formattedValue = formatNumber(value);
      label = "Total Case";
    } else {
      formattedValue = formatCurrency(value);
      label = "Avg Violation";
    }
    return [formattedValue, label];
  };

  const formatPeriodLabel = (value: string) => {
    if (trendGroupBy === "day") {
      return new Date(value).toLocaleDateString("id-ID", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
      });
    }
    if (trendGroupBy === "week") {
      const [year, week] = value.split("-W");
      const weekNum = Number.parseInt(week);
      return Number.isNaN(weekNum) ? value : `Minggu ${weekNum} ${year}`;
    }
    if (trendGroupBy === "month") {
      const date = new Date(value + "-01");
      return date.toLocaleDateString("id-ID", {
        month: "long",
        year: "numeric",
      });
    }
    return value;
  };

  const toolbar = (
    <Box sx={{ mb: 2 }}>
      <ButtonGroup variant="outlined" size="small">
        <Button
          variant={trendGroupBy === "day" ? "contained" : "outlined"}
          onClick={() => setTrendGroupBy("day")}
        >
          Hari
        </Button>
        <Button
          variant={trendGroupBy === "week" ? "contained" : "outlined"}
          onClick={() => setTrendGroupBy("week")}
        >
          Minggu
        </Button>
        <Button
          variant={trendGroupBy === "month" ? "contained" : "outlined"}
          onClick={() => setTrendGroupBy("month")}
        >
          Bulan
        </Button>
      </ButtonGroup>
    </Box>
  );

  if (trendError) {
    return (
      <>
        {toolbar}
        <Alert severity="error">
          Error loading trend data: {trendError.message}
        </Alert>
      </>
    );
  }

  if (!trendData?.responseCode || !trendData.data) {
    return (
      <>
        {toolbar}
        {trendFetching ? (
          <CircularProgress />
        ) : (
          <Typography color="text.secondary">
            Belum ada data tren.
          </Typography>
        )}
      </>
    );
  }

  return (
    <Grid container spacing={3}>
      <Grid item xs={12}>
        {toolbar}
        <Typography variant="h6" gutterBottom>
          Tren Nasabah Suspicious ({displayLabels[trendGroupBy]})
        </Typography>
        <Paper sx={{ p: 2, height: 400 }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trendData.data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="period"
                angle={-45}
                textAnchor="end"
                height={80}
                fontSize={12}
                tickFormatter={formatPeriodLabel}
              />
              <YAxis />
              <Tooltip
                formatter={formatTrendTooltip}
                labelFormatter={formatPeriodLabel}
              />
              <Area
                type="monotone"
                dataKey={uniqueDataKey}
                stackId="1"
                stroke="#8884d8"
                fill="#8884d8"
                fillOpacity={0.6}
              />
              <Area
                type="monotone"
                dataKey="count"
                stackId="2"
                stroke="#82ca9d"
                fill="#82ca9d"
                fillOpacity={0.4}
              />
            </AreaChart>
          </ResponsiveContainer>
        </Paper>
      </Grid>
      <Grid item xs={12}>
        <Typography variant="h6" gutterBottom>
          Trend Statistics
        </Typography>
        <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
          <Chip
            label={`Total Periods: ${trendData.data.length}`}
            variant="outlined"
          />
          <Chip
            label={`Max Jumlah ${labelSingular}: ${Math.max(...trendData.data.map((d: any) => d[uniqueDataKey] || 0))}`}
            variant="outlined"
            color="primary"
          />
          <Chip
            label={`Max Jumlah Case: ${Math.max(...trendData.data.map((d: any) => d.count || 0))}`}
            variant="outlined"
            color="secondary"
          />
          <Chip
            label={`Rata-Rata Jumlah ${labelSingular}: ${Math.round(trendData.data.reduce((sum: number, d: any) => sum + (d[uniqueDataKey] || 0), 0) / trendData.data.length)}`}
            variant="outlined"
            color="success"
          />
        </Box>
      </Grid>
    </Grid>
  );
};
