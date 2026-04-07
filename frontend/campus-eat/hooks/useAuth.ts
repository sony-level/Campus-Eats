import { useState, useEffect } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { apiService } from '@/services/api';

interface User {
  id: string;
  phone?: string;
  // Add other user fields as needed
}

interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export function useAuth() {
  const [authState, setAuthState] = useState<AuthState>({
    user: null,
    token: null,
    isLoading: true,
    isAuthenticated: false,
  });

  useEffect(() => {
    loadStoredAuth();
  }, []);

  const loadStoredAuth = async () => {
    try {
      const token = await AsyncStorage.getItem('auth_token');
      const userStr = await AsyncStorage.getItem('user');

      if (token && userStr) {
        const user = JSON.parse(userStr);
        setAuthState({
          user,
          token,
          isLoading: false,
          isAuthenticated: true,
        });
      } else {
        setAuthState(prev => ({ ...prev, isLoading: false }));
      }
    } catch (error) {
      console.error('Error loading auth state:', error);
      setAuthState(prev => ({ ...prev, isLoading: false }));
    }
  };

  const startGuestSession = async (deviceId: string) => {
    setAuthState(prev => ({ ...prev, isLoading: true }));
    const response = await apiService.startGuestSession({ device_id: deviceId });

    if (response.data) {
      const { access_token, user } = response.data;
      await AsyncStorage.setItem('auth_token', access_token);
      await AsyncStorage.setItem('user', JSON.stringify(user));

      setAuthState({
        user,
        token: access_token,
        isLoading: false,
        isAuthenticated: true,
      });
    } else {
      setAuthState(prev => ({ ...prev, isLoading: false }));
    }

    return response;
  };

  const loginWithPhone = async (phone: string) => {
    const response = await apiService.startPhoneAuth({ phone });
    return response;
  };

  const verifyOtp = async (phone: string, token: string, otp: string) => {
    setAuthState(prev => ({ ...prev, isLoading: true }));
    const response = await apiService.verifyPhoneOtp({ phone, token, otp });

    if (response.data) {
      const { access_token, user } = response.data;
      await AsyncStorage.setItem('auth_token', access_token);
      await AsyncStorage.setItem('user', JSON.stringify(user));

      setAuthState({
        user,
        token: access_token,
        isLoading: false,
        isAuthenticated: true,
      });
    } else {
      setAuthState(prev => ({ ...prev, isLoading: false }));
    }

    return response;
  };

  const logout = async () => {
    if (authState.token) {
      await apiService.logout({ refresh_token: authState.token });
    }

    await AsyncStorage.removeItem('auth_token');
    await AsyncStorage.removeItem('user');

    setAuthState({
      user: null,
      token: null,
      isLoading: false,
      isAuthenticated: false,
    });
  };

  const refreshToken = async () => {
    if (authState.token) {
      const response = await apiService.refreshSession({ refresh_token: authState.token });
      if (response.data) {
        const { access_token } = response.data;
        await AsyncStorage.setItem('auth_token', access_token);
        setAuthState(prev => ({ ...prev, token: access_token }));
      }
    }
  };

  return {
    ...authState,
    startGuestSession,
    loginWithPhone,
    verifyOtp,
    logout,
    refreshToken,
  };
}