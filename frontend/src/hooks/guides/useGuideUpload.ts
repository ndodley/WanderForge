import { useState, type FormEvent } from 'react'
import { errorMessage } from '../../api/errors'
import { uploadGuide, type Guide } from '../../api/guides'

export const MAX_UPLOAD_MB = 10 // the server checks this too

/** License dropdown on the upload form. "Other" lets the user type their own. */
export const OTHER_LICENSE = 'other'
export const LICENSE_OPTIONS = [
  { value: '', label: 'Not specified' },
  { value: 'CC BY-SA 4.0', label: 'CC BY-SA 4.0 (Wikivoyage, Wikipedia)' },
  { value: 'CC BY 4.0', label: 'CC BY 4.0' },
  { value: 'Public domain', label: 'Public domain' },
  { value: 'My own notes', label: 'My own notes' },
  { value: 'Personal use only', label: 'Personal use only (keep trips private)' },
  { value: OTHER_LICENSE, label: 'Other (type your own)' },
]

/** Checked in the browser, so a wrong file is never sent (the server checks again). */
function isPdf(file: File) {
  return file.name.toLowerCase().endsWith('.pdf')
}

/** "Kyoto_Wikivoyage.pdf" -> "Kyoto Wikivoyage" (the same default the server uses). */
function titleFromFileName(name: string) {
  return name
    .replace(/\.pdf$/i, '')
    .replace(/[_-]+/g, ' ')
    .trim()
}

/** State and submit logic for the "Add a guide" form. Calls onUploaded with the saved guide. */
export function useGuideUpload(onUploaded: (guide: Guide) => void) {
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [destination, setDestination] = useState('')
  const [sourceUrl, setSourceUrl] = useState('')
  const [licenseChoice, setLicenseChoice] = useState('') // a value from LICENSE_OPTIONS
  const [customLicense, setCustomLicense] = useState('') // used when "Other" is chosen
  const license = licenseChoice === OTHER_LICENSE ? customLicense : licenseChoice
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [uploaded, setUploaded] = useState<Guide | null>(null)
  const [formKey, setFormKey] = useState(0) // changing it clears the file picker

  function chooseFile(next: File | null) {
    setFile(next)
    setError('')
    if (next && !isPdf(next)) {
      setError(`"${next.name}" isn't a PDF. Choose a .pdf file.`)
      return
    }
    if (next && !title) setTitle(titleFromFileName(next.name))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!file) {
      setError('Choose a PDF file.')
      return
    }
    if (!isPdf(file)) {
      setError(`"${file.name}" isn't a PDF. Choose a .pdf file.`)
      return
    }
    if (licenseChoice === OTHER_LICENSE && !customLicense.trim()) {
      setError('Type the license, or choose "Not specified".')
      return
    }
    if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
      setError(`The file is larger than ${MAX_UPLOAD_MB} MB.`)
      return
    }
    setUploading(true)
    setError('')
    setUploaded(null)
    try {
      const guide = await uploadGuide({
        file,
        title: title.trim(),
        destination: destination.trim(),
        source_url: sourceUrl.trim(),
        license: license.trim(),
      })
      setUploaded(guide)
      onUploaded(guide)
      setFile(null)
      setTitle('')
      setDestination('')
      setSourceUrl('')
      setLicenseChoice('')
      setCustomLicense('')
      setFormKey((key) => key + 1)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setUploading(false)
    }
  }

  return {
    file,
    chooseFile,
    title,
    setTitle,
    destination,
    setDestination,
    sourceUrl,
    setSourceUrl,
    licenseChoice,
    setLicenseChoice,
    customLicense,
    setCustomLicense,
    uploading,
    error,
    uploaded,
    formKey,
    handleSubmit,
  }
}

export type GuideUploadState = ReturnType<typeof useGuideUpload>
