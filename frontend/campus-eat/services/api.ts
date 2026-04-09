// API service for Campus-Eats backend
const API_BASE_URL = 'http://localhost:8000'; // Adjust if needed

interface ApiResponse<T> {
  data?: T;
  error?: string;
}

interface GuestStartResponse {
  access_token: string;
  user: {
    id: string;
    // Add other user fields
  };
}

interface PhoneStartResponse {
  token: string;
  // Add other fields if needed
}

interface TokenResponse {
  access_token: string;
  user: {
    id: string;
    phone?: string;
    // Add other user fields
  };
}

interface RefreshResponse {
  access_token: string;
}

class ApiService {
  private baseUrl: string;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        headers: {
          'Content-Type': 'application/json',
          ...options.headers,
        },
        ...options,
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      return { data };
    } catch (error) {
      return { error: (error as Error).message };
    }
  }

  // Auth endpoints
  async startGuestSession(request: { device_id: string }): Promise<ApiResponse<GuestStartResponse>> {
    return this.request('/v1/auth/guest/start', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async startPhoneAuth(request: { phone: string }): Promise<ApiResponse<PhoneStartResponse>> {
    return this.request('/v1/auth/phone/start', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async verifyPhoneOtp(request: { phone: string; token: string; otp: string }): Promise<ApiResponse<TokenResponse>> {
    return this.request('/v1/auth/phone/verify', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async resendPhoneOtp(request: { phone: string }) {
    return this.request('/v1/auth/phone/resend', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async refreshSession(request: { refresh_token: string }): Promise<ApiResponse<RefreshResponse>> {
    return this.request('/v1/auth/refresh', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async logout(request: { refresh_token: string }) {
    return this.request('/v1/auth/logout', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  async logoutAll() {
    return this.request('/v1/auth/logout-all', {
      method: 'POST',
    });
  }

  async getMe() {
    return this.request('/v1/auth/me');
  }

  // User endpoints (placeholder for now)
  // Add user-related endpoints here when implemented
}

export const apiService = new ApiService(API_BASE_URL);