import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'
import { planTripStream } from '../../api/agents'
import { errorMessage, isLimitReached } from '../../api/errors'
import { useAgentStream } from '../agents/useAgentStream'
import { useModelChoices } from '../agents/useModelChoices'

export const INTEREST_IDEAS = ['food', 'history', 'museums', 'nature', 'nightlife', 'shopping', 'art', 'beaches']

/** State and submit logic for the Plan a Trip form. Shows the agent's live steps, then opens the new trip. */
export function usePlanTripForm() {
  const navigate = useNavigate()

  // Inputs are kept as text and converted to numbers on submit.
  const [destination, setDestination] = useState('')
  const [numDays, setNumDays] = useState('3')
  const [travelers, setTravelers] = useState('1')
  const [budget, setBudget] = useState('1000')
  const [interests, setInterests] = useState('')
  const [startDate, setStartDate] = useState('')
  const [model, setModel] = useState('') // '' = the server's default model
  const modelChoices = useModelChoices()
  const [error, setError] = useState('')
  const [limitReached, setLimitReached] = useState(false) // red when a usage limit stops you, yellow otherwise
  const [planning, setPlanning] = useState(false)
  const progress = useAgentStream() // live steps while the agent works (Step A7)

  /** Adds a quick-pick interest like "history" if it isn't already listed. */
  function addInterest(idea: string) {
    const current = interests
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    if (!current.includes(idea)) setInterests([...current, idea].join(', '))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError('')
    progress.reset()
    setPlanning(true)
    try {
      const request = {
        destination: destination.trim(),
        num_days: Number(numDays),
        travelers: Number(travelers),
        budget: Number(budget),
        interests: interests.trim(),
        start_date: startDate || null,
        ...(model ? { model } : {}),
      }
      const { trip } = await planTripStream(request, progress.onEvent)
      navigate(`/trips/${trip.id}`)
    } catch (err) {
      setError(errorMessage(err))
      setLimitReached(isLimitReached(err))
      setPlanning(false)
    }
  }

  return {
    destination,
    setDestination,
    numDays,
    setNumDays,
    travelers,
    setTravelers,
    budget,
    setBudget,
    interests,
    setInterests,
    startDate,
    setStartDate,
    model,
    setModel,
    modelChoices,
    addInterest,
    error,
    limitReached,
    planning,
    steps: progress.steps,
    handleSubmit,
  }
}
