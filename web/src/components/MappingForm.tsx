import { useState, type FormEvent } from 'react'
import type { Mapping, Review, TargetField } from '../api/importApi'
import { RejectedRows } from './RejectedRows'

interface Props {
  review: Review
  fields: TargetField[]
  busy: boolean
  onConfirm: (mapping: Mapping) => void
}

export function MappingForm({ review, fields, busy, onConfirm }: Props) {
  const [mapping, setMapping] = useState<Mapping>(() =>
    Object.fromEntries(Object.entries(review.suggestion).map(([field, s]) => [field, s.column])),
  )

  function submit(event: FormEvent) {
    event.preventDefault()
    // Fields left on "not used" are not sent.
    onConfirm(Object.fromEntries(Object.entries(mapping).filter(([, column]) => column)))
  }

  return (
    <section>
      <h2>Check the columns</h2>
      {review.problem && <p className="error" role="alert">{review.problem}</p>}
      <form onSubmit={submit}>
        {fields.map(({ name, required }) => (
          <label key={name}>
            {name}{required && ' *'}
            <select
              required={required}
              value={mapping[name] ?? ''}
              onChange={(e) => setMapping({ ...mapping, [name]: e.target.value })}
            >
              <option value="">Not used</option>
              {review.columns.map((column) => <option key={column}>{column}</option>)}
            </select>
          </label>
        ))}
        <p>With the suggested columns, {review.ready} rows are ready and {review.rejected.length} have problems.</p>
        <button disabled={busy}>Load into target</button>
      </form>
      <RejectedRows rows={review.rejected} />
    </section>
  )
}
