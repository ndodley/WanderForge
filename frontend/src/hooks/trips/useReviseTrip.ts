import { useState, type FormEvent } from 'react'
import { reviseTripStream } from '../../api/agents'
import { errorMessage, isLimitReached } from '../../api/errors'
import { useAgentStream } from '../agents/useAgentStream'

export type RevisionNote = { changedDays: number[]; summary: string }

/**
 * State and submit logic for follow-up edits (Step A6), e.g. "Make day 2 cheaper".
 * After the agent saves the change, onRevised() reloads the trip so the page shows it.
 */
export function useReviseTrip(tripId: number, onRevised: () => Promise<void>) {
  const [instruction, setInstruction] = useState('')
  const [revising, setRevising] = useState(false)
  const [error, setError] = useState('')
  const [limitReached, setLimitReached] = useState(false) // red when a usage limit stops you, yellow otherwise
  const [result, setResult] = useState<RevisionNote | null>(null)
  const progress = useAgentStream() // live steps while the agent works (Step A7)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const text = instruction.trim()
    if (text.length < 3) {
      setError('Tell the agent what to change, e.g. "Make day 2 cheaper".')
      setLimitReached(false)
      return
    }
    setError('')
    setResult(null)
    progress.reset()
    setRevising(true)
    try {
      const res = await reviseTripStream(tripId, text, progress.onEvent)
      await onRevised()
      setResult({ changedDays: res.changed_days, summary: res.change_summary })
      setInstruction('')
    } catch (err) {
      setError(errorMessage(err))
      setLimitReached(isLimitReached(err))
    } finally {
      setRevising(false)
    }
  }

  return { instruction, setInstruction, revising, error, limitReached, result, steps: progress.steps, handleSubmit }
}

export type ReviseTripState = ReturnType<typeof useReviseTrip>
