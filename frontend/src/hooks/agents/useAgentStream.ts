import { useCallback, useState } from 'react'
import type { AgentEvent } from '../../api/stream'

export type ProgressStep = { text: string; kind: 'step' | 'warning' }

/**
 * Collects the agent's live-progress events (Step A7) into a list of steps for ProgressSteps.
 * Pass onEvent to a streaming API call; call reset() before starting a new one.
 */
export function useAgentStream() {
  const [steps, setSteps] = useState<ProgressStep[]>([])

  const onEvent = useCallback((event: AgentEvent) => {
    if (event.type === 'step' || event.type === 'warning') {
      setSteps((current) => [...current, { text: event.text, kind: event.type }])
    }
  }, [])

  const reset = useCallback(() => setSteps([]), [])

  return { steps, onEvent, reset }
}
