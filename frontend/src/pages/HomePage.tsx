import { Link } from 'react-router'
import { useAuth } from '../auth/useAuth'

const steps = [
  { icon: '📝', title: 'Tell us your trip', text: 'Destination, days, budget and what you love.' },
  { icon: '🤖', title: 'The agent plans it', text: 'A day-by-day itinerary with costs, built for you.' },
  { icon: '🌍', title: 'Save and share', text: 'Keep it private or share it for others to rate.' },
]

export function HomePage() {
  const { user } = useAuth()

  return (
    <div className="flex flex-col gap-16 py-8">
      <section className="flex flex-col items-center gap-6 text-center">
        <h1 className="max-w-2xl text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          Plan your next trip with AI
        </h1>
        <p className="max-w-xl text-lg text-slate-500">
          Tell WanderForge where you want to go, your budget and what you love. An AI agent builds a day-by-day
          itinerary you can save, share and review.
        </p>

        {user ? (
          <div className="flex flex-wrap justify-center gap-3">
            <Link to="/plan" className="btn">
              Plan a trip
            </Link>
            <Link to="/explore" className="btn-outline">
              Explore trips
            </Link>
          </div>
        ) : (
          <div className="flex flex-wrap justify-center gap-3">
            <Link to="/register" className="btn">
              Get started
            </Link>
            <Link to="/login" className="btn-outline">
              Log in
            </Link>
          </div>
        )}
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        {steps.map((step) => (
          <div key={step.title} className="card text-center">
            <div className="text-3xl">{step.icon}</div>
            <h2 className="mt-2 font-semibold text-slate-900">{step.title}</h2>
            <p className="mt-1 text-sm text-slate-500">{step.text}</p>
          </div>
        ))}
      </section>
    </div>
  )
}
