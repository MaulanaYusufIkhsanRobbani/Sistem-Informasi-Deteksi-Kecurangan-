import React from "react";
import {
  Button,
  Typography,
} from "@mui/material";

export const statusOrder = [
  "null",
  "open",
  "on progress",
  "eskalasi",
  "non fraud",
  "fraud",
  "done",
];

export const getStatusIndex = (status: string) => {
  const idx = statusOrder.indexOf(status);
  return idx === -1 ? statusOrder.length : idx;
};

export const updateStatusRole = {
  mrok: [
    "null ke null",
    "null ke open",
    "null ke on progress",
    "null ke done",
    "null ke eskalasi",
    "open ke open",
    "open ke on progress",
    "open ke done",
    "open ke eskalasi",
    "open ke null",
    "on progress ke open",
    "on progress ke on progress",
    "on progress ke done",
    "on progress ke eskalasi",
    "on progress ke null",
    "done ke open",
    "done ke on progress",
    "done ke done",
    "done ke eskalasi",
    "done ke null",
  ],
  kanwil: [
    "null ke null",
    "null ke open",
    "null ke on progress",
    "null ke done",
    "null ke eskalasi",
    "open ke open",
    "open ke on progress",
    "open ke done",
    "open ke eskalasi",
    "on progress ke on progress",
    "on progress ke done",
    "on progress ke eskalasi",
  ],
  spi: [
    "eskalasi ke fraud",
    "eskalasi ke non fraud",
    "non fraud ke eskalasi",
    "fraud ke eskalasi",
  ],
};

export const getAllowedStatuses = (current: string, role: string | null) => {
  if (role === "admin" || !role) {
    return ["open", "on progress", "done", "eskalasi", "non fraud", "fraud"];
  }
  const allowedTransitions =
    updateStatusRole[role as keyof typeof updateStatusRole] || [];
  return allowedTransitions
    .filter((trans) => trans.startsWith(`${current} ke `))
    .map((trans) => trans.split(" ke ")[1]);
};

export function renderPaginationButtons({
  page,
  totalPages,
  handlePageChange,
}: {
  page: number;
  totalPages: number;
  handlePageChange: (p: number) => void;
}) {
  const allPages = Array.from({ length: totalPages }).map((_, i) => i + 1);
  const pages = allPages.filter(
    (p) => p === 1 || p === totalPages || (p >= page - 1 && p <= page + 1),
  );
  const result: React.ReactNode[] = [];
  pages.forEach((p, idx, arr) => {
    if (idx > 0 && arr[idx - 1] !== p - 1) {
      result.push(
        <Typography key={`ellipsis-${p}`} variant="body2" sx={{ px: 1 }}>
          …
        </Typography>,
      );
    }
    result.push(
      <Button
        key={p}
        variant={p === page ? "contained" : "outlined"}
        onClick={() => handlePageChange(p)}
        sx={{ minWidth: 36, ...(p === page && { backgroundColor: "#FA965A" }) }}
      >
        {p}
      </Button>,
    );
  });
  return result;
}

export function getStatusLabel(status: string) {
  if (status === "on progress") return "On Progress";
  if (status === "non fraud") return "Non Fraud";
  return status.charAt(0).toUpperCase() + status.slice(1);
}

export const getStatusColor = (status: string): "default" | "error" | "success" | "warning" | "primary" => {
  switch (status?.toLowerCase()) {
    case "done":
      return "success";
    case "on progress":
      return "warning";
    case "open":
      return "error";
    case "eskalasi":
      return "primary";
    case "non fraud":
      return "success";
    case "fraud":
      return "error";
    default:
      return "default";
  }
};

export const formatDate = (dateString?: string) => {
  if (!dateString) return "N/A";
  try {
    return new Date(dateString).toLocaleDateString("id-ID");
  } catch {
    return dateString;
  }
};

export interface CaseHistoryEntry {
  case_id: string;
  log_id?: string;
  old_status: string;
  new_status: string;
  old_keterangan: string;
  new_keterangan: string;
  old_assignee: string;
  new_assignee: string;
  updated_by: string;
  updated_by_role: string;
  update_time: string;
}

export const validateDateRange = (
  start: string,
  end: string,
  setIsDateRangeValid: (val: boolean) => void,
  setDateTimeAlert: (msg: string) => void,
) => {
  if (!start || !end) {
    setIsDateRangeValid(true);
    setDateTimeAlert("");
    return;
  }
  const startDt = new Date(start);
  const endDt = new Date(end);
  if (endDt < startDt) {
    setIsDateRangeValid(false);
    setDateTimeAlert(
      "Tanggal selesai tidak boleh lebih awal dari pada tanggal mulai.",
    );
    return;
  }
  const monthsDiff =
    (endDt.getFullYear() - startDt.getFullYear()) * 12 +
    (endDt.getMonth() - startDt.getMonth());
  if (monthsDiff >= 3) {
    setIsDateRangeValid(false);
    setDateTimeAlert("Mohon Maaf Periode Hanya 3 Bulan Tidak Lebih");
  } else {
    setIsDateRangeValid(true);
    setDateTimeAlert("");
  }
};
