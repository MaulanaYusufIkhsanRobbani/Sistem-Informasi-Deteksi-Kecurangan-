import React from "react";
import {
  Box,
  Button,
  Chip,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import {
  Edit as EditIcon,
  SimCardDownloadRounded as SimCardDownloadRoundedIcon,
  Visibility as VisibilityIcon,
} from "@mui/icons-material";
import {
  formatDate,
  getStatusColor,
  statusOrder,
} from "../CaseIdConstants";
import PaginationNav from "../PaginationNav";

export interface CaseIdResultsTableProps {
  rows: any[];
  totalItems?: number;
  totalPages?: number;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  identifierLabel: string;
  getIdentifier: (row: any) => string;
  renderSymptoms: (symptoms: any, key: string) => React.ReactNode;
  flags: Record<string, string>;
  keterangan: Record<string, string>;
  onEdit: (row: any) => void;
  onDetail: (row: any) => void;
  onViewDocument: (caseId: string, logId?: string) => void;
}

export const DocumentDownloadButton: React.FC<{
  caseId: string;
  logId?: string;
  onViewDocument: (caseId: string, logId?: string) => void;
  variant?: "contained" | "outlined";
  size?: "small" | "medium" | "large";
}> = ({ caseId, logId, onViewDocument, variant = "contained", size = "small" }) => (
  <Button
    variant={variant}
    color="success"
    size={size}
    onClick={() => onViewDocument(caseId, logId)}
    startIcon={<SimCardDownloadRoundedIcon fontSize={size === "small" ? "small" : "inherit"} />}
  >
    Download
  </Button>
);

export const EmptyDocumentLabel: React.FC = () => (
  <Typography variant="body2" color="text.secondary">
    N/A
  </Typography>
);

const CaseIdResultsTable: React.FC<CaseIdResultsTableProps> = ({
  rows,
  totalItems,
  totalPages,
  page,
  pageSize,
  onPageChange,
  identifierLabel,
  getIdentifier,
  renderSymptoms,
  flags,
  keterangan,
  onEdit,
  onDetail,
  onViewDocument,
}) => (
  <>
    <TableContainer component={Paper}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>Case Id</TableCell>
            <TableCell>{identifierLabel}</TableCell>
            <TableCell>Symptoms</TableCell>
            <TableCell>Tanggal Deteksi</TableCell>
            <TableCell>Aksi</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Keterangan</TableCell>
            <TableCell align="center">Dokumen</TableCell>
          </TableRow>
        </TableHead>
        <TableBody key={`page-${page}-${totalItems}`}>
          {rows.map((row: any) => {
            const currentStatus = flags[row.case_id] ?? row.status;
            const hasDocument = statusOrder.includes(
              String(currentStatus).toLowerCase(),
            );
            return (
              <TableRow key={row.case_id}>
                <TableCell>{row.case_id}</TableCell>
                <TableCell>{getIdentifier(row)}</TableCell>
                <TableCell>
                  <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
                    {renderSymptoms(row.symptoms, getIdentifier(row))}
                  </Box>
                </TableCell>
                <TableCell>{formatDate(row?.detection_date)}</TableCell>
                <TableCell>
                  <Box sx={{ display: "flex", gap: 1 }}>
                    <Button
                      variant="outlined"
                      color="primary"
                      size="small"
                      startIcon={<EditIcon />}
                      onClick={() => onEdit(row)}
                    >
                      Edit
                    </Button>
                    <Button
                      variant="outlined"
                      color="error"
                      size="small"
                      startIcon={<VisibilityIcon />}
                      onClick={() => onDetail(row)}
                    >
                      Detail
                    </Button>
                  </Box>
                </TableCell>
                <TableCell>
                  <StatusChip status={currentStatus} />
                </TableCell>
                <TableCell>
                  {keterangan[row.case_id] ?? row.keterangan ?? "N/A"}
                </TableCell>
                <TableCell align="center">
                  {hasDocument &&
                    (row.log_id ? (
                      <DocumentDownloadButton
                        caseId={row.case_id}
                        logId={row.log_id}
                        onViewDocument={onViewDocument}
                      />
                    ) : (
                      <EmptyDocumentLabel />
                    ))}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </TableContainer>
    {rows.length > 0 && (
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          mt: 3,
        }}
      >
        <Typography variant="body2" color="text.secondary">
          Menampilkan {(page - 1) * pageSize + 1} ke{" "}
          {(page - 1) * pageSize + rows.length} dari {totalItems} Data
        </Typography>
        <PaginationNav
          page={page}
          totalPages={totalPages ?? 0}
          onPageChange={onPageChange}
        />
      </Box>
    )}
  </>
);

export const StatusChip: React.FC<{ status?: string }> = ({ status }) => (
  <Chip
    label={status ?? "N/A"}
    color={getStatusColor(status ?? "")}
    size="small"
    variant="outlined"
  />
);

export default React.memo(CaseIdResultsTable);
