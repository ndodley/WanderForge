import { ApiError, authFetch } from './client'

/** Events sent by the agent's live-progress endpoints (Step A7). */
export type AgentEvent =
  | { type: 'step' | 'warning'; text: string } // what the agent is doing right now
  | { type: 'done' } // finished; the endpoint adds its own fields (e.g. trip)
  | { type: 'error'; detail: string } // failed; detail is safe to show

/**
 * POSTs to a streaming endpoint and calls onEvent for each Server-Sent Event as it arrives.
 * Resolves with the final "done" event; throws ApiError on an "error" event or a 4xx/5xx.
 *
 * The browser's EventSource can't send our login token, so this reads the stream with
 * fetch() (through authFetch, which adds the token and refreshes it on a 401).
 */
export async function streamApi<TDone extends { type: 'done' }>(
  path: string,
  body: unknown,
  onEvent: (event: AgentEvent) => void,
): Promise<TDone> {
  const res = await authFetch(path, { method: 'POST', body })
  if (!res.ok) throw new ApiError(res.status, await readJson(res)) // e.g. 400 invalid input, 404
  if (!res.body) throw new ApiError(res.status, { detail: 'This browser cannot read live progress.' })

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += value
    // Events are separated by a blank line: "data: {...}\n\n"
    let end = buffer.indexOf('\n\n')
    while (end !== -1) {
      const event = parseEvent(buffer.slice(0, end))
      buffer = buffer.slice(end + 2)
      end = buffer.indexOf('\n\n')
      if (!event) continue
      if (event.type === 'error') throw new ApiError(502, { detail: event.detail })
      onEvent(event)
      if (event.type === 'done') return event as TDone
    }
  }
  throw new ApiError(502, { detail: 'The connection closed before the agent finished. Please try again.' })
}

/** "data: {...}" lines -> one event (null if empty). */
function parseEvent(chunk: string): AgentEvent | null {
  const data = chunk
    .split('\n')
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).trimStart())
    .join('\n')
  return data ? (JSON.parse(data) as AgentEvent) : null
}

async function readJson(res: Response): Promise<unknown> {
  const text = await res.text()
  try {
    return text ? JSON.parse(text) : undefined
  } catch {
    return undefined
  }
}
