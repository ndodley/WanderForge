import { afterEach, describe, expect, it, vi } from 'vitest'
import type { AgentEvent } from './stream'
import { streamApi } from './stream'

/** A fake server reply that sends the text in small pieces, like a real stream. */
function sseResponse(chunks: string[], status = 200) {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      chunks.forEach((chunk) => controller.enqueue(new TextEncoder().encode(chunk)))
      controller.close()
    },
  })
  return new Response(body, { status, headers: { 'Content-Type': 'text/event-stream' } })
}

afterEach(() => vi.unstubAllGlobals())

describe('streamApi (live progress)', () => {
  it('reports each step and returns the final event, even when an event is split across chunks', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        sseResponse([
          'data: {"type": "step", "text": "Asking gpt-6-luna (round 1)"}\n\n',
          'data: {"type": "step", "te',
          'xt": "Budget check passed"}\n\ndata: {"type": "done", "trip": {"id": 7}}\n\n',
        ]),
      ),
    )
    const events: AgentEvent[] = []
    const done = await streamApi<{ type: 'done'; trip: { id: number } }>('/agents/plan/stream/', {}, (e) =>
      events.push(e),
    )
    expect(events.map((e) => ('text' in e ? e.text : e.type))).toEqual([
      'Asking gpt-6-luna (round 1)',
      'Budget check passed',
      'done',
    ])
    expect(done.trip.id).toBe(7)
  })

  it('throws the server error from an error event', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => sseResponse(['data: {"type": "error", "detail": "AI is busy"}\n\n'])))
    await expect(streamApi('/agents/plan/stream/', {}, () => {})).rejects.toThrow('AI is busy')
  })

  it('throws a 429 limit message before the stream starts', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ detail: "You've planned 10 trips in the last hour." }), { status: 429 })),
    )
    await expect(streamApi('/agents/plan/stream/', {}, () => {})).rejects.toMatchObject({ status: 429 })
  })
})
