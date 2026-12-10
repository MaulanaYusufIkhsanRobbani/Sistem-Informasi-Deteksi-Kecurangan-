import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef,
  useMemo,
  ReactNode,
} from "react";
import { ssoService } from "../services/ssoService";
import { customerAPI } from "../services/api";
export type AuthMethod = "jwt" | "basic" | "sso";

interface User {
  id: string;
  email: string;
  name: string;
  username: string;
  picture?: string;
  nik?: string;
  kodeJabatan?: string;
  namaJabatan?: string;
  namaLengkap?: string;
  pathFoto?: string;
  role_code?: string;
  // Additional SSO fields
  sso_user_id?: string;
  sso_original_user_name?: string;
  nama_unit_org?: string;
  nama_unit_kerja?: string;
  kode_unit_org?: string;
  kode_unit_kerja?: string;
  nama_grade?: string;
  kode_grade?: string;
  jenis_kantor?: string;
  flag_status?: string;
  token_mode?: string;
  client_id?: string;
  authorities?: string[];
  scope?: string[];
  aud?: string[];
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  loginWithSSO: () => void;
  handleSSOCallback: (authorizationCode: string) => Promise<void>;
  logout: () => void;
  clearAuth: () => void;
  isSSOLogin: boolean;
  userRole: string | null;
  showTimeoutAlert: boolean;
  setShowTimeoutAlert: (value: boolean) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSSOLogin, setIsSSOLogin] = useState(false);
  const [userRole, setUserRole] = useState<string | null>(null);
  const [showTimeoutAlert, setShowTimeoutAlert] = useState(false);
  const sessionTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const alertTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const clearAuthData = () => {
    sessionStorage.removeItem("auth_user");
    sessionStorage.removeItem("auth_token");
    sessionStorage.removeItem("auth_method");
    sessionStorage.removeItem("sso_refresh_token");
    sessionStorage.removeItem("sso_access_token");
    setUser(null);
    setUserRole(null);
    setShowTimeoutAlert(false);
  };

  const startSessionTimeout = () => {
    if (sessionTimeoutRef.current) {
      clearTimeout(sessionTimeoutRef.current);
    }
    if (alertTimeoutRef.current) {
      clearTimeout(alertTimeoutRef.current);
    }
    setShowTimeoutAlert(false);

    const storedMethod = sessionStorage.getItem("auth_method");
    if (storedMethod === "sso") {
      alertTimeoutRef.current = setTimeout(
        () => {
          setShowTimeoutAlert(true);
          setTimeout(() => {
            clearAuthData();
            setIsSSOLogin(false);
            const ssoLogoutUrl = ssoService.getLogoutUrl();
            if (ssoLogoutUrl) {
              globalThis.location.href = ssoLogoutUrl;
            }
          }, 10 * 1000);
        },
        60 * 60 * 1000,
      );
    }
  };

  const clearSessionTimeout = () => {
    if (sessionTimeoutRef.current) {
      clearTimeout(sessionTimeoutRef.current);
      sessionTimeoutRef.current = null;
    }
    if (alertTimeoutRef.current) {
      clearTimeout(alertTimeoutRef.current);
      alertTimeoutRef.current = null;
    }
    setShowTimeoutAlert(false);
  };

  const validateSSOToken = async (userData: User) => {
    const ssoAccessToken = sessionStorage.getItem("sso_access_token");
    const isValid = ssoAccessToken
      ? await ssoService.validateToken(ssoAccessToken)
      : false;

    if (isValid) {
      setUser(userData);
      setUserRole(userData.role_code ?? null);
      startSessionTimeout();
    } else {
      const refreshToken = sessionStorage.getItem("sso_refresh_token");
      if (refreshToken) {
        await refreshSSOToken();
      } else {
        clearAuthData();
      }
    }
  };

  const refreshSSOToken = async () => {
    try {
      const refreshToken = sessionStorage.getItem("sso_refresh_token");
      if (!refreshToken) {
        throw new Error("No refresh token available");
      }

      // Use SSO service to refresh token
      const refreshResult = await ssoService.refreshToken(refreshToken);

      // Update stored tokens
      sessionStorage.setItem("auth_token", refreshResult.access_token);
      sessionStorage.setItem("sso_access_token", refreshResult.access_token);
      sessionStorage.setItem("sso_refresh_token", refreshResult.refresh_token);

      // Validate the new token and set user
      const storedUser = sessionStorage.getItem("auth_user");
      if (storedUser) {
        const userData = JSON.parse(storedUser);
        setUser(userData);
        setUserRole(userData.role_code || null);
        startSessionTimeout();
      }
    } catch (error) {
      console.error("Error refreshing SSO token:", error);
      clearAuthData();
    }
  };

  const validateJWTToken = async (userData: User, storedToken: string) => {
    const apiUrl = process.env.REACT_APP_API_URL;
    const response = await fetch(`${apiUrl}/api/customers/auth/me`, {
      headers: {
        Authorization: `Bearer ${storedToken}`,
        "Content-Type": "application/json",
        apiKey: process.env.REACT_APP_API_KEY as string,
      },
    });

    if (response.ok) {
      setUser(userData);
      setUserRole(userData.role_code ?? null);
      startSessionTimeout();
    } else {
      console.warn("Stored token is invalid, clearing auth data");
      clearAuthData();
    }
  };

  useEffect(() => {
    const validateToken = async () => {
      const storedUser = sessionStorage.getItem("auth_user");
      const storedToken = sessionStorage.getItem("auth_token");
      const storedMethod = sessionStorage.getItem("auth_method");

      if (storedUser && storedToken) {
        try {
          const userData = JSON.parse(storedUser);

          if (storedMethod === "sso") {
            await validateSSOToken(userData);
          } else {
            await validateJWTToken(userData, storedToken);
          }
        } catch (error) {
          console.error("Error validating token:", error);
          clearAuthData();
        }
      }

      setIsLoading(false);
    };

    validateToken();
  }, []);

  // Cleanup timeout on unmount
  useEffect(() => {
    return () => {
      clearSessionTimeout();
    };
  }, []);

  // Note: Authentication redirects are handled by the Login component / router.
  // This keeps navigation logic centralized instead of doing hard redirects here.

  const login = async (username: string, password: string) => {
    try {
      setIsLoading(true);

      const apiUrl = process.env.REACT_APP_API_URL;

      // Step 1: Use Basic Auth to get JWT token from login endpoint
      const credentials = `${username}:${password}`;
      const basicAuthHeader = `Basic ${btoa(credentials)}`;

      const response = await fetch(`${apiUrl}/api/customers/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: basicAuthHeader,
          apiKey: process.env.REACT_APP_API_KEY as string,
        },
        body: JSON.stringify({ username, password }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.responseDesc || errorData.detail || "Authentication failed");
      }

      const result = await response.json();
      const data = result.data || result;

      if (!data.success) {
        throw new Error(result.responseDesc || "Authentication failed");
      }

      const nik = data.user?.nik;

      if (!nik) {
        throw new Error("NIK tidak ditemukan");
      }

      // Step 2: Store JWT token for subsequent API calls
      const userData: User = {
        id: data.user.id,
        email: data.user.email,
        name: data.user.name,
        username: data.user.username,
        nik: data.user.nik,
        kodeJabatan: data.user.kode_jabatan,
        namaJabatan: data.user.nama_jabatan,
        sso_user_id: data.user.sso_user_id,
        sso_original_user_name: data.user.sso_original_user_name,
        nama_unit_org: data.user.nama_unit_org,
        nama_unit_kerja: data.user.nama_unit_kerja,
        kode_unit_org: data.user.kode_unit_org,
        kode_unit_kerja: data.user.kode_unit_kerja,
        nama_grade: data.user.nama_grade,
        kode_grade: data.user.kode_grade,
        jenis_kantor: data.user.jenis_kantor,
        flag_status: data.user.flag_status,
        token_mode: data.user.token_mode,
        client_id: data.user.client_id,
        authorities: data.user.authorities,
        scope: data.user.scope,
        aud: data.user.aud,
      };

      // Store JWT token (no need to store Basic Auth credentials anymore)
      sessionStorage.setItem("auth_user", JSON.stringify(userData));
      sessionStorage.setItem("auth_token", data.token);
      sessionStorage.setItem("auth_method", "jwt");
      setUser(userData);
      startSessionTimeout();

      // Fetch user role after successful login
      try {
        const roleResponse = await customerAPI.getUsersByNik(nik);
        const roleCode = roleResponse?.user?.role_code || null;
        setUserRole(roleCode);
        // Update stored user with role_code
        const updatedUserData = { ...userData, role_code: roleCode };
        sessionStorage.setItem("auth_user", JSON.stringify(updatedUserData));
        setUser(updatedUserData);
      } catch (error) {
        console.error("Error fetching user role:", error);
        setUserRole(null);
      }
    } catch (error) {
      console.error("Login error:", error);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const loginWithSSO = () => {
    try {
      setIsSSOLogin(true);
      ssoService.initiateLogin();
    } catch (error) {
      console.error("SSO login error:", error);
      setIsSSOLogin(false);
      throw error;
    }
  };

  const handleSSOCallback = async (authorizationCode: string) => {
    try {
      setIsLoading(true);
      // Complete SSO login flow using the service
      const { userCredentials, tokenResponse } =
        await ssoService.completeLogin(authorizationCode);

      const username =
        userCredentials.user_name ?? userCredentials.username ?? "";
      const password = userCredentials.password ?? "";

      if (!username || !password) {
        throw new Error("Username or password not found in SSO credentials");
      }

      const apiUrl = process.env.REACT_APP_API_URL;

      // Use Basic Auth to get JWT token from login endpoint
      const credentials = `${username}:${password}`;
      const basicAuthHeader = `Basic ${btoa(credentials)}`;

      // Include SSO user data in the request body
      const requestBody = {
        username,
        password,
        sso_user: {
          user_name: userCredentials.user_name,
          username: userCredentials.username,
          nama: userCredentials.nama,
          nama_lengkap: userCredentials.nama_lengkap,
          email: userCredentials.email,
          nik: userCredentials.nik, // NIK dari user_name SSO
          kode_jabatan: userCredentials.kode_jabatan,
          nama_jabatan: userCredentials.nama_jabatan,
          path_foto: userCredentials.path_foto,
          token_mode: userCredentials.token_mode,
          jenis_kantor: userCredentials.jenis_kantor,
          nama_grade: userCredentials.nama_grade,
          nama_unit_org: userCredentials.nama_unit_org,
          authorities: userCredentials.authorities,
          client_id: userCredentials.client_id,
          kode_unit_org: userCredentials.kode_unit_org,
          aud: userCredentials.aud,
          nama_unit_kerja: userCredentials.nama_unit_kerja,
          scope: userCredentials.scope,
          kode_unit_kerja: userCredentials.kode_unit_kerja,
          flag_status: userCredentials.flag_status,
          kode_grade: userCredentials.kode_grade,
          exp: userCredentials.exp,
          jti: userCredentials.jti,
          // Additional SSO tracking fields
          sso_original_user_name: userCredentials.sso_original_user_name,
          sso_user_id: userCredentials.sso_user_id,
        },
      };

      const response = await fetch(`${apiUrl}/api/customers/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: basicAuthHeader,
          apiKey: process.env.REACT_APP_API_KEY as string,
        },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.responseDesc || errorData.detail || "Backend authentication failed");
      }

      const result = await response.json();
      const data = result.data || result;

      if (!data.success) {
        throw new Error(result.responseDesc || data.error || "Backend authentication failed");
      }

      // Validate NIK registration after successful backend login
      const nik = data.user?.nik || userCredentials.nik;
      if (!nik) {
        throw new Error("NIK not found in user data");
      }

      const validasiNik: any = await fetch(
        `${apiUrl}/api/user-management/role/${userCredentials.nik}`,
        {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
            Authorization: basicAuthHeader,
            apiKey:
              process.env.REACT_APP_API_KEY ||
              "30ba4244-4392-4cfd-8719-46d657083f38",
          },
        },
      );

      const nikData = await validasiNik.json();

      // Extract role_code from validation response
      const roleCode = nikData?.data?.user?.role_code || null;

      if (
        !validasiNik.ok ||
        nikData.responseCode === "4040000000" ||
        nikData.data === null ||
        nikData.success === false
      ) {
        // Bersihkan data auth lokal dulu.
        clearAuthData();
        setIsSSOLogin(false);

        // --- Loop breaker ---
        // Kalau redirect NIK-invalid ini terjadi lagi dalam waktu
        // singkat, itu tanda ada loop (kemungkinan besar sesi di
        // server SSO masih aktif sehingga /login auto-bounce balik
        // ke app kita). Daripada redirect terus-menerus ("refresh
        // terus"), kita deteksi dan hentikan paksa.
        const LOOP_WINDOW_MS = 8000;
        const lastAttemptRaw = sessionStorage.getItem("nik_invalid_redirect_at");
        const now = Date.now();
        const isLooping =
          lastAttemptRaw && now - Number(lastAttemptRaw) < LOOP_WINDOW_MS;

        if (isLooping) {
          // Bersihkan penanda supaya user bisa coba lagi manual nanti.
          sessionStorage.removeItem("nik_invalid_redirect_at");

          alert(
            "NIK Anda belum terdaftar dan sesi SSO tampak masih aktif " +
              "(terdeteksi loop redirect). Silakan hubungi administrator " +
              "atau tutup semua tab SSO lalu coba lagi.",
          );

          // JANGAN redirect lagi. Lempar marker berbeda supaya
          // Login.tsx tahu ini kasus loop, bukan kasus normal.
          throw new Error("SSO_LOOP_DETECTED");
        }

        sessionStorage.setItem("nik_invalid_redirect_at", String(now));

        // alert() bersifat blocking: baris di bawahnya BARU jalan
        // setelah user klik OK.
        alert("NIK Anda belum terdaftar. Silakan hubungi administrator.");

        // PENTING: redirect ke /logout, BUKAN langsung ke /login.
        // Server ini berpola Spring Security OAuth2 (/oauth/authorize,
        // /oauth/token, /oauth/check_token), yang biasanya punya
        // endpoint default "/logout" untuk meng-invalidate session
        // cookie di browser. Kalau kita langsung ke /login sementara
        // session masih aktif, server bisa auto-approve tanpa minta
        // login ulang -> itulah akar penyebab loop sebelumnya.
        //
        // Kalau server ternyata TIDAK auto-redirect ke /login setelah
        // /logout, tambahkan manual di kode/URL bar, atau beri tahu
        // saya endpoint logout yang benar supaya bisa disesuaikan.
        const SSO_LOGOUT_URL = ssoService.getLogoutUrl();
        
        if (!SSO_LOGOUT_URL) {
          throw new Error("SSO logout URL not configured");
        }

        globalThis.location.replace(SSO_LOGOUT_URL);

        // PENTING: tetap throw (jangan cuma return) dengan pesan khusus
        // "SSO_REDIRECT_HANDLED". Ini supaya Login.tsx tahu bahwa
        // redirect SUDAH kita tangani penuh di sini, sehingga dia
        // TIDAK ikut memanggil navigate('/dashboard') atau
        // loginWithSSO() lagi selama proses location.replace() di
        // atas masih berjalan (cross-origin redirect butuh waktu,
        // dan tanpa marker ini Login.tsx akan sempat re-render /
        // re-trigger SSO flow-nya sendiri sebelum browser benar-benar
        // pindah halaman — inilah penyebab "refresh terus" / loop SSO).
        throw new Error("SSO_REDIRECT_HANDLED");
      }

      const userData: User = {
        id:
          data.user?.id ||
          userCredentials.user_name ||
          userCredentials.username ||
          "",
        email: data.user?.email || userCredentials.email || "",
        name:
          data.user?.name ||
          userCredentials.nama ||
          userCredentials.nama_lengkap ||
          userCredentials.name ||
          "",
        username:
          data.user?.username ||
          userCredentials.user_name ||
          userCredentials.username ||
          "",
        nik: data.user?.nik || userCredentials.nik, // NIK dari SSO
        kodeJabatan: data.user?.kode_jabatan || userCredentials.kode_jabatan,
        namaJabatan: data.user?.nama_jabatan || userCredentials.nama_jabatan,
        namaLengkap:
          data.user?.nama_lengkap ||
          userCredentials.nama_lengkap ||
          userCredentials.nama,
        pathFoto: data.user?.path_foto || userCredentials.path_foto,
        picture: data.user?.picture || userCredentials.path_foto,
        role_code: data.user?.role_code || userCredentials.role_code, // Add role_code from backend or SSO response
        // Additional SSO fields from backend response
        sso_user_id: data.user?.sso_user_id || userCredentials.sso_user_id,
        sso_original_user_name:
          data.user?.sso_original_user_name ||
          userCredentials.sso_original_user_name,
        nama_unit_org:
          data.user?.nama_unit_org || userCredentials.nama_unit_org,
        nama_unit_kerja:
          data.user?.nama_unit_kerja || userCredentials.nama_unit_kerja,
        kode_unit_org:
          data.user?.kode_unit_org || userCredentials.kode_unit_org,
        kode_unit_kerja:
          data.user?.kode_unit_kerja || userCredentials.kode_unit_kerja,
        nama_grade: data.user?.nama_grade || userCredentials.nama_grade,
        kode_grade: data.user?.kode_grade || userCredentials.kode_grade,
        jenis_kantor: data.user?.jenis_kantor || userCredentials.jenis_kantor,
        flag_status: data.user?.flag_status || userCredentials.flag_status,
        token_mode: data.user?.token_mode || userCredentials.token_mode,
        client_id: data.user?.client_id || userCredentials.client_id,
        authorities: data.user?.authorities || userCredentials.authorities,
        scope: data.user?.scope || userCredentials.scope,
        aud: data.user?.aud || userCredentials.aud,
      };

      // Store authentication data (JWT from backend, but mark as SSO login)
      sessionStorage.setItem("auth_user", JSON.stringify(userData));
      sessionStorage.setItem("auth_token", data.token); // JWT token from backend for API calls
      sessionStorage.setItem("auth_method", "sso"); // Mark as SSO method
      sessionStorage.setItem("sso_refresh_token", tokenResponse.refresh_token); // Keep SSO refresh token for future use
      sessionStorage.setItem("sso_access_token", tokenResponse.access_token); // Store original SSO access token for validation

      setUser(userData);
      setIsSSOLogin(false);
      startSessionTimeout();

      // Login berhasil: bersihkan penanda loop-breaker NIK-invalid
      // kalau ada, supaya tidak salah terdeteksi sebagai loop di
      // percobaan login berikutnya.
      sessionStorage.removeItem("nik_invalid_redirect_at");

      // Use role_code from validation response (no extra API call)
      setUserRole(roleCode);
      const updatedUserData = { ...userData, role_code: roleCode };
      sessionStorage.setItem("auth_user", JSON.stringify(updatedUserData));
      setUser(updatedUserData);
    } catch (error) {
      console.error("SSO callback error:", error);
      setIsSSOLogin(false);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    // Reset state
    setUser(null);
    setIsLoading(false);
    setIsSSOLogin(false);
    setUserRole(null);
    setShowTimeoutAlert(false);

    // Clear session timeout
    clearSessionTimeout();

    // Hapus semua data dari sessionStorage
    sessionStorage.clear();

    // Buka logout SSO di tab baru
    const ssoLogoutUrl = ssoService.getLogoutUrl();
    if (ssoLogoutUrl) {
      globalThis.open(ssoLogoutUrl, "_blank");
    }

  };

  const clearAuth = () => {
    clearAuthData();
  };

  const value = useMemo<AuthContextType>(
    () => ({
      user,
      isAuthenticated: !!user,
      isLoading,
      login,
      loginWithSSO,
      handleSSOCallback,
      logout,
      clearAuth,
      isSSOLogin,
      userRole,
      showTimeoutAlert,
      setShowTimeoutAlert,
    }),
    [
      user,
      isLoading,
      login,
      loginWithSSO,
      handleSSOCallback,
      logout,
      clearAuth,
      isSSOLogin,
      userRole,
      showTimeoutAlert,
      setShowTimeoutAlert,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
