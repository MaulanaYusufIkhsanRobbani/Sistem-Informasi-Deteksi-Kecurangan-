export const API_BASE_URL = process.env.REACT_APP_API_URL;
const API_GRAPH_URL = process.env.REACT_APP_API_GRAPH_URL;

// Helper function to get JWT auth token
const getAuthToken = (): string | null => {
  return sessionStorage.getItem("auth_token");
};


const createHeaders = (additionalHeaders?: Record<string, string>) => {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    apiKey: process.env.REACT_APP_API_KEY as string,
    ...additionalHeaders,
  };

  const token = getAuthToken();

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  return headers;
};

// Helper to parse API error response
const parseApiError = async (
  response: Response,
  extraFallbackKeys: string[] = [],
): Promise<string> => {
  const errorText = await response.text();
  let errorMessage = `HTTP ${response.status}: ${response.statusText}`;

  if (
    errorText.trim().startsWith("<") ||
    errorText.includes("<html>") ||
    errorText.includes("Proxy error")
  ) {
    errorMessage = `Connection Error: Unable to reach the server. Please check if the backend service is running.`;
  } else {
    try {
      const errorData = JSON.parse(errorText);
      const fallbacks = [
        errorData.detail,
        errorData.message,
        ...extraFallbackKeys.map((key) => errorData[key]),
      ];
      errorMessage = fallbacks.find((msg) => !!msg) || errorMessage;
    } catch {
      if (errorText) {
        errorMessage = errorText;
      }
    }
  }

  return errorMessage;
};

// Helper function to handle API responses and authentication errors
const handleResponse = async (response: Response) => {
  if (response.status === 401) {
    console.warn("Authentication failed (401) - clearing auth data");
    globalThis.dispatchEvent(new Event("auth-expired"));

    sessionStorage.removeItem("auth_user");
    sessionStorage.removeItem("auth_token");
    sessionStorage.removeItem("auth_method");
    sessionStorage.removeItem("sso_refresh_token");

    throw new Error("Autentikasi telah kedaluwarsa. Silakan masuk kembali.");
  }

  if (!response.ok) {
    const errorMessage = await parseApiError(response);
    throw new Error(errorMessage);
  }

  return response.json();
};

const appendQueryParams = (
  params: URLSearchParams,
  entries: [string, string | number | boolean | undefined][],
) => {
  for (const [key, value] of entries) {
    if (value !== undefined && value !== null && value !== "") {
      params.append(key, String(value));
    }
  }
};


const buildApiUrl = (
  basePath: string,
  entries: [string, string | number | boolean | undefined][],
): string => {
  const queryParams = new URLSearchParams();
  appendQueryParams(queryParams, entries);
  const queryString = queryParams.toString();
  return queryString ? `${basePath}?${queryString}` : basePath;
};

// Helper to append query parameters with a key mapping
const appendQueryParamsWithMapping = (
  params: URLSearchParams,
  rawParams: Record<string, any> | undefined,
  mappings: Record<string, string>,
) => {
  for (const [key, value] of Object.entries(rawParams || {})) {
    if (value !== undefined) {
      const queryKey = mappings[key];
      if (queryKey) {
        params.append(
          queryKey,
          typeof value === "number" ? value.toString() : value,
        );
      }
    }
  }
};


const fetchApi = async (url: string, init?: RequestInit) => {
  const response = await fetch(url, {
    ...init,
    headers: createHeaders(init?.headers as Record<string, string>),
  });
  return handleResponse(response);
};

// Factory for analytics endpoints to avoid duplicating the same structure
const createAnalyticsGroup = (basePath: string) => ({

  getGeographicAnalysis: async (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    sub_branch?: string,
    sub_branch_cd?: string,
  ) => {
    const url = buildApiUrl(`${basePath}/geographic-analysis`, [
      ["start_date", startDate?.toISOString()],
      ["end_date", endDate?.toISOString()],
      ["kanwil", kanwil],
      ["area", area],
      ["outlet", outlet],
      ["sub_branch", sub_branch],
      ["sub_branch_cd", sub_branch_cd],
    ]);
    const response = await api.get(url);
    return response;
  },

  getTrendAnalysis: async (
    dateRange?: { startDate?: Date; endDate?: Date },
    location?: { kanwil?: string; area?: string; outlet?: string; sub_branch?: string; sub_branch_cd?: string },
    groupBy: "day" | "week" | "month" = "day",
  ) => {
    const url = buildApiUrl(`${basePath}/trend-analysis`, [
      ["start_date", dateRange?.startDate?.toISOString()],
      ["end_date", dateRange?.endDate?.toISOString()],
      ["kanwil", location?.kanwil],
      ["area", location?.area],
      ["outlet", location?.outlet],
      ["sub_branch", location?.sub_branch],
      ["sub_branch_cd", location?.sub_branch_cd],
      ["group_by", groupBy],
    ]);
    const response = await api.get(url);
    return response;
  },

  getRiskAssessment: async (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    sub_branch?: string,
    sub_branch_cd?: string,
  ) => {
    const url = buildApiUrl(`${basePath}/risk-assessment`, [
      ["start_date", startDate?.toISOString()],
      ["end_date", endDate?.toISOString()],
      ["kanwil", kanwil],
      ["area", area],
      ["outlet", outlet],
      ["sub_branch", sub_branch],
      ["sub_branch_cd", sub_branch_cd],
    ]);
    const response = await api.get(url);
    return response;
  },
});

// Factory for case ID endpoints
const createCaseIdGroup = (basePath: string) => ({
  getList: async (params?: Record<string, any>) => {
    if (!params) {
      const response = await api.get(basePath);
      return response;
    }

    const queryParams = new URLSearchParams();
    appendQueryParamsWithMapping(queryParams, params, basePath.includes("employees") ? EMPLOYEE_CASEID_PARAM_MAPPINGS : CUSTOMER_CASEID_PARAM_MAPPINGS);

    const queryString = queryParams.toString();
    const url = queryString ? `${basePath}?${queryString}` : basePath;
    const response = await api.get(url);
    return response;
  },

  updateStatus: async (
    case_id: string,
    status: string,
    keterangan?: string,
    assignee?: string,
    userRole?: string,
    userNik?: string,
    logId?: string,
  ) => {
    const queryParams = new URLSearchParams();
    if (userRole) queryParams.append("user_role", userRole);
    if (userNik) queryParams.append("user_nik", userNik);
    if (logId) queryParams.append("log_id", logId);
    const queryString = queryParams.toString();
    const baseUrl = `${basePath}/${encodeURIComponent(case_id)}/status`;
    const url = queryString ? `${baseUrl}?${queryString}` : baseUrl;
    const payload = {
      assignee,
      status,
      keterangan,
      user_role: userRole ?? "",
      user_nik: userNik ?? "",
      log_id: logId,
    };
    const response = await api.patch(url, payload);
    const log_id = response?.log_id || response?.data?.log_id;
    return { ...response, log_id };
  },

  getHistory: async (case_id: string) => {
    const baseUrl = `${basePath}/${encodeURIComponent(case_id)}/log`;
    const response = await api.get(baseUrl);
    return response.data || response;
  },
});

const EMPLOYEE_CASEID_PARAM_MAPPINGS: Record<string, string> = {
  page: "page",
  page_size: "page_size",
  case_id: "case_id",
  nik_pendek: "nik_pendek",
  cif: "cif",
  detection_date: "detection_date",
  region_nm: "region_nm",
  area_nm: "area_nm",
  branch_nm: "branch_nm",
  sub_branch_nm: "sub_branch_nm",
  outlet: "outlet",
  symptoms: "symptoms",
  tingkat_risiko: "tingkat_risiko",
  status: "status",
  keterangan: "keterangan",
  alert_source: "alert_source",
  start_date: "start_date",
  end_date: "end_date",
};

const CUSTOMER_CASEID_PARAM_MAPPINGS: Record<string, string> = {
  page: "page",
  page_size: "page_size",
  case_id: "case_id",
  cif: "cif",
  detection_date: "detection_date",
  region: "region",
  area: "area",
  branch: "branch",
  sub_branch: "sub_branch",
  outlet: "outlet",
  symptoms: "symptoms",
  tingkat_risiko: "tingkat_risiko",
  status: "status",
  keterangan: "keterangan",
  start_date: "start_date",
  end_date: "end_date",
};

const api = {
  get: (url: string) => {
    const fullUrl = `${API_BASE_URL}${url}`;
    return fetch(fullUrl, {
      headers: createHeaders(),
    }).then(handleResponse);
  },

  post: (url: string, data: any) =>
    fetch(`${API_BASE_URL}${url}`, {
      method: "POST",
      headers: createHeaders(),
      body: JSON.stringify(data),
    }).then(handleResponse),

  patch: (url: string, data: any) =>
    fetch(`${API_BASE_URL}${url}`, {
      method: "PATCH",
      headers: createHeaders(),
      body: JSON.stringify(data),
    }).then(handleResponse),

  put: (url: string, data: any) =>
    fetch(`${API_BASE_URL}${url}`, {
      method: "PUT",
      headers: createHeaders(),
      body: JSON.stringify(data),
    }).then(handleResponse),

  delete: (url: string) =>
    fetch(`${API_BASE_URL}${url}`, {
      method: "DELETE",
      headers: createHeaders(),
    }).then(handleResponse),
};

export const customerAPI = {
  login: async (username: string, password: string) => {
    const credentials = `${username}:${password}`;
    const basicAuthHeader = `Basic ${btoa(credentials)}`;

    try {
      const response = await fetch(`${API_BASE_URL}/api/customers/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: basicAuthHeader,
          apiKey: process.env.REACT_APP_API_KEY as string,
        },
        body: JSON.stringify({ username, password }),
      });

      if (!response.ok) {
        const errorMessage = await parseApiError(response, ["responseDesc"]);
        throw new Error(errorMessage);
      }

      const result = await response.json();
      return result.data || result;
    } catch (error) {
      console.error("Login error:", error);
      throw error;
    }
  },

  ...createAnalyticsGroup("/api/customers/analytics"),

  getSymptomDistribution: async (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    sub_branch?: string,
    sub_branch_cd?: string,
  ) => {
    const url = buildApiUrl("/api/customers/analytics/symptom-distribution", [
      ["start_date", startDate?.toISOString()],
      ["end_date", endDate?.toISOString()],
      ["kanwil", kanwil],
      ["area", area],
      ["outlet", outlet],
      ["sub_branch", sub_branch],
      ["sub_branch_cd", sub_branch_cd],
    ]);
    const response = await api.get(url);
    return response;
  },

  getDistinctCounts: async (params?: {
    startDate?: string;
    endDate?: string;
    symptoms?: string;
    branch_code?: string;
    area?: string;
    region?: string;
    branch?: string;
    sub_branch?: string;
    outlet?: string;
    search_term?: string;
    tingkat_risiko?: string;
    alert_source?: string;
    jumlah_symptoms?: string;
    cif?: string;
  }) => {
    const url = buildApiUrl("/api/customers/analytics/distinct-counts", [
      ["start_date", params?.startDate],
      ["end_date", params?.endDate],
      ["search_term", params?.search_term],
      ["region", params?.region],
      ["area", params?.area],
      ["branch", params?.branch],
      ["sub_branch", params?.sub_branch],
      ["outlet", params?.outlet],
      ["branch_code", params?.branch_code],
      ["symptoms", params?.symptoms],
      ["tingkat_risiko", params?.tingkat_risiko],
      ["alert_source", params?.alert_source],
      ["jumlah_symptoms", params?.jumlah_symptoms],
      ["cif", params?.cif],
    ]);
    const response = await api.get(url);
    return response;
  },

  getCustomers: async (params?: {
    page?: number;
    page_size?: number;
    search_term?: string;
    region?: string;
    area?: string;
    branch?: string;
    sub_branch?: string;
    outlet?: string;
    branch_code?: string;
    symptoms?: string;
    tingkat_risiko?: string;
    alert_source?: string;
    start_date?: string;
    end_date?: string;
    cif?: string;
  }) => {
    if (!params) {
      const response = await api.get("/api/customers/");
      return response;
    }

    const url = buildApiUrl("/api/customers/", [
      ["page", params.page?.toString()],
      ["page_size", params.page_size?.toString()],
      ["search_term", params.search_term],
      ["region", params.region],
      ["area", params.area],
      ["branch", params.branch],
      ["sub_branch", params.sub_branch],
      ["outlet", params.outlet],
      ["branch_code", params.branch_code],
      ["symptoms", params.symptoms],
      ["tingkat_risiko", params.tingkat_risiko],
      ["alert_source", params.alert_source],
      ["start_date", params.start_date],
      ["end_date", params.end_date],
      ["cif", params.cif],
    ]);
    const response = await api.get(url);
    return response;
  },

  getCustomersCaseId: createCaseIdGroup("/api/customers/caseid").getList,

  updateCaseId: createCaseIdGroup("/api/customers/caseid").updateStatus,

  getCaseHistory: createCaseIdGroup("/api/customers/caseid").getHistory,

  getCustomerDetail: async (cif: string) => {
    const url = `/api/customers/${cif}`;
    const response = await api.get(url);
    return response.data || response;
  },

  getCustomerDetailKredit : async (cif: string) => {
    const url = `/api/customers/${cif}/kredit`;
    const response = await api.get(url);
    return response;
  },

  getCustomerDetailTE : async (cif: string) => {
    const url = `/api/customers/${cif}/tabungan-emas`;
    const response = await api.get(url);
    return response;
  },

  getCustomerDetailNT : async (cif: string) => {
    const url = `/api/customers/${cif}/transaksi-non-tunai`;
    const response = await api.get(url);
    return response;
  },


  getCustomerEvidenceGraph: async (cif: string) => {
    const url = `${API_GRAPH_URL}/get_network_graph?cif_suspect=${encodeURIComponent(cif)}`;
    return fetchApi(url, { method: "GET" });
  },

  getCommunityEvidenceGraph: async (cif: string) => {
    const url = `${API_BASE_URL}/api/customers/ml_community_detection/${cif}`;
    return fetchApi(url, { method: "GET" });
  },

  getExplainer: async (cif: string) => {
    const url = `${API_BASE_URL}/api/customers/ml_explainer/${cif}`;
    return fetchApi(url, { method: "GET" });
  },

  getSymptomList: async () => {
    const response = await api.get("/api/customers/symptoms");
    return response;
  },

  getBusinessFilters: async (nik: string) => {
    const response = await api.get(`/api/customers/business-filters?${nik}`);
    return response.data || response;
  },

  getUsersAll: async () => {
    const response = await api.get("/api/user-management/users");
    return response.data || response;
  },

  getUsersByNik: async (nik: string) => {
    const response = await api.get(`/api/user-management/role/${nik}`);
    return response.data || response;
  },

  createUser: async (userData: {
    nik: string;
    nama: string;
    role_code: string;
    description: string;
    unit_kerja: string | null;
  }) => {
    const response = await api.post("/api/user-management/user", userData);
    return response.data || response;
  },

  updateUser: async (
    nik: string,
    userData: {
      nama: string;
      role_code: string;
      description: string;
      unit_kerja: string | null;
    },
  ) => {
    const response = await api.put(
      `/api/user-management/user/${nik}`,
      userData,
    );
    return response.data || response;
  },

  deleteUser: async (nik: string) => {
    const response = await api.delete(`/api/user-management/user/${nik}`);
    return response.data || response;
  },

  uploadDocument: async (file: File, caseId: string) => {
    const formData = new FormData();

    const logId = Date.now().toString();

    const extension = file.name.split(".").pop();

    const renamedFile = new File([file], `${logId}_${caseId}.${extension}`, {
      type: file.type,
    });

    formData.append("file", renamedFile);

    const token = getAuthToken();
    const response = await fetch(`${API_BASE_URL}/api/documents/upload`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        apiKey: process.env.REACT_APP_API_KEY as string,
      },
      body: formData,
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err?.detail || "Gagal mengunggah dokumen");
    }

    const data = await response.json();

    return {
      ...data,
      logId,
    };
  },

  getDocumentUrl: async (case_id: string, logId?: string) => {
    const token = sessionStorage.getItem("auth_token");
    const filename = `${logId}_${case_id}.pdf`;
    const response = await fetch(
      `${API_BASE_URL}/api/documents/${encodeURIComponent(filename)}/download`,
      {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
          apiKey: process.env.REACT_APP_API_KEY as string,
        },
      },
    );

    if (!response.ok) {
      throw new Error("Gagal membuka dokumen");
    }

    return response.blob();
  },
};

export const employeeAPI = {
  ...createAnalyticsGroup("/api/employees/analytics"),

  getSymptomDistribution: async (
    startDate?: Date,
    endDate?: Date,
    kanwil?: string,
    area?: string,
    outlet?: string,
    sub_branch?: string,
    sub_branch_cd?: string,
  ) => {
    const url = buildApiUrl("/api/employees/analytics/symptoms-distribution", [
      ["start_date", startDate?.toISOString()],
      ["end_date", endDate?.toISOString()],
      ["kanwil", kanwil],
      ["area", area],
      ["outlet", outlet],
      ["sub_branch", sub_branch],
      ["sub_branch_cd", sub_branch_cd],
    ]);
    const response = await api.get(url);
    return response;
  },

  getEmployeesCaseId: createCaseIdGroup("/api/employees/caseid").getList,

  updateEmployeesCaseId: createCaseIdGroup("/api/employees/caseid").updateStatus,

  getEmployeesCaseHistory: createCaseIdGroup("/api/employees/caseid").getHistory,

  getEmployeeDetail: async (nik_pendek: string) => {
    const url = `/api/employees/details/${nik_pendek}`;
    const response = await api.get(url);
    return response.data || response;
  },
  getEmployeeSymptomList: async () => {
    const response = await api.get("/api/employees/symptoms");
    return response;
  },

  getEmployeeData: async (params?: {
    page?: number;
    page_size?: number;
    start_date?: string;
    end_date?: string;
    symptoms?: string;
    branch_code?: string;
    area?: string;
    region?: string;
    branch?: string;
    sub_branch?: string;
    outlet?: string;
    tingkat_risiko?: string;
    alert_source?: string;
    nik_pendek?: string;
  }) => {
    const url = buildApiUrl("/api/employees/", [
      ["page", params?.page?.toString()],
      ["page_size", params?.page_size?.toString()],
      ["start_date", params?.start_date],
      ["end_date", params?.end_date],
      ["symptoms", params?.symptoms],
      ["branch_code", params?.branch_code],
      ["area", params?.area],
      ["region", params?.region],
      ["branch", params?.branch],
      ["sub_branch", params?.sub_branch],
      ["outlet", params?.outlet],
      ["tingkat_risiko", params?.tingkat_risiko],
      ["alert_source", params?.alert_source],
      ["nik_pendek", params?.nik_pendek],
    ]);
    const response = await api.get(url);
    return response;
  },

  getCreditDataEmployee: async (
    nikPendek: string,
    startDate?: Date,
    endDate?: Date,
  ) => {
    const query = new URLSearchParams();
    if (startDate) query.append("start_date", startDate.toISOString());
    if (endDate) query.append("end_date", endDate.toISOString());

    const params = query.toString() ? `?${query.toString()}` : "";
    const response = await api.get(
      `/api/employees/credit-data/${nikPendek}${params}`,
    );

    return response.data || response;
  },

  getCreditDataNasabahEmployee: async (
    cif: string,
    startDate?: Date,
    endDate?: Date,
  ) => {
    const query = new URLSearchParams();
    if (startDate) query.append("start_date", startDate.toISOString());
    if (endDate) query.append("end_date", endDate.toISOString());

    const params = query.toString() ? `?${query.toString()}` : "";
    const response = await api.get(
      `/api/employees/credit-data-nasabah/${cif}${params}`,
    );

    return response.data || response;
  },

  getUpKontrak: async (
    nik: string,
    groupBy?: "harian" | "mingguan" | "bulanan",
  ) => {
    const queryParams = new URLSearchParams();
    if (groupBy) queryParams.append("group_by", groupBy);

    const queryString = queryParams.toString();
    const url = queryString
      ? `/api/employees/up_kontrak/${nik}?${queryString}`
      : `/api/employees/up_kontrak/${nik}`;
    const response = await api.get(url);
    return response.data || response;
  },

  getBj: async (groupBy?: "harian" | "mingguan" | "bulanan") => {
    const queryParams = new URLSearchParams();
    if (groupBy) queryParams.append("group_by", groupBy);

    const queryString = queryParams.toString();
    const url = queryString
      ? `/api/employees/bj/ERA00500?${queryString}`
      : `/api/employees/bj/ERA00500`;
    const response = await api.get(url);
    return response.data || response;
  },

  getExplainerEmployees: async (nik_pendek: string) => {
    const url = `${API_BASE_URL}/api/employees/ml_explainer/${nik_pendek}`;
    return fetchApi(url, { method: "GET" });
  },
};
