import { createContext, useContext, useEffect, useState } from 'react'
import { authApi, clearStoredAuth, getStoredToken, getStoredUser } from '../services/api'

const AuthContext = createContext(null)

function persistSession(accessToken, userObj, rememberMe = true) {
  clearStoredAuth()
  const storage = rememberMe ? localStorage : sessionStorage
  storage.setItem('medipredict_token', accessToken)
  storage.setItem('medipredict_user', JSON.stringify(userObj))
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser())
  const [token, setToken] = useState(() => getStoredToken())
  const [loading, setLoading] = useState(Boolean(getStoredToken()))

  useEffect(() => {
    if (!token) {
      setLoading(false)
      return
    }
    authApi
      .me()
      .then((res) => {
        setUser(res.data)
        const storage = localStorage.getItem('medipredict_token') ? localStorage : sessionStorage
        storage.setItem('medipredict_user', JSON.stringify(res.data))
      })
      .catch((err) => {
        if (err.response?.status === 401 || err.response?.status === 403) {
          clearStoredAuth()
          setToken(null)
          setUser(null)
        }
      })
      .finally(() => setLoading(false))
  }, [token])

  const login = async (email, password, rememberMe = true) => {
    const res = await authApi.login({ email, password })
    persistSession(res.data.access_token, res.data.user, rememberMe)
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const register = async (payload) => {
    const res = await authApi.register(payload)
    return res.data
  }

  const verifyOtp = async ({ email, otp, rememberMe = true }) => {
    const res = await authApi.verifyOtp({ email, otp })
    persistSession(res.data.access_token, res.data.user, rememberMe)
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const resendOtp = async ({ email, purpose = 'email_verification' }) => {
    const res = await authApi.resendOtp({ email, purpose })
    return res.data
  }

  const logout = async () => {
    try {
      if (getStoredToken()) {
        await authApi.logout()
      }
    } catch {
      // Proceed with local signout even if backend unreachable
    }
    clearStoredAuth()
    setToken(null)
    setUser(null)
  }

  useEffect(() => {
    const handleUnauthorized = () => {
      setToken(null)
      setUser(null)
    }
    window.addEventListener('medipredict:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('medipredict:unauthorized', handleUnauthorized)
  }, [])

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, verifyOtp, resendOtp, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
