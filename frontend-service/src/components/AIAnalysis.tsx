import React from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  Psychology as PsychologyIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import { CustomerDetailResponse } from '../types';

interface AIAnalysisProps {

  customerData: CustomerDetailResponse | undefined;
  showHeader?: boolean;
  analysis: {
    summary: string;
    evidenceAnalysis?: string;
  } | null;
  loading: boolean;
  error: string | null;
  onGenerate: () => void;



}

const AIAnalysis: React.FC<AIAnalysisProps> = ({
  customerData,
  showHeader = true,
  analysis,
  loading,
  error,
  onGenerate,
}) => {
  const renderAnalysisSection = (title: string, content: string, icon: React.ReactNode) => (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          {icon}
          <Typography variant="h6" sx={{ ml: 1 }}>
            {title}
          </Typography>
        </Box>
        <Typography variant="body2" sx={{ whiteSpace: 'pre-line', lineHeight: 1.6 }}>
          {content}
        </Typography>
      </CardContent>
    </Card>
  );

  if (!customerData) {
    return (
      <Alert severity="warning">
        Data pelanggan tidak tersedia untuk analisis AI
      </Alert>
    );
  }


  return (
    <Box>
      {/* Analysis Controls */}
      <Box sx={{ mb: 3 }}>
        {showHeader && (
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6" color="primary">
              Gemini AI Analysis
            </Typography>
          </Box>
        )}

        {/* Model Selection & Generate Button */}
        <Box sx={{ display: 'flex', justifyContent: 'flex-end', alignItems: 'center', mb: 2 }}>


          <Button
            variant="contained"
            startIcon={loading ? <CircularProgress size={16} /> : <RefreshIcon />}
            onClick={onGenerate}
            disabled={loading}
            size="small"
          >
            {loading ? 'Analyzing...' : 'Analyze'}
          </Button>
        </Box>
      </Box>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Analysis Results */}
      {analysis ? (
        <Box>
          <Typography variant="h6" color="primary" sx={{ mb: 2 }}>
            Ringkasan
          </Typography>

          {renderAnalysisSection(
            'Ringkasan Profil Nasabah',
            analysis.summary,
            <PsychologyIcon color="primary" />,
          )}

    

        </Box>
      ) : (
        <Box sx={{ textAlign: 'center', py: 4 }}>
          <PsychologyIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
          <Typography variant="h6" color="text.secondary" gutterBottom>
            AI Analysis Belum Tersedia
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Klik tombol "Generate Analysis" untuk mendapatkan analisis cerdas dari AI Gemini
          </Typography>
        </Box>
      )}

    </Box>
  );
};

export default AIAnalysis;
