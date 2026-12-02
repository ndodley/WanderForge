// Small fetch wrapper used by every API call.
// - Keeps the access token in memory only (never localStorage).
// - Adds "Authorization: Bearer <token>".
// - On a 401, asks Django for a new access token (using the httpOnly cookie) and retries once.

let accessToken: string | null = null
let onAuthFailure: (() => void) | null = null
let refreshPromise: Promise<string | null> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

/** Called when the session can't be refreshed (e.g. refresh cookie expired). */
export function setOnAuthFailure(callback: (() => void) | null) {
  onAuthFailure = callback
}

export class ApiError extends Error {
  status: number
  data: unknown

  constructor(status: number, data: unknown) {
    super(messageFrom(data) ?? `Request failed (${status})`)
    this.status = status
    this.data = data
  }
}

/** Turns DRF error bodies into one readable message. */
function messageFrom(data: unknown): string | null {
  if (!data || typeof data !== 'object') return null
  const body = data as Record<string, unknown>
  if (typeof body.detail === 'string') return body.detail
  for (const [field, value] of Object.entries(body)) {
    const text = Array.isArray(value) ? value.join(' ') : String(value)
    return field === 'non_field_errors' ? text : `${field}: ${text}`
  }
  return null
}

/**
 * POST /api/auth/refresh/ with the cookie. Returns the new access token or null.
 * "Single flight": if several requests need a refresh at once, they share one call.
 * This matters because each refresh rotates (and blacklists) the old refresh token.
 */
export function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = fetch('/api/auth/refresh/', { method: 'POST', credentials: 'include' })
      .then(async (res) => (res.ok ? ((await res.json()) as { access: string }).access : null))
      .catch(() => null)
      .then((token) => {
        setAccessToken(token)
        return token
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  retry?: boolean // set false for auth endpoints (login/logout) so they never loop
}

/**
 * fetch() for our API with the access token attached, plus one refresh-and-retry on a 401.
 * Returns the raw Response, so callers can read it as JSON (api() below) or as a stream.
 */
export async function authFetch(path: string, options: RequestOptions = {}): Promise<Response> {
  const { method = 'GET', body, retry = true } = options
  // File uploads (FormData) are sent as-is; the browser sets the multipart Content-Type and boundary.
  const isForm = body instanceof FormData

  const send = (token: string | null) =>
    fetch(`/api${path}`, {
      method,
      credentials: 'include',
      headers: {
        ...(body !== undefined && !isForm ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    })

  let res = await send(accessToken)

  if (res.status === 401 && retry) {
    const newToken = await refreshAccessToken()
    if (newToken) {
      res = await send(newToken)
    } else {
      onAuthFailure?.()
    }
  }
  return res
}

/** Calls our API and returns the JSON body. Throws ApiError with a readable message on 4xx/5xx. */
export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const res = await authFetch(path, options)

  const text = await res.text()
  const data: unknown = text ? JSON.parse(text) : undefined

  if (!res.ok) throw new ApiError(res.status, data)
  return data as T
}
