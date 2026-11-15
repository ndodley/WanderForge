import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <section className="hero">
      <h1>Page not found</h1>
      <Link to="/" className="btn">
        Go home
      </Link>
    </section>
  )
}
