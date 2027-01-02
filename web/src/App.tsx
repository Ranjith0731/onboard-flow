import { useCallback, useEffect, useState, type ChangeEvent } from 'react'
import type { ImportApi, ImportState, Mapping, Pending, TargetField } from './api/importApi'
import { MappingForm } from './components/MappingForm'
import { RejectedRows } from './components/RejectedRows'
import { useAction } from './hooks/useAction'

export function App({ api }: { api: ImportApi }) {
  const [fields, setFields] = useState<TargetField[]>([])
  const [pending, setPending] = useState<Pending[]>([])
  const [current, setCurrent] = useState<ImportState>()
  const { busy, error, run } = useAction()

  const refresh = useCallback(async () => setPending(await api.pending()), [api])

  useEffect(() => {
    void run(async () => {
      setFields(await api.fields())
      await refresh()
    })
  }, [api, run, refresh])

  const show = (next: () => Promise<ImportState>) =>
    void run(async () => {
      try {
        setCurrent(await next())
      } finally {
        await refresh()
      }
    })

  function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = '' // the same file can be picked again
    if (file) show(async () => api.upload(await file.text()))
  }

  const confirm = (mapping: Mapping) =>
    show(async () => {
      const id = current!.id
      try {
        return await api.confirm(id, mapping)
      } catch (problem) {
        // Ask the server where the import stands now, for example "retry" after a failed load.
        await api.open(id).then(setCurrent, () => setCurrent(undefined))
        throw problem
      }
    })

  return (
    <main>
      <h1>OnboardFlow</h1>
      <section>
        <label>
          Customer spreadsheet (CSV)
          <input type="file" accept=".csv" disabled={busy} onChange={upload} />
        </label>
        {pending.map(({ id, rows }) => (
          <button key={id} disabled={busy} onClick={() => show(() => api.open(id))}>
            Open import {id.slice(0, 6)} ({rows} rows)
          </button>
        ))}
      </section>
      {error && <p className="error" role="alert">{error}</p>}
      {current?.status === 'waiting' && (
        <MappingForm key={current.id} review={current} fields={fields} busy={busy} onConfirm={confirm} />
      )}
      {current?.status === 'retry' && (
        <button disabled={busy} onClick={() => confirm({})}>Try loading again</button>
      )}
      {current?.status === 'done' && (
        <section>
          <h2>Loaded</h2>
          <p>{current.created} created, {current.updated} updated, {current.rejected.length} rejected.</p>
          <RejectedRows rows={current.rejected} />
        </section>
      )}
    </main>
  )
}
