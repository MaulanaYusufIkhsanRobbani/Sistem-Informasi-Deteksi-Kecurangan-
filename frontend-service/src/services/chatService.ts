import axios from 'axios';

// ==========================================
// INTERFACES
// ==========================================
export interface ChatResponse {
  agent_id?: string;
  session_id?: string;
  next_step?: string | null;
  response?: string | { content: string }[];
  slots_collected?: Record<string, string>;
  chatbot_response?: string;
  cif?: string;
  last_modified?: string;
  title?: string;
}

export interface ApiWrapper<T> {
  responseCode: string;
  responseDesc: string;
  data: T;
  error: string | null;
}

export interface FetchChatResult {
  source: 'history' | 'prompt';
  isBilled: boolean;
  data: ChatResponse | ChatResponse[];
}

// ==========================================
// SERVICE CLASS
// ==========================================
class ChatService {
  private readonly apiUrl: string;

  constructor() {
    this.apiUrl = process.env.REACT_APP_API_URL as string || '';
  }

  public async fetchChatDataByCif(
    cif: string | number,
    payload: Record<string, string | number | boolean> = {}
  ): Promise<FetchChatResult> {
    if (!cif) throw new Error("CIF / NIK wajib diisi!");
    const stringCif = String(cif);
    const baseUrl = `${this.apiUrl}/api/chat`;

    try {
      // 1. Cek History
      const getAuthToken = (): string | null => {
      return sessionStorage.getItem("auth_token");
      };    

      const token = getAuthToken();
      const historyRes = await axios.get<ApiWrapper<ChatResponse | ChatResponse[]>>(
        `${baseUrl}/history-prompts`,
        {
          params: { cif: stringCif },
          headers: {
            Authorization: `Bearer ${token}`,
            apiKey: (process.env.REACT_APP_API_KEY as string) || '',
          },
        }
      );

      const historyData = historyRes.data.data;
      const hasHistory = Array.isArray(historyData)
        ? historyData.length > 0
        : Boolean(historyData && Object.keys(historyData).length > 0);

      // Jika ada history
      if (hasHistory) {
        return { source: 'history', isBilled: false, data: historyData };
      }

      // 2. Jika tidak ada history -> Nembak Prompt (API No. 1 - Billing)
      const promptRes = await axios.get<ApiWrapper<ChatResponse>>(
        `${baseUrl}/prompt`,
        { 
           params: { cif: stringCif },
           headers: {
             Authorization: `Bearer ${token}`,
             apiKey: (process.env.REACT_APP_API_KEY as string) || '',
           },
       }
      );

      return { source: 'prompt', isBilled: true, data: promptRes.data.data };

    } catch (error) {
      console.error(`Error CIF ${stringCif}:`, error);
      throw error;
    }
  }
}

export const chatService = new ChatService();