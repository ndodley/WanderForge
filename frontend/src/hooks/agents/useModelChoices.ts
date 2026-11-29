import { getModelChoices } from '../../api/agents'
import { useApi } from '../useApi'

/** Loads the models users may pick on Plan a trip (model picker). Null until loaded or if it fails. */
export function useModelChoices() {
  const { data } = useApi(getModelChoices)
  return data
}
