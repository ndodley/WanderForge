import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router'
import { errorMessage } from '../../api/errors'
import { deleteTrip, getTrip, toggleFavorite, updateTrip } from '../../api/trips'
import { useAuth } from '../../auth/useAuth'
import { useApi } from '../useApi'

/** Loads one trip and provides its actions: favorite, make public/private, delete. */
export function useTripDetail(tripId: number) {
  const { user } = useAuth()
  const navigate = useNavigate()

  const load = useCallback(() => getTrip(tripId), [tripId])
  const { data: trip, setData: setTrip, loading, error } = useApi(load)

  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')

  const isOwner = !!trip && user?.username === trip.owner_username

  /** Runs an action with a busy flag and shows any error under the buttons. */
  async function run(action: () => Promise<void>) {
    setBusy(true)
    setActionError('')
    try {
      await action()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const handleToggleFavorite = () =>
    run(async () => {
      if (!trip) return
      const { is_favorite } = await toggleFavorite(trip.id)
      setTrip({ ...trip, is_favorite })
    })

  const handleToggleVisibility = () =>
    run(async () => {
      if (!trip) return
      setTrip(await updateTrip(trip.id, { is_public: !trip.is_public }))
    })

  const handleDelete = () =>
    run(async () => {
      if (!trip) return
      await deleteTrip(trip.id)
      navigate('/my-trips', { replace: true })
    })

  /** Re-fetches the trip, e.g. to update the average rating after a review. */
  const refreshTrip = async () => setTrip(await getTrip(tripId))

  return {
    trip,
    loading,
    error,
    isOwner,
    busy,
    actionError,
    handleToggleFavorite,
    handleToggleVisibility,
    handleDelete,
    refreshTrip,
  }
}
