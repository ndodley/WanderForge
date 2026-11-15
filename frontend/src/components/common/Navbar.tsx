import { Link, NavLink, useNavigate } from 'react-router'
import { useAuth } from '../../auth/useAuth'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? 'font-semibold text-slate-900' : 'text-slate-500 transition hover:text-slate-900'

export function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3">
        <Link to="/" className="text-xl font-bold text-teal-700">
          WanderForge
        </Link>

        <nav className="flex flex-1 flex-wrap gap-x-5 gap-y-2 text-sm">
          <NavLink to="/" end className={linkClass}>
            Home
          </NavLink>
          {user && (
            <>
              <NavLink to="/explore" className={linkClass}>
                Explore
              </NavLink>
              <NavLink to="/plan" className={linkClass}>
                Plan a trip
              </NavLink>
              <NavLink to="/my-trips" className={linkClass}>
                My Trips
              </NavLink>
              <NavLink to="/favorites" className={linkClass}>
                Favorites
              </NavLink>
            </>
          )}
        </nav>

        <div className="flex items-center gap-3 text-sm">
          {user ? (
            <>
              <span className="text-slate-500">Hi, {user.username}</span>
              <button className="btn-outline py-1.5" onClick={handleLogout}>
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className={linkClass}>
                Log in
              </NavLink>
              <Link to="/register" className="btn py-1.5">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  )
}
