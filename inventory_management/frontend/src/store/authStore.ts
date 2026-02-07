import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User, Token } from '@/types';
import { authService } from '@/services/auth.service';

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  
  // Actions
  login: (username: string, password: string) => Promise<void>;
  register: (userData: {
    email: string;
    username: string;
    full_name: string;
    password: string;
    role?: string;
  }) => Promise<User>;
  logout: () => void;
  clearError: () => void;
  setUser: (user: User) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      login: async (username: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const token: Token = await authService.login({ username, password });
          authService.setToken(token.access_token);
          
          const user = await authService.getCurrentUser();
          authService.setUser(user);
          
          set({
            user,
            token: token.access_token,
            isAuthenticated: true,
            isLoading: false,
          });
        } catch (error: any) {
          let errorMessage = 'Login failed';
          if (error.response?.data?.detail) {
            errorMessage = error.response.data.detail;
          } else if (error.message === 'Network Error') {
            errorMessage = 'Cannot connect to server. Please ensure the backend is running.';
          } else if (error.code === 'ECONNREFUSED') {
            errorMessage = 'Server connection refused. Please check if the backend is running on port 8000.';
          } else if (error.message) {
            errorMessage = error.message;
          }
          set({
            error: errorMessage,
            isLoading: false,
            isAuthenticated: false,
          });
          throw error;
        }
      },

      register: async (userData) => {
        set({ isLoading: true, error: null });
        try {
          const user = await authService.register(userData);
          set({ isLoading: false });
          return user;
        } catch (error: any) {
          set({
            error: error.response?.data?.detail || 'Registration failed',
            isLoading: false,
          });
          throw error;
        }
      },

      logout: () => {
        authService.logout();
        set({
          user: null,
          token: null,
          isAuthenticated: false,
          error: null,
        });
      },

      clearError: () => set({ error: null }),

      setUser: (user: User) => set({ user }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ 
        user: state.user, 
        token: state.token, 
        isAuthenticated: state.isAuthenticated 
      }),
    }
  )
);
