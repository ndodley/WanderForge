import { Link, NavLink, useNavigate } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { ThemeToggle } from './ThemeToggle'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? 'font-semibold text-ink' : 'text-muted transition hover:text-ink'

export function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  return (
    <header className="border-b border-line bg-surface">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3">
        <Link to="/" className="text-xl font-bold text-brand">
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
              <NavLink to="/my-guides" className={linkClass}>
                My Guides
              </NavLink>
            </>
          )}
        </nav>

        <div className="flex items-center gap-3 text-sm">
          {user ? (
            <>
              <span className="text-muted">Hi, {user.username}</span>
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
          <ThemeToggle />
        </div>
      </div>
    </header>
  )
}
