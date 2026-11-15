import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'
import { planTrip } from '../../api/agents'
import { errorMessage } from '../../api/errors'

export const INTEREST_IDEAS = ['food', 'history', 'museums', 'nature', 'nightlife', 'shopping', 'art', 'beaches']

/** State and submit logic for the Plan a Trip form. On success, opens the new trip. */
export function usePlanTripForm() {
  const navigate = useNavigate()

  // Inputs are kept as text and converted to numbers on submit.
  const [destination, setDestination] = useState('')
  const [numDays, setNumDays] = useState('3')
  const [travelers, setTravelers] = useState('1')
  const [budget, setBudget] = useState('1000')
  const [interests, setInterests] = useState('')
  const [startDate, setStartDate] = useState('')
  const [error, setError] = useState('')
  const [planning, setPlanning] = useState(false)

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
    setPlanning(true)
    try {
      const trip = await planTrip({
        destination: destination.trim(),
        num_days: Number(numDays),
        travelers: Number(travelers),
        budget: Number(budget),
        interests: interests.trim(),
        start_date: startDate || null,
      })
      navigate(`/trips/${trip.id}`)
    } catch (err) {
      setError(errorMessage(err))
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
    addInterest,
    error,
    planning,
    handleSubmit,
  }
}
