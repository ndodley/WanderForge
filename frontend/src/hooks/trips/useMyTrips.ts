import { getMyTrips } from '../../api/trips'
import { useApi } from '../useApi'

/** The logged-in user's own trips (newest first). */
export function useMyTrips() {
  return useApi(getMyTrips)
}
