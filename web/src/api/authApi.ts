import { hasToken, json, request, setToken, whenSignedOut } from './http'

export interface User {
  email: string
  role: string
}

export interface AuthApi {
  current(): Promise<User | null>
  login(email: string, password: string): Promise<User>
  logout(): Promise<void>
  changePassword(currentPassword: string, newPassword: string): Promise<void>
  resetPassword(email: string, code: string, newPassword: string): Promise<void>
  onSignedOut(listener: () => void): void
}

export const httpAuthApi: AuthApi = {
  current: async () => (hasToken() ? request<User>('/auth/me').catch(() => null) : null),
  login: async (email, password) => {
    const { token, ...user } = await request<User & { token: string }>('/auth/login', json({ email, password }))
    setToken(token)
    return user
  },
  logout: async () => {
    await request('/auth/logout', { method: 'POST' }).finally(() => setToken(''))
  },
  changePassword: async (currentPassword, newPassword) => {
    await request('/auth/password', json({ current_password: currentPassword, new_password: newPassword }))
    setToken('') // the server has ended every session
  },
  resetPassword: async (email, code, newPassword) => {
    await request('/auth/reset', json({ email, code, new_password: newPassword }))
  },
  onSignedOut: whenSignedOut,
}
