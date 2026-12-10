import { CustomerDetailResponse } from '../types';

interface EvidenceGraphNode {
  id: string;
  label: string;
  type: 'customer' | 'transaction' | 'account' | 'relationship';
  properties: Record<string, any>;
}

interface EvidenceGraphEdge {
  source: string;
  target: string;
  relationship: string;
  properties?: Record<string, any>;
}

interface EvidenceGraph {
  nodes: EvidenceGraphNode[];
  links: EvidenceGraphEdge[];
}

interface GeminiRequest {
  customerData: CustomerDetailResponse;
  evidenceGraph?: EvidenceGraph;
  analysisType: 'summary' | 'risk' | 'behavioral' | 'recommendations' | 'evidence';
  model?: string;
}



interface ApiResponse<T> {
  responseCode: string;
  responseDesc: string;
  data: T;
}


class GeminiService {
  private readonly apiUrl: string;

  constructor() {
    // Use the same API base URL as the rest of the app
    this.apiUrl = process.env.REACT_APP_API_URL as string || '';
  }

  /**
   * Analyze customer data and provide insights
   */
  async analyzeCustomerData(customerDetail: CustomerDetailResponse): Promise<string> {
      return this.callGeminiAPI(customerDetail, undefined, 'summary');
  }

  /**
   * Generate comprehensive customer profile analysis
   */
async generateCustomerProfile(
  customerDetail: CustomerDetailResponse,
  evidenceGraph?: EvidenceGraph,
  model?: string
): Promise<{
  summary: string;
  evidenceAnalysis?: string;
}> {
  try {
    // Mengirim tipe request baru 'summary' (atau buat janji dengan backend untuk handle dua-duanya jika evidenceGraph dikirim)
    // HANYA ADA SATU AWAIT DAN SATU CALL DI SINI
    const responseText = await this.callGeminiAPI(
      customerDetail, 
      evidenceGraph, 
      'summary', // Mengalah ke salah satu tipe api tergantung kondisi data
      model ?? "gemini-2.5-flash"
    );

    // Jika backend kamu HANYA mengembalikan string teks biasa (bukan JSON), 
    // kamu terpaksa memisahkan teksnya di FE atau menampilkannya di satu tempat.
    return {
      summary: responseText, 
      evidenceAnalysis: evidenceGraph ? responseText : undefined
    };

  } catch (error) {
    console.error('Error generating customer profile:', error);
    throw new Error('Failed to generate customer profile analysis');
  }
}

  /**
   * Call Gemini API through backend
   */
  private async callGeminiAPI(
    customerDetail: CustomerDetailResponse,
    evidenceGraph: EvidenceGraph | undefined,
    analysisType: 'summary' | 'risk' | 'behavioral' | 'recommendations' | 'evidence',
    model?: string
  ): Promise<string> {
    try {
      const requestBody: GeminiRequest = {
        customerData: customerDetail,
        evidenceGraph,
        analysisType,
        model: model ?? "gemini-2.5-flash"
      };

      const response = await fetch(`${this.apiUrl}/api/gemini/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'apiKey': process.env.REACT_APP_API_KEY as string,
          // Include auth token if available
          ...(sessionStorage.getItem('auth_token') && {
            'Authorization': `Bearer ${sessionStorage.getItem('auth_token')}`
          })
        },
        body: JSON.stringify(requestBody)
      });

      if (!response.ok) {
        throw new Error(`API call failed: ${response.status}`);
      }

      const result: ApiResponse<{ analysis: string }> = await response.json();

      if (!result.responseCode.startsWith('200')) {
        throw new Error(result.responseDesc ?? 'Analysis failed');
      }

      return result.data.analysis;
    } catch (error) {
      console.error(`Error calling Gemini API for ${analysisType}:`, error);
      return `Maaf, terjadi kesalahan saat menganalisis ${analysisType}. Silakan coba lagi nanti.`;
    }
  }
}

// Export singleton instance
export const geminiService = new GeminiService();
export default geminiService;