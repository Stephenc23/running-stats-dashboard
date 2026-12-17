import { useEffect, useState } from 'react'
import { api } from '../api'
import Field from './Field'
import { ErrorNotice } from './Notice'

export default function RunTitle({ run }) {
  const [title, setTitle] = useState(run.title || `Run ${run.id}`)
  const [draft, setDraft] = useState(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { document.title = `${title} | Running Stats` }, [title])

  const save = async (e) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const saved = await api.patch(`/api/runs/${run.id}`, { title: draft })
      setTitle(saved.title)
      setDraft(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (draft === null) {
    return (
      <div className="flex flex-wrap items-baseline gap-x-4">
        <h1 className="title break-words min-w-0">{title}</h1>
        <button onClick={() => setDraft(title)} className="link">Rename</button>
      </div>
    )
  }

  return (
    <form onSubmit={save} className="space-y-3 pb-2">
      <Field id="run-title" label="Name" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={255} autoFocus />
      {error && <ErrorNotice>{error}</ErrorNotice>}
      <div className="flex items-center gap-6">
        <button type="submit" disabled={saving || !draft.trim()} className="btn">Save</button>
        <button type="button" onClick={() => { setDraft(null); setError('') }} className="link">Cancel</button>
      </div>
    </form>
  )
}
