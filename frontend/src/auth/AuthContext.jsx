import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/client.js'

const AuthContext = createContext(null)
const TOKEN_KEY = 'wanderly-token'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem(TOKEN_KEY)
    if (!token) {
      setReady(true)
      return
    }
    api.auth.me()
      .then((profile) => setUser(profile))
      .catch(() => localStorage.removeItem(TOKEN_KEY))
      .finally(() => setReady(true))
  }, [])

  async function login(email, password) {
    const result = await api.auth.login({ email, password })
    localStorage.setItem(TOKEN_KEY, result.token)
    setUser(result.user)
    return result.user
  }

  async function register(name, email, password) {
    const result = await api.auth.register({ name, email, password })
    localStorage.setItem(TOKEN_KEY, result.token)
    setUser(result.user)
    return result.user
  }

  function logout() {
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }

  const value = useMemo(() => ({ user, ready, login, register, logout }), [user, ready])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
