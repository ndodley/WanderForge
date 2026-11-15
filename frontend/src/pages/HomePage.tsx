import { Link } from 'react-router'
import { useAuth } from '../auth/useAuth'

export function HomePage() {
  const { user } = useAuth()

  return (
    <section className="hero">
      <h1>Plan your next trip with AI</h1>
      <p className="muted">
        Tell WanderForge where you want to go, your budget and what you love. An AI agent builds a
        day-by-day itinerary you can save, share and review.
      </p>

      {user ? (
        <div className="actions">
          <p>Welcome back, {user.username}!</p>
          <Link to="/my-trips" className="btn">
            View my trips
          </Link>
        </div>
      ) : (
        <div className="actions">
          <Link to="/register" className="btn">
            Get started
          </Link>
          <Link to="/login" className="btn btn-outline">
            Log in
          </Link>
        </div>
      )}
    </section>
  )
}
