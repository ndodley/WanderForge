import { getFavoriteTrips } from '../../api/trips'
import { useApi } from '../useApi'

/** Trips the logged-in user has favorited. */
export function useMyFavorites() {
  return useApi(getFavoriteTrips)
}
