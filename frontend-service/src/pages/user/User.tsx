import React, { useState, useCallback } from "react";
import {
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  TextField,
  Typography,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  IconButton,
  CircularProgress,
} from "@mui/material";
import MenuItem from "@mui/material/MenuItem";
import { Add, Edit, Delete, Close } from "@mui/icons-material";
import { useQuery } from "@tanstack/react-query";
import { customerAPI } from "../../services/api";

interface UserData {
  nik: string;
  nama: string;
  role_code: string;
  description: string;
  unit_kerja: string;
}

const User: React.FC = () => {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(15);

  const {
    data: usersData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ["users-all", search, page, pageSize],
    queryFn: () => {
      return customerAPI.getUsersAll();
    },
    staleTime: 5 * 60 * 1000, // Cache for 5 minutes
    gcTime: 10 * 60 * 1000, // Keep in cache for 10 minutes
    refetchOnWindowFocus: false,
  });

  const [openDialog, setOpenDialog] = useState(false);
  const [editingUser, setEditingUser] = useState<UserData | null>(null);
  const [formData, setFormData] = useState<UserData>({
    nik: "",
    nama: "",
    role_code: "",
    description: "",
    unit_kerja: "",
  });
  const [formErrors, setFormErrors] = useState<Partial<UserData>>({});
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [userToDelete, setUserToDelete] = useState<string | null>(null);

  const filteredUsers =
    usersData?.users?.filter((user: UserData) =>
      user.nik.toLowerCase().includes(search.toLowerCase()),
    ) || [];

  const totalItems = filteredUsers.length;
  const totalPages = Math.ceil(filteredUsers.length / pageSize);
  const startIndex = (page - 1) * pageSize;

  const handleOpenAdd = () => {
    setEditingUser(null);
    setFormData({
      nik: "",
      nama: "",
      role_code: "",
      description: "",
      unit_kerja: "",
    });
    setFormErrors({});
    setOpenDialog(true);
  };

  const handleOpenEdit = (user: UserData) => {
    setEditingUser(user);
    setFormData(user);
    setFormErrors({});
    setOpenDialog(true);
  };

  const handleCloseDialog = () => {
    setOpenDialog(false);
    setFormErrors({});
  };

  const validateForm = (): boolean => {
    const errors: Partial<UserData> = {};

    if (!formData.nik.trim()) {
      errors.nik = "NIK wajib diisi";
    } else if (formData.nik.trim().length  !==  15) {
      errors.nik = "NIK tidak boleh lebih dari 15 karakter";
    }
    if (!formData.nama.trim()) {
      errors.nama = "Nama wajib diisi";
    }
    if (!formData.role_code.trim()) {
      errors.role_code = "Role Code wajib dipilih";
    }
    if (!formData.unit_kerja.trim()) {
      errors.unit_kerja = "Divisi wajib diisi";
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSave = async () => {
    if (!validateForm()) {
      return;
    }

    try {
      if (editingUser) {
        await customerAPI.updateUser(formData.nik, {
          nama: formData.nama,
          role_code: formData.role_code,
          description: formData.description,
          unit_kerja: formData.unit_kerja,
        });
      } else {
        await customerAPI.createUser(formData);
      }
      setOpenDialog(false);
      setFormErrors({});
      refetch();
    } catch (error) {
      console.error("Error saving user:", error);
    }
  };

  const handleConfirmDelete = async () => {
    if (userToDelete) {
      try {
        await customerAPI.deleteUser(userToDelete);
        refetch(); // Refetch data after deleting user
      } catch (error) {
        console.error("Error deleting user:", error);
      }
      setDeleteDialogOpen(false);
      setUserToDelete(null);
    }
  };

  const handlePageChange = useCallback(
    (newPage: number) => {
      if (newPage >= 1 && newPage <= totalPages) {
        setPage(newPage);
      }
    },
    [totalPages],
  );

  return (
    <Box sx={{ p: 4 }}>
      {/* Header */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          mb: 3,
        }}
      >
        <Typography variant="h5" fontWeight="bold">
          User Dashboard
        </Typography>
        <Button
          variant="contained"
          color="success"
          startIcon={<Add />}
          onClick={handleOpenAdd}
        >
          Tambah User
        </Button>
      </Box>

      {/* Search Bar */}
      <TextField
        label="Cari NIK user"
        variant="outlined"
        size="small"
        fullWidth
        sx={{ mb: 3 }}
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {/* Page Size */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "flex-end",
          alignItems: "center",
          gap: 1,
          mb: 3,
        }}
      >
        <Typography variant="body2" color="text.secondary">
          Lihat Detail
        </Typography>
        <TextField
          select
          size="small"
          value={pageSize}
          onChange={(e) => {
            setPageSize(Number(e.target.value));
            setPage(1);
          }}
          sx={{ minWidth: 80 }}
        >
          {[10, 25, 50, 100].map((size) => (
            <MenuItem key={size} value={size}>
              {size}
            </MenuItem>
          ))}
        </TextField>
        <Typography variant="body2" color="text.secondary">
          baris
        </Typography>
      </Box>

      {/* Table */}
      <Paper sx={{ width: "100%", overflow: "hidden" }}>
        {isLoading && (
          <Box sx={{ display: "flex", justifyContent: "center", p: 3 }}>
            <CircularProgress />
            <Typography variant="body1" sx={{ ml: 2 }}>
              Loading users...
            </Typography>
          </Box>
        )}
        {error && !isLoading && (
          <Box sx={{ p: 3 }}>
            <Typography variant="body1" color="error">
              Error loading users: {error.message}
            </Typography>
          </Box>
        )}
        {!isLoading && !error && (
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                      fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    No
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                      fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    NIK
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                       fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    Nama
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                       fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    Role Code
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                         fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    Description
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                    fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                  >
                    Unit Kerja
                  </TableCell>
                  <TableCell
                    sx={{
                      backgroundColor: "#FFFF",
                      color: "black",
                        fontWeight: 700,
                      borderRight: "1px solid #e0e0e0",
                      borderBottom: "1px solid #e0e0e0",
                    }}
                    align="center"
                  >
                    Aksi
                  </TableCell>
                </TableRow>
              </TableHead>

              <TableBody>
                {filteredUsers
                  .slice(
                    (page - 1) * pageSize,
                    (page - 1) * pageSize + pageSize,
                  )
                  .map((user: UserData, index: number) => (
                    <TableRow
                      key={user.nik}
                      hover
                      sx={{
                        "& td": { borderBottom: "1px solid rgba(0,0,0,0.12)" },
                        "&:hover": { backgroundColor: "rgba(7, 12, 8, 0.04)" },
                      }}
                    >
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {startIndex + index + 1}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {user.nik}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {user.nama}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {user.role_code}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {user.description}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                      >
                        {user.unit_kerja}
                      </TableCell>
                      <TableCell
                        sx={{ borderRight: "1px solid rgba(0,0,0,0.12)" }}
                        align="center"
                      >
                        <IconButton
                          onClick={() => handleOpenEdit(user)}
                          color="primary"
                        >
                          <Edit />
                        </IconButton>
                        <IconButton
                          onClick={() => {
                            setUserToDelete(user.nik);
                            setDeleteDialogOpen(true);
                          }}
                          color="error"
                        >
                          <Delete />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))}
                {filteredUsers.length === 0 && (
                  <TableRow>
                    <TableCell
                      colSpan={6}
                      align="center"
                      sx={{ borderBottom: "1px solid rgba(0,0,0,0.12)" }}
                    >
                      Tidak ada data ditemukan
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>

      {/* Footer */}
      {filteredUsers.length > 0 && (
        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            mt: 3,
          }}
        >
          {/* Info Total Data */}
          <Typography variant="body2" color="text.secondary">
            Data {(page - 1) * pageSize + 1} sampai{" "}
            {(page - 1) * pageSize + filteredUsers.length} dari {totalItems}{" "}
            Total
          </Typography>

          {/* Pagination */}
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            {/* First Page */}
            <Button
              variant="outlined"
              onClick={() => handlePageChange(1)}
              sx={{ minWidth: 36 }}
            >
              «
            </Button>

            {/* Prev */}
            <Button
              variant="outlined"
              onClick={() => handlePageChange(page - 1)}
              sx={{ minWidth: 36 }}
            >
              ‹
            </Button>

            {/* Nomor halaman dengan ellipsis */}
            {Array.from({ length: totalPages })
              .map((_, i) => i + 1)
              .filter(
                (p) =>
                  p === 1 ||
                  p === totalPages ||
                  (p >= page - 1 && p <= page + 1),
              )
              .map((p, idx, arr) => (
                <React.Fragment key={p}>
                  {idx > 0 && arr[idx - 1] !== p - 1 && (
                    <Typography variant="body2" sx={{ px: 1 }}>
                      …
                    </Typography>
                  )}
                  <Button
                    variant={p === page ? "contained" : "outlined"}
                    onClick={() => handlePageChange(p)}
                    sx={{
                      minWidth: 36,
                      ...(p === page && { backgroundColor: "#FA965A" }),
                    }}
                  >
                    {p}
                  </Button>
                </React.Fragment>
              ))}

            {/* Next */}
            <Button
              variant="outlined"
              onClick={() => handlePageChange(page + 1)}
              sx={{ minWidth: 36 }}
            >
              ›
            </Button>

            {/* Last Page */}
            <Button
              variant="outlined"
              onClick={() => handlePageChange(totalPages)}
              disabled={page === totalPages}
              sx={{ minWidth: 36 }}
            >
              »
            </Button>
          </Box>
        </Box>
      )}

      {/* Add/Edit Dialog */}
      <Dialog
        open={openDialog}
        onClose={handleCloseDialog}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>{editingUser ? "Edit User" : "Tambah User"}</DialogTitle>
        <DialogContent>
          <TextField
            label="NIK"
            fullWidth
            margin="dense"
            required
            value={formData.nik}
            onChange={(e) => setFormData({ ...formData, nik: e.target.value })}
            error={!!formErrors.nik}
            helperText={formErrors.nik}
          />
          <TextField
            label="Nama"
            fullWidth
            margin="dense"
            required
            value={formData.nama}
            onChange={(e) => setFormData({ ...formData, nama: e.target.value })}
            error={!!formErrors.nama}
            helperText={formErrors.nama}
          />
          <TextField
            label="Role Code"
            fullWidth
            margin="dense"
            select
            required
            value={formData.role_code}
            onChange={(e) =>
              setFormData({ ...formData, role_code: e.target.value })
            }
            error={!!formErrors.role_code}
            helperText={formErrors.role_code}
          >
            <MenuItem value="mrok">MROK</MenuItem>
            <MenuItem value="kanwil">Kanwil</MenuItem>
            <MenuItem value="spi">SPI</MenuItem>
            <MenuItem value="admin">Admin</MenuItem>
          </TextField>
          <TextField
            label="Description"
            fullWidth
            margin="dense"
            value={formData.description}
            onChange={(e) =>
              setFormData({ ...formData, description: e.target.value })
            }
          />
          <TextField
            label="Unit Kerja"
            fullWidth
            margin="dense"
            required
            value={formData.unit_kerja}
            onChange={(e) =>
              setFormData({ ...formData, unit_kerja: e.target.value })
            }
            error={!!formErrors.unit_kerja}
            helperText={formErrors.unit_kerja}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDialog} color="inherit">
            Batal
          </Button>
          <Button onClick={handleSave} color="success" variant="contained">
            Simpan
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={deleteDialogOpen}
        onClose={() => setDeleteDialogOpen(false)}
        maxWidth="xs"
      >
        <DialogTitle>
          Konfirmasi Hapus
          <IconButton
            aria-label="close"
            onClick={() => setDeleteDialogOpen(false)}
            sx={{
              position: "absolute",
              right: 8,
              top: 8,
              color: (theme) => theme.palette.grey[500],
            }}
          >
            <Close />
          </IconButton>
        </DialogTitle>
        <DialogContent>
          <Typography>
            Apakah Anda yakin ingin menghapus user dengan NIK {userToDelete}?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteDialogOpen(false)} color="inherit">
            Tidak
          </Button>
          <Button
            onClick={handleConfirmDelete}
            color="error"
            variant="contained"
          >
            Ya
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default User;
