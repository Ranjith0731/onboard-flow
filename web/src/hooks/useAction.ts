import { useCallback, useState } from 'react'

/** Runs an async action and keeps track of "busy" and "error", so components do not repeat that. */
export function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }, [])

  return { busy, error, run }
}
