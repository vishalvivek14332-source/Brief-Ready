import { createContext, useContext, useEffect, useRef, useState } from 'react'
import {
  changeUserPassword,
  deleteUserAccount,
  fetchCurrentUser,
  loginUser,
  logoutUser,
  signupUser,
  updateUserProfile,
} from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const authEpochRef = useRef(0)

  useEffect(() => {
    let mounted = true
    const startEpoch = authEpochRef.current
    fetchCurrentUser()
      .then((data) => {
        if (mounted && authEpochRef.current === startEpoch) {
          setUser(data.user || null)
        }
      })
      .catch(() => {
        if (mounted && authEpochRef.current === startEpoch) {
          setUser(null)
        }
      })
      .finally(() => {
        if (mounted) {
          setLoading(false)
        }
      })
    return () => {
      mounted = false
    }
  }, [])

  const signup = async (payload) => {
    authEpochRef.current += 1
    const data = await signupUser(payload)
    setUser(data.user)
    return data.user
  }

  const login = async (payload) => {
    authEpochRef.current += 1
    const data = await loginUser(payload)
    setUser(data.user)
    return data.user
  }

  const logout = async () => {
    authEpochRef.current += 1
    try {
      await logoutUser()
    } finally {
      setUser(null)
    }
  }

  const updateProfile = async (payload) => {
    authEpochRef.current += 1
    const data = await updateUserProfile(payload)
    setUser(data.user)
    return data
  }

  const changePassword = async (payload) => {
    return changeUserPassword(payload)
  }

  const deleteAccount = async (payload) => {
    authEpochRef.current += 1
    const data = await deleteUserAccount(payload)
    setUser(null)
    return data
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        signup,
        login,
        logout,
        updateProfile,
        changePassword,
        deleteAccount,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
