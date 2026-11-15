import { Link, Navigate } from 'react-router'
import { ErrorMessage } from '../../components/common/ErrorMessage'
import { useLoginForm } from '../../hooks/auth/useLoginForm'

export function LoginPage() {
  const { user, redirectTo, email, setEmail, password, setPassword, error, submitting, handleSubmit } =
    useLoginForm()

  if (user) return <Navigate to={redirectTo} replace />

  return (
    <section className="card mx-auto mt-6 max-w-md">
      <h1 className="page-title mb-6">Log in</h1>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="label">
          Email
          <input
            className="input"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoFocus
          />
        </label>
        <label className="label">
          Password
          <input
            className="input"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>

        <ErrorMessage message={error} />

        <button className="btn" type="submit" disabled={submitting}>
          {submitting ? 'Logging in…' : 'Log in'}
        </button>
      </form>
      <p className="mt-4 text-sm text-slate-500">
        No account?{' '}
        <Link to="/register" className="font-medium text-teal-700">
          Sign up
        </Link>
      </p>
    </section>
  )
}
