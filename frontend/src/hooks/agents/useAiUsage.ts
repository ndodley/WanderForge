import { getAiUsage } from '../../api/agents'
import { useApi } from '../useApi'

/** Loads today's AI use and limits (Phase 3). Null until loaded or if it fails. */
export function useAiUsage() {
  const { data } = useApi(getAiUsage)
  return data
}
