import { useCallback, useState } from 'react'
import { errorMessage } from '../../api/errors'
import { deleteGuide, getMyGuides, type Guide } from '../../api/guides'
import { useApi } from '../useApi'

/** The user's guides, plus add (after an upload) and delete. */
export function useGuides() {
  const { data: guides, setData, loading, error } = useApi(getMyGuides)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [actionError, setActionError] = useState('')

  /** Shows a newly uploaded guide at the top without reloading the list. */
  const addGuide = useCallback((guide: Guide) => setData((list) => [guide, ...(list ?? [])]), [setData])

  async function removeGuide(guide: Guide) {
    setDeletingId(guide.id)
    setActionError('')
    try {
      await deleteGuide(guide.id)
      setData((list) => (list ?? []).filter((g) => g.id !== guide.id))
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setDeletingId(null)
    }
  }

  return { guides, loading, error, actionError, deletingId, addGuide, removeGuide }
}
