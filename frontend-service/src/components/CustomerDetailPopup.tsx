import React from 'react';
import CustomerPegawaiDetailPopup from './CustomerPegawaiDetailPopup';
import CustomerDetail from '../pages/nasabah/CustomerDetail';

interface CustomerDetailPopupProps {
  open: boolean;
  onClose: () => void;
  cif: string | null;
  status?: string | null;
}

const CustomerDetailPopup: React.FC<CustomerDetailPopupProps> = ({ open, onClose, cif, status }) => {
  if (!cif) return null;

  return (
    <CustomerPegawaiDetailPopup
      open={open}
      onClose={onClose}
      nik_pendek={cif}
      status={status}
      title={`Detail Customer - CIF: ${cif}`}
    >
      <CustomerDetail cif={cif} />
    </CustomerPegawaiDetailPopup>
  );
};

export default CustomerDetailPopup;
