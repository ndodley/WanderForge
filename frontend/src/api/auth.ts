import { api } from './client'

export type User = {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  role: 'admin' | 'traveler'
}

export type RegisterData = {
  username: string
  email: string
  password: string
}

/** Returns the access token. Django puts the refresh token in the httpOnly cookie. */
export async function login(email: string, password: string): Promise<string> {
  const data = await api<{ access: string }>('/auth/login/', {
    method: 'POST',
    body: { email, password },
    retry: false,
  })
  return data.access
}

export function register(data: RegisterData) {
  return api<User>('/auth/register/', { method: 'POST', body: data, retry: false })
}

export function getMe() {
  return api<User>('/auth/me/')
}

export function logout() {
  return api<void>('/auth/logout/', { method: 'POST', retry: false })
}
