import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { Box, CircularProgress } from '@mui/material';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import Layout from './components/Layout';
import Login from './pages/login/Login';
import Dashboard from './pages/nasabah/Dashboard';
import DashboardPegawai from './pages/karyawan/DashboardPegawai';
import CaseIdPegawai from './pages/karyawan/CaseIdPegawai';
import Analytics from './pages/nasabah/Analytics';
import AnalyticsPegawai from './pages/karyawan/AnalyticsPegawai';
import CustomerDetail from './pages/nasabah/CustomerDetail';
import CaseId from './pages/nasabah/CaseId';
import User from './pages/user/User';

// Create theme
const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
  },
});

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

// Protected Route Component
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  // Show loading while checking authentication
  if (isLoading) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '100vh',
          bgcolor: 'background.default'
        }}
      >
        <CircularProgress size={60} />
      </Box>
    );
  }

  // If not authenticated, redirect to login (which is now root path)
  if (!isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
};

// Main App Content
const AppContent: React.FC = () => {

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <Routes>
          {/* Root path shows Login component (SSO auto-redirect) */}
          <Route path="/" element={<Login />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Layout>
                  <Dashboard />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics"
            element={
              <ProtectedRoute>
                <Layout>
                  <Analytics />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/customer/:cif"
            element={
              <ProtectedRoute>
                <Layout>
                  <CustomerDetail />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/caseid"
            element={
              <ProtectedRoute>
                <Layout>
                  <CaseId />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/user"
            element={
              <ProtectedRoute>
                <Layout>
                  <User />
                </Layout>
              </ProtectedRoute>
            }
          />
          {/* karyawan routes */}
          <Route
            path="/dashboard-pegawai"
            element={
              <ProtectedRoute>
                <Layout>
                  <DashboardPegawai/>
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/analytics-pegawai"
            element={
              <ProtectedRoute>
                <Layout>
                  <AnalyticsPegawai />
                </Layout>
              </ProtectedRoute>
            }
          />
        </Routes>
        <Routes>
          <Route
            path="/caseid-pegawai"
            element={
              <ProtectedRoute>
                <Layout>
                  <CaseIdPegawai/>
                </Layout>
              </ProtectedRoute>
            }
          />
        </Routes>
        
      </Router>
    </ThemeProvider>
  );
};

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
