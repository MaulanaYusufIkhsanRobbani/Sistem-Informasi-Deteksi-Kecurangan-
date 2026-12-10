import React from 'react';
import { Dialog, DialogContent, Box, IconButton, Typography } from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import CustomerPegawaiDetail from '../pages/karyawan/CustomerPegawaiDetail';


const getStatusColor = (status: string | null) => {
  switch (status?.toLowerCase()) {
    case "done":
    case "non fraud":
      return { bg: '#e8f5e9', border: '#4caf50' };
    case "on progress":
      return { bg: '#fff3e0', border: '#ff9800' };
    case "open":
    case "fraud":
      return { bg: '#ffebee', border: '#f44336' };
    case "eskalasi":
      return { bg: '#e3f2fd', border: '#2196f3' };
    default:
      return { bg: '#fcfcfc', border: '#ccc' };
  }
};

interface CustomerPegawaiDetailPopupProps {
  open: boolean;
  onClose: () => void;
  nik_pendek: string | null;
  status?: string | null;
  title?: string;
  children?: React.ReactNode;
}

const CustomerPegawaiDetailPopup: React.FC<CustomerPegawaiDetailPopupProps> = ({
  open,
  onClose,
  nik_pendek,
  status,
  title,
  children,
}) => {
  if (!nik_pendek) return null;

  const statusStyle = getStatusColor(status || null);

  return (
  <Dialog
  open={open}
  onClose={onClose}
  maxWidth="lg"
  fullWidth
  PaperProps={{
    sx: { 
      height: '90vh', 
      maxHeight: '90vh',
      display: 'flex',
      flexDirection: 'column'
    },
  }}
>
   {/* Header */}
       <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', p: 2, borderBottom: '1px solid #e0e0e0', bgcolor: '#f5f5f5' }}>
         {/* Pembungkus baru agar CIF dan Status berdekatan */}
         <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
           <Typography variant="h6" sx={{ fontWeight: 'bold' }}>
             {title ?? `Detail Karyawan - NIK Pendek: ${nik_pendek}`}
           </Typography>

           {/* Kotak Status */}
           <div style={{
             border: `2px solid ${statusStyle.border}`,
             padding: '6px 24px',
             borderRadius: '6px',
             backgroundColor: statusStyle.bg,
             display: 'inline-block'
           }}>
             <Typography sx={{ fontWeight: 'bold', fontSize: '0.875rem' , textTransform: "capitalize" }}>
               {status || 'N/A'}
             </Typography>
           </div>
         </Box>

         {/* Tombol Close tetap berada di paling kanan */}
         <IconButton onClick={onClose} edge="end">
           <CloseIcon />
         </IconButton>
       </Box>

   {/* DialogContent */}
   <DialogContent 
     sx={{ 
       p: 0, 
       display: 'flex', 
       flexDirection: 'column',
       bgcolor: '#ffffff',
       overflow: 'hidden' 
     }}
   >
      <Box 
        sx={{ 
          flex: 1, 
          overflowY: 'auto', 
          width: '100%',
          display: 'flex',
          flexDirection: 'column'
        }}
      >
        {children ?? <CustomerPegawaiDetail nik_pendek={nik_pendek} />}
      </Box>
   </DialogContent>
 </Dialog>
  );
};

export default CustomerPegawaiDetailPopup;