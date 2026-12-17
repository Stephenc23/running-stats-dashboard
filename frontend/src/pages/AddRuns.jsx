import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import Field from '../components/Field'
import GarminConnect from '../components/GarminConnect'
import { ErrorNotice } from '../components/Notice'

const MAX_FILE_BYTES = 20 * 1024 * 1024

export default function AddRuns() {
  const navigate = useNavigate()
  const [file, setFile] = useState(null)
  const [title, setTitle] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) {
      setError('Please select a GPX file.')
      return
    }
    if (file.size > MAX_FILE_BYTES) {
      setError('That file is too big. The limit is 20 MB.')
      return
    }
    setError('')
    setLoading(true)
    const form = new FormData()
    form.append('file', file)
    if (title.trim()) form.append('title', title.trim())
    try {
      const run = await api.postForm('/api/runs/upload-gpx', form)
      navigate(`/runs/${run.id}`)
    } catch (err) {
      setError(err.message || 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <h1 className="title">Add runs</h1>

      <section className="mt-10">
        <h2 className="text-xl font-bold mb-4 pt-4 border-t border-ink">From your Garmin watch</h2>
        <GarminConnect />
      </section>

      <h2 className="text-xl font-bold mt-14 pt-4 border-t border-ink">From a file</h2>
      <p className="mt-2 mb-6 max-w-prose">For a single run from another watch or app, exported as GPX.</p>
      <form onSubmit={handleSubmit} className="max-w-md space-y-6">
        {error && <ErrorNotice>{error}</ErrorNotice>}
        <div>
          <label htmlFor="file" className="block font-medium mb-1.5">GPX file</label>
          <input
            id="file"
            type="file"
            accept=".gpx"
            onChange={(e) => {
              setFile(e.target.files?.[0] || null)
              setError('')
            }}
            className="block w-full text-muted file:mr-4 file:py-2.5 file:px-4 file:rounded file:border file:border-solid file:border-[#8a9095] file:bg-white file:text-ink file:font-semibold file:cursor-pointer hover:file:border-ink"
          />
        </div>
        <Field
          id="title"
          label="Title (optional)"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={255}
          placeholder="For example, Canal loop"
        />
        <button type="submit" disabled={loading || !file} className="btn">
          {loading ? 'Uploading…' : 'Upload run'}
        </button>
      </form>
    </div>
  )
}
