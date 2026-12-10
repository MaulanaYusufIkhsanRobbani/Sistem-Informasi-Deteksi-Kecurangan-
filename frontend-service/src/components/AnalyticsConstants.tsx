import React from "react";

export const COLORS = [
  "#0088FE",
  "#00C49F",
  "#FFBB28",
  "#FF8042",
  "#8884d8",
  "#82ca9d",
  "#ffc658",
  "#ff7300",
  "#8dd1e1",
  "#d084d0",
  "#ffb347",
  "#87ceeb",
  "#dda0dd",
  "#98fb98",
  "#f0e68c",
  "#ff6347",
];

export const getRiskColor = (riskLevel: string) => {
  const level = riskLevel.toUpperCase().trim();
  if (level.includes("MODERATE") && !level.includes("HIGH")) return "#FFD700";
  if (level.includes("MODERATE") && level.includes("HIGH")) return "#FF8C00";
  if (level.includes("HIGH") && !level.includes("MODERATE")) return "#FF0000";
  return "#8884d8";
};

export interface SymptomTooltipProps {
  item: any;
  label: string;
  formatNumber: (value: number) => string;
}

export const SymptomTooltip: React.FC<SymptomTooltipProps> = ({
  item,
  label,
  formatNumber,
}) => {
  const total =
    (item?.moderate || 0) + (item?.moderate_to_high || 0) + (item?.high || 0);
  return (
    <div
      style={{
        borderBottom: "1px solid #eee",
        marginBottom: 5,
        paddingBottom: 5,
      }}
    >
      <div style={{ fontWeight: "bold" }}>{item?.symptoms || label}</div>
      <div style={{ fontSize: "11px", color: "#666" }}>
        Total Unique: {formatNumber(total)}
      </div>
    </div>
  );
};
