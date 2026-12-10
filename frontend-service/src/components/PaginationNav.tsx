import React from "react";
import { Box, Button } from "@mui/material";
import { renderPaginationButtons } from "./CaseIdConstants";

export interface PaginationNavProps {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

const PaginationNav: React.FC<PaginationNavProps> = ({
  page,
  totalPages,
  onPageChange,
}) => (
  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
    <Button variant="outlined" onClick={() => onPageChange(1)} sx={{ minWidth: 36 }}>
      «
    </Button>
    <Button
      variant="outlined"
      onClick={() => onPageChange(page - 1)}
      sx={{ minWidth: 36 }}
    >
      ‹
    </Button>
    {renderPaginationButtons({
      page,
      totalPages,
      handlePageChange: onPageChange,
    })}
    <Button
      variant="outlined"
      onClick={() => onPageChange(page + 1)}
      sx={{ minWidth: 36 }}
    >
      ›
    </Button>
    <Button
      variant="outlined"
      onClick={() => onPageChange(totalPages)}
      disabled={page === totalPages}
      sx={{ minWidth: 36 }}
    >
      »
    </Button>
  </Box>
);

export default React.memo(PaginationNav);
