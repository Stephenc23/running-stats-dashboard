import { useEffect, useState } from 'react'
import { api } from './api'

/** Load a path. Change version to load it again; the old data stays up until the new arrives. */
export default function useApi(path, version = 0) {
  const [state, setState] = useState({})

  useEffect(() => {
    let stale = false
    api.get(path)
      .then((data) => !stale && setState({ path, data }))
      .catch((err) => !stale && setState({ path, error: err.message }))
    return () => { stale = true }
  }, [path, version])

  return state.path === path ? state : {}
}
