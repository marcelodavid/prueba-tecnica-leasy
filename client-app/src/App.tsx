import { useCallback, useState } from 'react'
import { LoginForm } from './components/LoginForm'
import { ReservationsPage } from './components/ReservationsPage'

const TOKEN_KEY = 'accessToken'

export default function App() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(TOKEN_KEY))

  const handleLogin = useCallback((newToken: string) => {
    sessionStorage.setItem(TOKEN_KEY, newToken)
    setToken(newToken)
  }, [])

  // Also used when the API answers 401 (expired or invalid token).
  const handleLogout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY)
    setToken(null)
  }, [])

  if (!token) {
    return <LoginForm onLogin={handleLogin} />
  }
  return <ReservationsPage token={token} onLogout={handleLogout} />
}
