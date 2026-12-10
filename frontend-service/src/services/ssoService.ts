export interface SSOConfig {
  clientId: string; // Required: SSO Client ID
  clientSecret: string; // Required: SSO Client Secret
  redirectUri: string; // Required: SSO Redirect URI
  ssoApiUrl: string; // Required: SSO API URL
  credentialsUrl: string; // Required: SSO Credentials URL
  logoutUrl?: string; // Optional: SSO Logout URL
  defaultPassword: string; // Required: Backend password for login
  defaultUsername: string; // Required: Backend username for login
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  refresh_token: string;
  scope?: string;
}

export interface UserCredentials {
  user_name?: string;
  username?: string;
  nama_lengkap?: string;
  nama?: string;
  name?: string;
  nik?: string;
  kode_jabatan?: string;
  nama_jabatan?: string;
  path_foto?: string;
  email?: string;
  password?: string; // For backend login compatibility
  role_code?: string; // Add role_code field

  // SSO token response fields
  token_mode?: string;
  jenis_kantor?: string;
  kode_jabatan_colo?: string | null;
  nama_grade?: string;
  nama_unit_org?: string;
  authorities?: string[];
  client_id?: string;
  kode_unit_org?: string;
  aud?: string[];
  kode_unit_kerja_colo?: string | null;
  nama_unit_kerja?: string;
  scope?: string[];
  kode_unit_kerja?: string;
  flag_status?: string;
  kode_grade?: string;
  exp?: number;
  jti?: string;

  // Additional fields for SSO tracking
  sso_original_user_name?: string;
  sso_user_id?: string;
}

class SSOService {
  private readonly config: SSOConfig;

  constructor() {
    // Validate required environment variables (with fallbacks)
    const hasClientId = process.env.REACT_APP_SSO_CLIENT_ID || process.env.SSO_CLIENT_ID;
    const hasClientSecret = process.env.REACT_APP_SSO_CLIENT_SECRET || process.env.SSO_CLIENT_SECRET;
    const hasApiUrl = process.env.REACT_APP_SSO_API_URL || process.env.SSO_API_URL;
    const hasCredentialsUrl = process.env.REACT_APP_SSO_CREDENTIAL_URL || process.env.SSO_CREDENTIAL_URL;

    const missingVars = [];
    if (!hasClientId) missingVars.push('SSO_CLIENT_ID (or REACT_APP_SSO_CLIENT_ID)');
    if (!hasClientSecret) missingVars.push('SSO_CLIENT_SECRET (or REACT_APP_SSO_CLIENT_SECRET)');
    if (!hasApiUrl) missingVars.push('SSO_API_URL (or REACT_APP_SSO_API_URL)');
    if (!hasCredentialsUrl) missingVars.push('SSO_CREDENTIAL_URL (or REACT_APP_SSO_CREDENTIAL_URL)');

    if (missingVars.length > 0) {
      console.error('Missing required environment variables:', missingVars);
      console.error('Please set these variables in your .env file or environment.');
      throw new Error(`Missing required environment variables: ${missingVars.join(', ')}`);
    }

    this.config = {
      clientId: process.env.REACT_APP_SSO_CLIENT_ID || process.env.SSO_CLIENT_ID || '',
      clientSecret: process.env.REACT_APP_SSO_CLIENT_SECRET || process.env.SSO_CLIENT_SECRET || '',
      redirectUri: process.env.REACT_APP_SSO_REDIRECT_URL || globalThis.location.origin,
      ssoApiUrl: process.env.REACT_APP_SSO_API_URL || process.env.SSO_API_URL || '',
      credentialsUrl: process.env.REACT_APP_SSO_CREDENTIAL_URL || process.env.SSO_CREDENTIAL_URL || '',
      logoutUrl: process.env.REACT_APP_SSO_LOGOUT_URL || process.env.SSO_API_URL_LOGOUT,
      defaultPassword: process.env.REACT_APP_BACKEND_PASSWORD || process.env.BACKEND_PASSWORD || '1234567891',
      defaultUsername: process.env.REACT_APP_BACKEND_USERNAME || process.env.BACKEND_USERNAME || 'data-user'
    };
  }

  /**
   * Generate SSO authorization URL
   */
  getAuthorizationUrl(state: string = 'xyz'): string {
    const params = new URLSearchParams({
      response_type: 'code',
      client_id: this.config.clientId,
      redirect_uri: this.config.redirectUri,
      scope: 'READ',
      state: state
    });

    return `${this.config.ssoApiUrl}/oauth/authorize?${params.toString()}`;
  }

  /**
   * Exchange authorization code for access token
   */
  async exchangeCodeForToken(authorizationCode: string): Promise<TokenResponse> {
    const data = new URLSearchParams({
      grant_type: 'authorization_code',
      code: authorizationCode,
      client_id: this.config.clientId,
      client_secret: this.config.clientSecret,
      redirect_uri: this.config.redirectUri
    });

    const response = await fetch(`${this.config.ssoApiUrl}/oauth/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: data
    });

    if (!response.ok) {
      throw new Error('Failed to exchange authorization code for token');
    }

    return await response.json();
  }

  /**
   * Get user credentials using access token
   */

  async getUserCredentials(accessToken: string): Promise<UserCredentials> {
    const credentialsData = new URLSearchParams();
    credentialsData.append('token', accessToken);

    const authString = `${this.config.clientId}:${this.config.clientSecret}`;

    const response = await fetch(this.config.credentialsUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Authorization': `Basic ${btoa(authString)}`,
         'apiKey': process.env.REACT_APP_API_KEY as string,
      },
      body: credentialsData
    });

    

    if (!response.ok) {
      throw new Error('Failed to get user credentials');
    }

    return await response.json();
  }

  /**
   * Validate access token
   */
  async validateToken(accessToken: string): Promise<boolean> {
    try {
      const credentialsData = new URLSearchParams();
      credentialsData.append('token', accessToken);

      const authString = `${this.config.clientId}:${this.config.clientSecret}`;

      const response = await fetch(this.config.credentialsUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'Authorization': `Basic ${btoa(authString)}`,
           'apiKey': process.env.REACT_APP_API_KEY as string,
        },
        body: credentialsData
      });

      return response.ok;
    } catch (error) {
      console.error('Error validating token:', error);
      return false;
    }
  }

  /**
   * Refresh access token using refresh token
   */
  async refreshToken(refreshToken: string): Promise<TokenResponse> {
    const refreshData = new URLSearchParams({
      grant_type: 'refresh_token',
      refresh_token: refreshToken,
      client_id: this.config.clientId,
      client_secret: this.config.clientSecret
    });

    const response = await fetch(`${this.config.ssoApiUrl}/oauth/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
         'apiKey': process.env.REACT_APP_API_KEY as string,
      },
      body: refreshData
    });

    if (!response.ok) {
      throw new Error('Failed to refresh token');
    }

    return await response.json();
  }

  /**
   * Get SSO logout URL
   */
  getLogoutUrl(): string | undefined {
    return this.config.logoutUrl;
  }

  /**
   * Initiate SSO login flow
   */
  initiateLogin(): void {
    const authUrl = this.getAuthorizationUrl();
    globalThis.location.href = authUrl;
  }

  /**
   * Complete SSO login flow
   */
  async completeLogin(authorizationCode: string): Promise<{ userCredentials: UserCredentials; tokenResponse: TokenResponse }> {
    // Exchange code for token
    const tokenResponse = await this.exchangeCodeForToken(authorizationCode);

    // Get user credentials
    const userCredentials = await this.getUserCredentials(tokenResponse.access_token);

    // Store original SSO user_name for NIK and other purposes
    const originalUserName = userCredentials.user_name ?? userCredentials.username;

    // Override with fixed credentials for backend login compatibility
    userCredentials.password = this.config.defaultPassword;
    userCredentials.user_name = this.config.defaultUsername; // Use fixed username for backend
    userCredentials.username = this.config.defaultUsername; // Use fixed username for backend

    // Extract NIK from SSO response
    // If NIK is directly available, use it; otherwise use user_name as NIK
    // Based on the SSO response structure, NIK might be in user_name or a separate field
    userCredentials.nik = userCredentials.nik ?? originalUserName;

    // Also store the original SSO user info for reference
    userCredentials.sso_original_user_name = originalUserName;
    userCredentials.sso_user_id = originalUserName;

    // Add other SSO fields that might be useful
    // Note: Most fields are already captured in the getUserCredentials response

    return {
      userCredentials,
      tokenResponse
    };
  }
}

// Export singleton instance
export const ssoService = new SSOService();
export default ssoService;
