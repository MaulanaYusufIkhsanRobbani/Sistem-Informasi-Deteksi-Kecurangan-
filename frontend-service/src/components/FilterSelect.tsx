import React from "react";
import {
  FormControl,
  FormHelperText,
  InputLabel,
  MenuItem,
  Select,
  SelectChangeEvent,
} from "@mui/material";

interface FilterSelectProps {
  label: string;
  value: string;
  onChange: (e: SelectChangeEvent<string>) => void;
  options: { value: string; label: string }[];
  disabled?: boolean;
  error?: boolean;
  helperText?: string;
  fullWidth?: boolean;
  allOption?: boolean;
  allLabel?: string;
  allValue?: string;
}

const FilterSelect: React.FC<FilterSelectProps> = ({
  label,
  value,
  onChange,
  options,
  disabled,
  error,
  helperText,
  fullWidth,
  allOption = true,
  allLabel,
  allValue = "",
}) => {
  return (
    <FormControl
      fullWidth={fullWidth ?? true}
      size="small"
      error={error}
      disabled={disabled}
    >
      <InputLabel>{label}</InputLabel>
      <Select
        value={value}
        onChange={onChange}
        label={label}
        disabled={disabled}
      >
        {allOption && (
          <MenuItem value={allValue}>
            <em>{allLabel ?? `Semua ${label}`}</em>
          </MenuItem>
        )}
        {options.map((opt) => (
          <MenuItem key={opt.value} value={opt.value}>
            {opt.label}
          </MenuItem>
        ))}
      </Select>
      {error && helperText && (
        <FormHelperText sx={{ fontWeight: "bold" }}>{helperText}</FormHelperText>
      )}
    </FormControl>
  );
};

export default FilterSelect;