import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import * as authApi from '../api/auth'
import { refreshAccessToken, setAccessToken, setOnAuthFailure } from '../api/client'
import { AuthContext } from './authContext'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<authApi.User | null>(null)
  const [loading, setLoading] = useState(true)

  // On page load (or F5): the access token is gone because it only lived in memory,
  // so ask Django for a new one using the httpOnly refresh cookie.
  useEffect(() => {
    let active = true
    setOnAuthFailure(() => setUser(null))

    refreshAccessToken()
      .then(async (token) => {
        if (!token || !active) return
        const me = await authApi.getMe()
        if (active) setUser(me)
      })
      .catch(() => {
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
      setOnAuthFailure(null)
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const access = await authApi.login(email, password)
    setAccessToken(access)
    setUser(await authApi.getMe())
  }, [])

  const register = useCallback(
    async (data: authApi.RegisterData) => {
      await authApi.register(data)
      await login(data.email, data.password) // log straight in after signing up
    },
    [login],
  )

  const logout = useCallback(async () => {
    try {
      await authApi.logout() // blacklists the refresh token and deletes the cookie
    } finally {
      setAccessToken(null)
      setUser(null)
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  )

  return <AuthContext value={value}>{children}</AuthContext>
}
