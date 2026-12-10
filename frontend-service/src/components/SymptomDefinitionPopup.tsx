import React from "react";
import {
  Box,
  Typography,
  Dialog,
  DialogTitle,
  DialogContent,
  IconButton,
} from "@mui/material";
import { Close as CloseIcon } from "@mui/icons-material";
import { ThreeDot } from "react-loading-indicators";

export interface SymptomDefinitionPopupProps {
  open: boolean;
  onClose: () => void;
  selectedSymptomDef: any;
  isLoadingExplainer: boolean;
  explainerData: any;
}

export const SymptomDefinitionPopup: React.FC<SymptomDefinitionPopupProps> = ({
  open,
  onClose,
  selectedSymptomDef,
  isLoadingExplainer,
  explainerData,
}) => {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
    >
      <DialogTitle>
        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <Typography variant="h6">
            {selectedSymptomDef?.name || "Symptom Definition"}
          </Typography>
          <IconButton onClick={onClose} size="small">
            <CloseIcon />
          </IconButton>
        </Box>
      </DialogTitle>
      <DialogContent>
        {isLoadingExplainer && (
          <Box sx={{ display: "flex", justifyContent: "center", py: 3 }}>
            <ThreeDot />
          </Box>
        )}

        {!isLoadingExplainer && explainerData && (
          <Box sx={{ mt: 1 }}>
            {Array.isArray(explainerData?.data)
              ? explainerData.data.map((item: any) => (
                  <Typography
                    key={item?.id ?? item?.deskripsi ?? JSON.stringify(item)}
                    variant="body1"
                    sx={{ whiteSpace: "pre-wrap" }}
                  >
                    {item.deskripsi || JSON.stringify(item, null, 2)}
                  </Typography>
                ))
              : (() => {
                  const deskripsi = explainerData?.data?.deskripsi;
                  if (typeof deskripsi === "string") return deskripsi;
                  if (deskripsi && typeof deskripsi === "object") {
                    const values = Object.values(deskripsi);
                    return values.length > 0
                      ? values[0]
                      : JSON.stringify(deskripsi, null, 2);
                  }
                  return JSON.stringify(explainerData.data, null, 2);
                })()}
          </Box>
        )}

        {!isLoadingExplainer &&
          !explainerData &&
          selectedSymptomDef?.definition && (
            <Box sx={{ mt: 1 }}>
              {typeof selectedSymptomDef.definition === "string" ? (
                <Typography variant="body1">
                  {selectedSymptomDef.definition}
                </Typography>
              ) : (
                <Box>{selectedSymptomDef.definition}</Box>
              )}
            </Box>
          )}
      </DialogContent>
    </Dialog>
  );
};
