import React from "react";
import {
  Box,
  Button,
  IconButton,
  Typography,
} from "@mui/material";
import {
  Close as CloseIcon,
  InsertDriveFile as InsertDriveFileIcon,
  PictureAsPdf as PictureAsPdfIcon,
} from "@mui/icons-material";
import { requiresDocument } from "./caseIdShared";

export const MAX_FILE_SIZE = 10 * 1024 * 1024;

export interface CaseIdDocumentUploadProps {
  status: string;
  selectedFile: File | null;
  fileValidationError: string;
  onFileChange: (file: File | null) => void;
  onValidationError: (message: string) => void;
}

const CaseIdDocumentUpload: React.FC<CaseIdDocumentUploadProps> = ({
  status,
  selectedFile,
  fileValidationError,
  onFileChange,
  onValidationError,
}) => {
  const documentRequired = requiresDocument(status);

  const handleFileChange = (files: FileList | null) => {
    const file = files?.[0];
    if (!file) return;

    onValidationError("");

    const fileExtension = file.name.split(".").pop()?.toLowerCase();
    if (file.type !== "application/pdf" && fileExtension !== "pdf") {
      onValidationError(
        "Format file tidak didukung. Silakan unggah dokumen dalam format PDF.",
      );
      onFileChange(null);
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      onValidationError("Ukuran file tidak boleh lebih dari 10 MB!");
      onFileChange(null);
      return;
    }

    onFileChange(file);
  };

  return (
    <Box>
      <Typography
        variant="body2"
        sx={{
          mb: 1,
          fontWeight: "medium",
          color: fileValidationError ? "error.main" : "text.primary",
        }}
      >
        Upload Dokumen Pendukung {documentRequired ? "(Wajib)" : "(Opsional)"}{' '}
        {documentRequired && <span style={{ color: "red" }}> *</span>}
      </Typography>

      <Button
        variant="outlined"
        component="label"
        color={fileValidationError ? "error" : "primary"}
        startIcon={<InsertDriveFileIcon />}
        sx={{ textTransform: "none", mb: selectedFile ? 2 : 0 }}
      >
        Pilih File PDF
        <input
          type="file"
          hidden
          accept="application/pdf"
          value=""
          onChange={(e) => handleFileChange(e.target.files)}
        />
      </Button>

      {fileValidationError && (
        <Typography
          variant="caption"
          display="block"
          sx={{ mt: 0.5, color: "error.main", fontWeight: "medium" }}
        >
          ⚠️ {fileValidationError}
        </Typography>
      )}

      {selectedFile && (
        <Box
          sx={{
            mt: 1.5,
            p: 1,
            borderRadius: 1.5,
            width: "340px",
            height: "80px",
            border: "1px dashed",
            borderColor: "divider",
            backgroundColor: "action.hover",
            display: "flex",
            alignItems: "center",
            gap: 1.5,
            position: "relative",
            overflow: "hidden",
          }}
        >
          <Box
            sx={{
              width: "50px",
              height: "42px",
              borderRadius: 0.5,
              boxShadow: 1,
              overflow: "hidden",
              backgroundColor: "rgba(211, 47, 47, 0.04)",
              border: "1px solid",
              borderColor: "error.light",
              display: "flex",
              justifyContent: "center",
              alignItems: "center",
              flexShrink: 0,
            }}
          >
            <PictureAsPdfIcon sx={{ fontSize: 24, color: "error.main" }} />
          </Box>

          <Box
            sx={{
              display: "flex",
              flexDirection: "column",
              flexGrow: 1,
              minWidth: 0,
              pr: 4,
            }}
          >
            <Typography
              variant="caption"
              sx={{
                color: "success.main",
                fontWeight: "bold",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
            >
              ✓ {selectedFile.name}
            </Typography>
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ fontSize: "10px" }}
            >
              {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
              <span
                style={{
                  marginLeft: "6px",
                  color: "#757575",
                  fontWeight: "bold",
                }}
              >
                • PDF
              </span>
            </Typography>
          </Box>

          <IconButton
            size="small"
            color="error"
            onClick={() => {
              onFileChange(null);
              onValidationError("");
            }}
            sx={{
              position: "absolute",
              right: 8,
              top: "50%",
              transform: "translateY(-50%)",
              p: 0.4,
              backgroundColor: "rgba(211, 47, 47, 0.08)",
              "&:hover": {
                backgroundColor: "error.main",
                color: "white",
              },
              zIndex: 10,
            }}
          >
            <CloseIcon sx={{ fontSize: 16 }} />
          </IconButton>
        </Box>
      )}

      {documentRequired && !selectedFile && !fileValidationError && (
        <Typography
          variant="caption"
          display="block"
          sx={{ mt: 0.5, color: "error.main" }}
        >
          ⚠️ Dokumen wajib diunggah untuk status ini
        </Typography>
      )}
    </Box>
  );
};

export default React.memo(CaseIdDocumentUpload);
