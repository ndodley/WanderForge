import { api } from './client'

/** A travel guide the user uploaded (Step A8). The planner can search it and cite its pages. */
export type Guide = {
  id: number
  title: string
  destination: string
  file_name: string
  source_url: string // where it came from, e.g. "https://en.wikivoyage.org/wiki/Kyoto"; may be empty
  license: string // e.g. "CC BY-SA 4.0"; may be empty
  page_count: number
  chunk_count: number // passages the agent can search
  created_at: string
}

export type GuideUpload = {
  file: File
  title?: string
  destination?: string
  source_url?: string
  license?: string
}

/** The logged-in user's guides (newest first). */
export function getMyGuides() {
  return api<Guide[]>('/guides/')
}

/** Uploads a PDF. The server reads, splits and indexes it before answering (a few seconds). */
export function uploadGuide(upload: GuideUpload) {
  const form = new FormData()
  for (const [key, value] of Object.entries(upload)) {
    if (value) form.append(key, value)
  }
  return api<Guide>('/guides/', { method: 'POST', body: form })
}

/** Deletes the guide and all its passages. */
export function deleteGuide(id: number) {
  return api<void>(`/guides/${id}/`, { method: 'DELETE' })
}
