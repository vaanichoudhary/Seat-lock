import { createContext, useContext } from 'react'
import type { User } from '../api'

export type AuthState = {
  user: User | null
  loading: boolean // validating a stored token on first load
  login: (email: string, password: string) => Promise<void>
  register: (username: string, email: string, password: string) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void> // re-read the role after it changes on the server
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth(): AuthState {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>')
  return auth
}
