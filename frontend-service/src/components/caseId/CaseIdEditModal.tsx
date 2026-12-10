import React from "react";
import {
  Box,
  Button,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  FormControl,
  FormHelperText,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from "@mui/material";
import { Close as CloseIcon } from "@mui/icons-material";
import { CaseHistoryEntry, getStatusLabel } from "../CaseIdConstants";
import CaseIdDocumentUpload from "./CaseIdDocumentUpload";
import {
  ASSIGNEE_OPTIONS,
  HISTORY_COLUMNS,
  historyCellSx,
  historyHeaderSx,
} from "./caseIdShared";
import {
  DocumentDownloadButton,
  EmptyDocumentLabel,
} from "./CaseIdResultsTable";

export const UPLOAD_VISIBLE_STATUSES = [
  "open",
  "on progress",
  "done",
  "eskalasi",
  "non fraud",
  "fraud",
];

export interface CaseIdEditModalProps {
  open: boolean;
  onClose: () => void;
  editingCaseId: string | null;
  currentStatus: string;
  modalStatus: string;
  onStatusChange: (status: string) => void;
  modalKeterangan: string;
  onKeteranganChange: (keterangan: string) => void;
  modalAssignee: string;
  onAssigneeChange: (assignee: string) => void;
  statusOptions: string[];
  selectedFile: File | null;
  onFileChange: (file: File | null) => void;
  fileValidationError: string;
  onFileValidationError: (message: string) => void;
  isUploading: boolean;
  isSubmitting: boolean;
  onSubmit: () => void;
  history: CaseHistoryEntry[];
  onViewDocument: (caseId: string, logId?: string) => void;
  requireAssignee?: boolean;
  requireKeterangan?: boolean;
  assigneeError?: boolean;
  keteranganError?: boolean;
}

const CaseIdEditModal: React.FC<CaseIdEditModalProps> = ({
  open,
  onClose,
  editingCaseId,
  currentStatus,
  modalStatus,
  onStatusChange,
  modalKeterangan,
  onKeteranganChange,
  modalAssignee,
  onAssigneeChange,
  statusOptions,
  selectedFile,
  onFileChange,
  fileValidationError,
  onFileValidationError,
  isUploading,
  isSubmitting,
  onSubmit,
  history,
  onViewDocument,
  requireAssignee = false,
  requireKeterangan = false,
  assigneeError = false,
  keteranganError = false,
}) => {
  const documentRequired = ["done", "eskalasi"].includes(
    (modalStatus || "").toLowerCase(),
  );

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          minHeight: "70vh",
          maxHeight: "90vh",
          display: "flex",
          flexDirection: "column",
        },
      }}
    >
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          p: 2,
          borderBottom: "1px solid #e0e0e0",
          bgcolor: "#f5f5f5",
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: "bold" }}>
          Edit Case ID: {editingCaseId}
        </Typography>
        <IconButton onClick={onClose} edge="end">
          <CloseIcon />
        </IconButton>
      </Box>

      <DialogContent
        sx={{ flexGrow: 1, display: "flex", flexDirection: "column", gap: 3 }}
      >
        <Box>
          <Typography
            variant="subtitle2"
            sx={{ mb: 1, fontWeight: "bold", color: "text.secondary" }}
          >
            Riwayat Perubahan
          </Typography>
          <TableContainer
            component={Paper}
            variant="outlined"
            sx={{ maxHeight: 200, overflowY: "auto" }}
          >
            <Table stickyHeader size="small">
              <TableHead>
                <TableRow>
                  {HISTORY_COLUMNS.map((col) => (
                    <TableCell key={col.key} sx={historyHeaderSx}>
                      {col.label}
                    </TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {history.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={HISTORY_COLUMNS.length}
                      align="center"
                      sx={{ py: 2, color: "text.secondary" }}
                    >
                      Tidak ada riwayat perubahan
                    </TableCell>
                  </TableRow>
                ) : (
                  history.map((row, index) => (
                    <TableRow key={`${row.update_time}-${index}`} hover>
                      {HISTORY_COLUMNS.map((col) => {
                        if (col.key === "log_id") {
                          return (
                            <TableCell key={col.key} sx={historyCellSx}>
                              {row.log_id && row.case_id ? (
                                <DocumentDownloadButton
                                  caseId={row.case_id}
                                  logId={row.log_id}
                                  onViewDocument={onViewDocument}
                                  variant="outlined"
                                />
                              ) : (
                                <EmptyDocumentLabel />
                              )}
                            </TableCell>
                          );
                        }
                        return (
                          <TableCell key={col.key} sx={historyCellSx}>
                            {(row[col.key] as string) || "N/A"}
                          </TableCell>
                        );
                      })}
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>

        <Box sx={{ display: "flex", flexDirection: "column", gap: 2.5 }}>
          <FormControl fullWidth error={assigneeError}>
            <InputLabel id="assignee-select-label">
              Assignee{" "}
              {requireAssignee && !modalAssignee && (
                <span style={{ color: "red" }}> *</span>
              )}
            </InputLabel>
            <Select
              labelId="assignee-select-label"
              value={modalAssignee || ""}
              onChange={(e) => onAssigneeChange(e.target.value)}
              label="Assignee"
            >
              {ASSIGNEE_OPTIONS.map((option) => (
                <MenuItem key={option} value={option.toLowerCase().trim()}>
                  {option}
                </MenuItem>
              ))}
            </Select>
            {assigneeError && (
              <FormHelperText sx={{ color: "error.main" }}>
                Assignee wajib dipilih
              </FormHelperText>
            )}
          </FormControl>

          <FormControl fullWidth>
            <InputLabel>Status</InputLabel>
            <Select
              value={modalStatus}
              onChange={(e) => onStatusChange(e.target.value)}
              label="Status"
            >
              {UPLOAD_VISIBLE_STATUSES.map((status) => (
                <MenuItem key={status} value={status}>
                  {getStatusLabel(status)}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          {UPLOAD_VISIBLE_STATUSES.includes((modalStatus || "").toLowerCase()) && (
            <CaseIdDocumentUpload
              status={modalStatus}
              selectedFile={selectedFile}
              fileValidationError={fileValidationError}
              onFileChange={onFileChange}
              onValidationError={onFileValidationError}
            />
          )}

          <TextField
            label={
              <>
                Keterangan
                {requireKeterangan && !modalKeterangan?.trim() && (
                  <span style={{ color: "red" }}> *</span>
                )}
              </>
            }
            value={modalKeterangan || ""}
            onChange={(e) => onKeteranganChange(e.target.value)}
            multiline
            rows={4}
            fullWidth
            variant="outlined"
            error={keteranganError}
            helperText={keteranganError ? "Keterangan wajib diisi" : ""}
          />
        </Box>
      </DialogContent>

      <DialogActions sx={{ p: 2.5, pt: 0 }}>
        <Button onClick={onClose} color="inherit" variant="text" sx={{ fontWeight: "bold" }}>
          CANCEL
        </Button>
        <Button
          onClick={onSubmit}
          variant="contained"
          color="primary"
          disabled={
            isUploading ||
            isSubmitting ||
            (documentRequired && !selectedFile)
          }
        >
          {isUploading || isSubmitting ? (
            <CircularProgress size={16} color="inherit" />
          ) : (
            "Submit"
          )}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default React.memo(CaseIdEditModal);
