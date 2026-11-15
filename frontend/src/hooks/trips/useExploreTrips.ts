import { getExploreTrips } from '../../api/trips'
import { useApi } from '../useApi'

/** Public trips from every user. */
export function useExploreTrips() {
  return useApi(getExploreTrips)
}
