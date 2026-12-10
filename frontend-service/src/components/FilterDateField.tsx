import React from "react";
import { Grid, TextField } from "@mui/material";

interface FilterDateFieldProps {
  label: string;
  type: "date" | "time";
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  error?: boolean;
  helperText?: string;
}

const FilterDateField: React.FC<FilterDateFieldProps> = ({
  label,
  type,
  value,
  onChange,
  error,
  helperText,
}) => {
  return (
    <Grid item xs={12} sm={6} md={2}>
      <TextField
        label={label}
        type={type}
        value={value}
        onChange={onChange}
        InputLabelProps={{ shrink: true }}
        fullWidth
        size="small"
        error={error}
        helperText={helperText}
      />
    </Grid>
  );
};

export default FilterDateField;