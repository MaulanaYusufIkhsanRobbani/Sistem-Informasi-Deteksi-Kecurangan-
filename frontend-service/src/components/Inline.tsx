import React, { useState } from 'react';
import {
  Snackbar,
  Alert,
  AlertColor,
} from '@mui/material';

interface InlineNotificationProps {
  message: string;
  severity: AlertColor;
  open: boolean;
  onClose: () => void;
  autoHideDuration?: number;
}

const InlineNotification: React.FC<InlineNotificationProps> = ({
  message,
  severity,
  open,
  onClose,
  autoHideDuration = 5000,
}) => {
  return (
    <Snackbar
      open={open}
      autoHideDuration={autoHideDuration}
      onClose={onClose}
      anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      sx={{
        position: 'relative',
        top: '60px', // Adjust this value to position it below the table title
        zIndex: 1300,
      }}
    >
      <Alert
        onClose={onClose}
        severity={severity}
        variant="filled"
        sx={{
          width: '35%',
          margin: '0 auto',
          minHeight: '48px',
          display: 'flex',
          alignItems: 'center',
          fontSize: '14px',
          '& .MuiAlert-icon': {
            fontSize: '20px',
          },
          '& .MuiAlert-message': {
            fontSize: '14px',
            fontWeight: 500,
          },
          '& .MuiButton-root': {
            padding: '2px',
            minWidth: 'auto',
            marginLeft: '8px',
            '& .MuiSvgIcon-root': {
              fontSize: '16px',
            },
          },
        }}
      >
        {message}
      </Alert>
    </Snackbar>
  );
};

// Hook untuk mengelola notifikasi inline
export const useInlineNotification = () => {
  const [notification, setNotification] = useState<{
    open: boolean;
    message: string;
    severity: AlertColor;
  }>({
    open: false,
    message: '',
    severity: 'info',
  });

  const showNotification = (message: string, severity: AlertColor = 'info') => {
    if (notification.open) return; // Prevent showing if already open
    setNotification({
      open: true,
      message,
      severity,
    });
  };

  const hideNotification = () => {
    setNotification(prev => ({
      ...prev,
      open: false,
    }));
  };

  return {
    notification,
    showNotification,
    hideNotification,
  };
};

export default InlineNotification;
