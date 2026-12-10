export interface SuspiciousCustomer {
  cif: string;
  symptom: string;
  waktu_terdetect: string;
  no_kontrak?: string;
  nilai_up?: number;
  create_date?: string;
  kode_outlet?: string;
  sub_branch_nm?: string;
  branch_nm?: string;
  area_nm?: string;
  region_nm?: string;
  average_osl_per_outlet?: number;
  violation_value?: number;
  no_rekening?: string;
  jenis_transaksi?: string;
  nominal_trx?: number;
  berat_emas?: number;
  total_volume_gram?: number;
}

export interface CreditTransaction {
  cif: string;
  no_kontrak: string;
  nilai_up: number;
  tgl_transaksi: string;
  kode_outlet: string;
  nama_outlet?: string;
  branch_nm?: string;
  area_nm?: string;
  region_nm?: string;
  source_type: 'realtime' | 'historical';
  status_rek?: string;
  tgl_lunas?: string | null;
  symptoms?: string;
}

export interface TETransaction {
  cif: string;
  no_rekening: string;
  tgl_transaksi: string;
  kode_outlet: string;
  jenis_transaksi?: string;
  cif_penerima?: string;
  no_rekening_penerima?: string;
  nominal_trx?: number;
  berat_emas?: number;
  branch_nm?: string;
  area_nm?: string;
  region_nm?: string;
  source_type?: 'realtime' | 'historical';
  symptoms?: string;
}

export interface NonTunaiTransaction {
  cif: string;
  no_kontrak: string;
  no_rek_bank: string;
  up: number;
  tgl_transaksi: string;
  kode_outlet: string;
  branch_nm?: string;
  area_nm?: string;
  region_nm?: string;
  description?: string;
  nominal_trx?: number;
  berat_emas?: number;
  source_type?: 'realtime' | 'historical';
  symptoms?: string;
}

export interface CustomerEvidence {
  customer: SuspiciousCustomer;
  credit_transactions?: CreditTransaction[];
  te_transactions?: TETransaction[];
  non_tunai_transactions?: NonTunaiTransaction[];
  total_credit_amount?: number;
  total_te_amount?: number;
  total_non_tunai_amount?: number;
  transaction_count?: number;
}

export interface CustomerListResponse {
  customers: SuspiciousCustomer[];
  total_count: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CustomerDetailResponse {
  customer: SuspiciousCustomer;
  evidence?: CustomerEvidence;
  statistics?: {
    credit_transaction_count: number;
    te_transaction_count: number;
    non_tunai_transaction_count: number;
    total_credit_amount: number;
    total_te_amount: number;
    total_non_tunai_amount: number;
    average_credit_amount: number;
    average_te_amount: number;
    average_non_tunai_amount: number;
    date_range: {
      start: string;
      end: string;
    };
  };
}

export interface GraphNode {
  id: string;
  label: string;
  type: 'customer' | 'credit_transaction' | 'te_transaction' | 'non_tunai_transaction' | 'outlet';
  properties: Record<string, any>;
}

export interface GraphLink {
  source: string;
  target: string;
  type: string;
  properties?: Record<string, any>;
}

export interface EvidenceGraphData {
  nodes: GraphNode[];
  links: GraphLink[];
  metadata?: {
    customer_cif?: string;
    total_nodes?: number;
    total_links?: number;
    credit_transactions?: number;
    te_transactions?: number;
    non_tunai_transactions?: number;
    date_range?: {
      start: string;
      end: string;
    };
  };
}

export interface FilterParams {
  page?: number;
  page_size?: number;
  start_date?: string;
  end_date?: string;
  symptom?: string;
  branch_code?: string;
  area?: string;
  region?: string;
  search_term?: string;
}

export interface StatisticsResponse {
  total_customers: number;
  customers_by_symptom: Record<string, number>;
  customers_by_branch: Record<string, number>;
  customers_by_area: Record<string, number>;
  customers_by_region: Record<string, number>;
  average_violation_value: number;
  total_violation_value: number;
  date_range: {
    start: string;
    end: string;
  };
}

export interface APIResponse<T = any> {
  responseCode: string;
  responseDesc: string;
  data?: T;
  error?: string | null;
}

export type TransactionListResponse<T = any> = APIResponse<T[]>;

export interface SymptomItem {
  symptom: string;
  count: number;
}

export interface BranchItem {
  kode_outlet: string;
  branch_nm: string;
  area_nm: string;
  region_nm: string;
  count: number;
}

export interface SymptomDistributionItem {
  symptoms: string;
  count: number;
  unique_customers: number;
  avg_value_trx?: number;
  total_value_trx?: number;
  avg_value_nominal?: number;
  total_value_nominal?: number;
  avg_value_gram?: number;
  total_value_gram?: number;
}
