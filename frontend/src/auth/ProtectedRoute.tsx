import { Navigate, Outlet, useLocation } from 'react-router'
import { Spinner } from '../components/common/Spinner'
import { useAuth } from './useAuth'

/** Wrap routes that need a logged-in user. Logged-out users go to /login. */
export function ProtectedRoute() {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <Spinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}
