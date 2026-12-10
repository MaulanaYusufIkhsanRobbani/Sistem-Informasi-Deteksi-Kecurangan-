import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Alert,
  CircularProgress,
} from '@mui/material';
import {
  Business as BusinessIcon,
  Security as SecurityIcon,
} from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import logo from '../../img/mrok.jpg';

const Login: React.FC = () => {
  const { loginWithSSO, handleSSOCallback, isLoading, isAuthenticated, isSSOLogin } = useAuth();
  const [error, setError] = useState<string>('');
  const [hasInitiatedSSO, setHasInitiatedSSO] = useState(false);
  const [hasProcessedCallback, setHasProcessedCallback] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();


  const ssoErrorState = Boolean((location.state as any)?.ssoError);

  // Handle SSO callback on component mount
  useEffect(() => {
    const handleSSOCallbackOnMount = async () => {
      const urlParams = new URLSearchParams(location.search);
      const authorizationCode = urlParams.get('code');
      const errorParam = urlParams.get('error');

      // Handle error from SSO provider
      if (errorParam) {
        console.error('SSO Error:', errorParam, urlParams.get('error_description'));
        setError(`SSO Error: ${errorParam} - ${urlParams.get('error_description') ?? 'Unknown error'}`);
        setHasProcessedCallback(true);
        setHasInitiatedSSO(true); // cegah auto redirect ulang ke SSO
        return;
      }

      // Handle authorization code
      if (authorizationCode && !isAuthenticated && !hasProcessedCallback) {
        setHasProcessedCallback(true);
        try {
          setError('');
          await handleSSOCallback(authorizationCode);
          // Redirect to dashboard after successful authentication
          navigate('/dashboard', { replace: true });
        } catch (error: any) {
          console.error('SSO callback error:', error);

          // Kalau AuthContext sudah menangani redirect sepenuhnya
          // (hard redirect ke halaman SSO eksternal via
          // location.replace), JANGAN lakukan apa-apa lagi di sini.
          // Tidak navigate, tidak setError, tidak setHasInitiatedSSO
          // dengan cara yang memicu render tambahan — biarkan browser
          // menyelesaikan navigasi keluar dari SPA dengan tenang.
          // Melakukan navigate('/') di sini adalah race condition yang
          // menyebabkan Login remount dan auto-trigger SSO lagi
          // sebelum location.replace() sempat selesai (loop "refresh
          // terus").
          if (error?.message === 'SSO_REDIRECT_HANDLED') {
            return;
          }

          // Loop terdeteksi: JANGAN redirect apapun lagi (baik ke SSO
          // maupun ke '/'), supaya user benar-benar berhenti di sini
          // dan melihat pesan errornya, bukan ikut ter-refresh lagi.
          if (error?.message === 'SSO_LOOP_DETECTED') {
            setHasInitiatedSSO(true); // cegah auto-trigger SSO lagi
            setHasProcessedCallback(true);
            setError(
              'Terjadi loop saat proses login SSO. Silakan hubungi ' +
                'administrator, atau tutup semua tab yang terhubung ke ' +
                'SSO lalu muat ulang halaman ini secara manual.',
            );
            return;
          }

          // Tandai supaya effect auto-redirect SSO di bawah tidak
          // langsung memicu login SSO lagi (mencegah infinite loop
          // ketika NIK tidak terdaftar / error lainnya).
          setHasInitiatedSSO(true);

          // Bersihkan query string (?code=...) dan pindah ke halaman
          // login bersih, bawa flag ssoError lewat state.
          navigate('/', { replace: true, state: { ssoError: true } });

          setError(error.message || 'SSO authentication failed');
        }
      }
    };

    if (!hasProcessedCallback && !isLoading) {
      handleSSOCallbackOnMount();
    }
  }, [location.search, handleSSOCallback, isAuthenticated, navigate, hasProcessedCallback, isLoading]);

  // Auto redirect to SSO on component mount if not authenticated and no callback/error
  useEffect(() => {
    const urlParams = new URLSearchParams(location.search);
    const authorizationCode = urlParams.get('code');
    const errorParam = urlParams.get('error');

    if (!isAuthenticated &&
        !authorizationCode &&
        !errorParam &&
        !ssoErrorState &&        // jangan auto-redirect kalau baru saja error SSO
        !hasInitiatedSSO &&
        !isLoading &&
        !hasProcessedCallback) {
      setHasInitiatedSSO(true);
      try {
        setError('');
        loginWithSSO();
      } catch (error: any) {
        console.error('Failed to initiate SSO:', error);
        setError(error.message || 'Failed to initiate SSO login');
      }
    }
  }, [isAuthenticated, location.search, ssoErrorState, hasInitiatedSSO, isLoading, loginWithSSO, hasProcessedCallback]);

  // Redirect if already authenticated
  useEffect(() => {
    if (isAuthenticated) {
      navigate('/dashboard', { replace: true });
    }
  }, [isAuthenticated, navigate]);


  // Show loading only when checking authentication status
  if (isLoading) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '100vh',
          bgcolor: 'background.default',
          p: 2
        }}
      >
        <Card sx={{ maxWidth: 400, width: '100%', boxShadow: 3 }}>
          <CardContent sx={{ p: 4, textAlign: 'center' }}>
            {/* Header */}
            <Box sx={{ mb: 3 }}>
              <img src={logo} alt="Logo" style={{ width: 100, height: 50 }} />
              <Typography variant="h4" component="h1" gutterBottom>
                 Fraud Detection System Nasabah
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
                Checking authentication...
              </Typography>
            </Box>

            {/* Loading */}
            <CircularProgress size={60} sx={{ mb: 2 }} />
            <Typography variant="body1" color="text.secondary">
              Authenticating...
            </Typography>

            {/* Error Alert */}
            {error && (
              <Alert severity="error" sx={{ mt: 3 }}>
                {error}
              </Alert>
            )}
          </CardContent>
        </Card>
      </Box>
    );
  }

  // Show SSO redirect loading when actively redirecting to SSO
  if (isSSOLogin) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '100vh',
          bgcolor: 'background.default',
          p: 2
        }}
      >
        <Card sx={{ maxWidth: 400, width: '100%', boxShadow: 3 }}>
          <CardContent sx={{ p: 4, textAlign: 'center' }}>
            {/* Header */}
            <Box sx={{ mb: 3 }}>
              <SecurityIcon sx={{ fontSize: 48, color: 'primary.main', mb: 2 }} />
              <Typography variant="h4" component="h1" gutterBottom>
                SSO Authentication
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
                Redirecting to SSO...
              </Typography>
            </Box>

            {/* Loading */}
            <CircularProgress size={60} sx={{ mb: 2 }} />
            <Typography variant="body1" color="text.secondary">
              Redirecting to SSO...
            </Typography>

            {/* Error Alert */}
            {error && (
              <Alert severity="error" sx={{ mt: 3 }}>
                {error}
              </Alert>
            )}
          </CardContent>
        </Card>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        bgcolor: 'background.default',
        p: 2
      }}
    >
      <Card sx={{ maxWidth: 400, width: '100%', boxShadow: 3 }}>
        <CardContent sx={{ p: 4, textAlign: 'center' }}>
          {/* Header */}
          <Box sx={{ mb: 3 }}>
            <BusinessIcon sx={{ fontSize: 48, color: 'primary.main', mb: 2 }} />
            <Typography variant="h4" component="h1" gutterBottom>
              Suspicious Customer Analysis
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Aplikasi ini menggunakan SSO untuk autentikasi
            </Typography>
          </Box>

          {/* Error Alert */}
          {error && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          {/* Info */}
          <Box sx={{ mb: 3 }}>
            <SecurityIcon sx={{ fontSize: 32, color: 'primary.main', mb: 1 }} />
            <Typography variant="body1" sx={{ mb: 1 }}>
              Anda akan diarahkan ke halaman login SSO
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Pastikan Anda memiliki akun yang aktif
            </Typography>
          </Box>

          {/* Footer */}
          <Typography variant="body2" color="text.secondary" sx={{ mt: 3 }}>
            Sistem monitoring nasabah mencurigakan PT (Persero)
          </Typography>
        </CardContent>
      </Card>
    </Box>
  );
};

export default Login;
