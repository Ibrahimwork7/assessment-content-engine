import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { apiClient, apiErrorMessage } from '../api/client'
import type { UserProfile } from '../types'

interface AuthState {
  user: UserProfile | null
  accessToken: string | null
  loading: boolean
  error: string | null
  login: (email: string, password: string, remember: boolean) => Promise<boolean>
  register: (email: string, password: string, fullName: string) => Promise<boolean>
  logout: () => Promise<void>
  clearError: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null, accessToken: null, loading: false, error: null,
      clearError: () => set({ error: null }),
      login: async (email, password, remember) => {
        set({ loading: true, error: null })
        try {
          const session = await apiClient.login(email, password, remember)
          localStorage.setItem('ace-access-token', session.accessToken)
          set({ user: session.user, accessToken: session.accessToken, loading: false })
          return true
        } catch (error) {
          set({ loading: false, error: apiErrorMessage(error) })
          return false
        }
      },
      register: async (email, password, fullName) => {
        set({ loading: true, error: null })
        try {
          const session = await apiClient.register(email, password, fullName)
          localStorage.setItem('ace-access-token', session.accessToken)
          set({ user: session.user, accessToken: session.accessToken, loading: false })
          return true
        } catch (error) {
          set({ loading: false, error: apiErrorMessage(error) })
          return false
        }
      },
      logout: async () => {
        try { await apiClient.logout() } catch { /* Local session still clears. */ }
        localStorage.removeItem('ace-access-token')
        set({ user: null, accessToken: null, error: null })
      },
    }),
    { name: 'ace-auth', partialize: (state) => ({ user: state.user, accessToken: state.accessToken }) },
  ),
)
