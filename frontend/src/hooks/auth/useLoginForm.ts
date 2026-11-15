import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { errorMessage } from '../../api/errors'
import { useAuth } from '../../auth/useAuth'

/** State and submit logic for the Log in form. */
export function useLoginForm() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  // Where to go after login: the protected page the user tried to open, or My Trips.
  const redirectTo = (location.state as { from?: string } | null)?.from ?? '/my-trips'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email, password)
      navigate(redirectTo, { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return { user, redirectTo, email, setEmail, password, setPassword, error, submitting, handleSubmit }
}
