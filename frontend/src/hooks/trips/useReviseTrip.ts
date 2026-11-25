import { useState, type FormEvent } from 'react'
import { reviseTrip } from '../../api/agents'
import { errorMessage } from '../../api/errors'

export type RevisionNote = { changedDays: number[]; summary: string }

/**
 * State and submit logic for follow-up edits (Step A6), e.g. "Make day 2 cheaper".
 * After the agent saves the change, onRevised() reloads the trip so the page shows it.
 */
export function useReviseTrip(tripId: number, onRevised: () => Promise<void>) {
  const [instruction, setInstruction] = useState('')
  const [revising, setRevising] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<RevisionNote | null>(null)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const text = instruction.trim()
    if (text.length < 3) {
      setError('Tell the agent what to change, e.g. "Make day 2 cheaper".')
      return
    }
    setError('')
    setResult(null)
    setRevising(true)
    try {
      const res = await reviseTrip(tripId, text)
      await onRevised()
      setResult({ changedDays: res.changed_days, summary: res.change_summary })
      setInstruction('')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setRevising(false)
    }
  }

  return { instruction, setInstruction, revising, error, result, handleSubmit }
}

export type ReviseTripState = ReturnType<typeof useReviseTrip>
