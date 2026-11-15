import { Link, Navigate } from 'react-router'
import { ErrorMessage } from '../../components/common/ErrorMessage'
import { useRegisterForm } from '../../hooks/auth/useRegisterForm'

export function RegisterPage() {
  const form = useRegisterForm()

  if (form.user) return <Navigate to="/my-trips" replace />

  return (
    <section className="card mx-auto mt-6 max-w-md">
      <h1 className="page-title mb-6">Create your account</h1>
      <form onSubmit={form.handleSubmit} className="flex flex-col gap-4">
        <label className="label">
          Username (display name)
          <input
            className="input"
            value={form.username}
            onChange={(e) => form.setUsername(e.target.value)}
            required
            autoFocus
          />
          <span className="text-xs font-normal text-slate-500">Shown on your public trips and reviews.</span>
        </label>
        <label className="label">
          Email (used to log in)
          <input
            className="input"
            type="email"
            value={form.email}
            onChange={(e) => form.setEmail(e.target.value)}
            required
          />
        </label>
        <label className="label">
          Password
          <input
            className="input"
            type="password"
            value={form.password}
            onChange={(e) => form.setPassword(e.target.value)}
            required
          />
        </label>
        <label className="label">
          Confirm password
          <input
            className="input"
            type="password"
            value={form.confirm}
            onChange={(e) => form.setConfirm(e.target.value)}
            required
          />
        </label>

        <ErrorMessage message={form.error} />

        <button className="btn" type="submit" disabled={form.submitting}>
          {form.submitting ? 'Creating account…' : 'Sign up'}
        </button>
      </form>
      <p className="mt-4 text-sm text-slate-500">
        Already have an account?{' '}
        <Link to="/login" className="font-medium text-teal-700">
          Log in
        </Link>
      </p>
    </section>
  )
}
