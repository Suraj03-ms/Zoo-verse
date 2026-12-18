import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/axiosClient'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [authReady, setAuthReady] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem('zoo_verse_token')
    if (!token) {
      localStorage.removeItem('zoo_verse_user')
      setAuthReady(true)
      return
    }

    let active = true
    api('/auth/me', { token })
      .then((profile) => {
        if (!active) return
        localStorage.setItem('zoo_verse_user', JSON.stringify(profile))
        setUser(profile)
      })
      .catch(() => {
        if (!active) return
        localStorage.removeItem('zoo_verse_token')
        localStorage.removeItem('zoo_verse_user')
        setUser(null)
      })
      .finally(() => { if (active) setAuthReady(true) })

    return () => { active = false }
  }, [])

  const saveSession = (session) => {
    localStorage.setItem('zoo_verse_token', session.access_token)
    localStorage.setItem('zoo_verse_user', JSON.stringify(session.user))
    setUser(session.user)
    setAuthReady(true)
    return session.user
  }
  const login = async (credentials) => saveSession(await api('/auth/login', { method: 'POST', body: credentials }))
  const register = async (details) => saveSession(await api('/auth/register', { method: 'POST', body: details }))
  const demoLogin = async (role) => saveSession(await api(`/auth/demo/${role}`, { method: 'POST' }))
  const logout = () => {
    localStorage.removeItem('zoo_verse_token')
    localStorage.removeItem('zoo_verse_user')
    setUser(null)
  }
  const value = useMemo(() => ({ user, authReady, login, register, demoLogin, logout }), [user, authReady])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
