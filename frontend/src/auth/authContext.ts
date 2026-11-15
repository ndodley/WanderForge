import { createContext } from 'react'
import type { RegisterData, User } from '../api/auth'

export type AuthContextValue = {
  user: User | null
  loading: boolean // true while we check the refresh cookie on page load
  login: (email: string, password: string) => Promise<void>
  register: (data: RegisterData) => Promise<void>
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
