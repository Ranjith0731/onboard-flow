import { useState, type FormEvent } from 'react'
import type { AuthApi } from '../api/authApi'
import { useAction } from '../hooks/useAction'

const MIN_PASSWORD = 8 // the server checks this too

interface Props {
  api: AuthApi
  onDone: () => void
  onCancel: () => void
}

export function ChangePassword({ api, onDone, onCancel }: Props) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const { busy, error, run } = useAction()

  function submit(event: FormEvent) {
    event.preventDefault()
    void run(async () => {
      await api.changePassword(current, next)
      onDone()
    })
  }

  return (
    <section>
      <h2>Change password</h2>
      <form onSubmit={submit}>
        <label>
          Current password
          <input type="password" required autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} />
        </label>
        <label>
          New password
          <input type="password" required minLength={MIN_PASSWORD} autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />
        </label>
        <button disabled={busy}>Save password</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}

export function ResetPassword({ api, onDone, onCancel }: Props) {
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [next, setNext] = useState('')
  const { busy, error, run } = useAction()

  function submit(event: FormEvent) {
    event.preventDefault()
    void run(async () => {
      await api.resetPassword(email, code, next)
      onDone()
    })
  }

  return (
    <section>
      <h2>Reset password</h2>
      <p>Ask your administrator for a reset code.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Reset code
          <input required autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value)} />
        </label>
        <label>
          New password
          <input type="password" required minLength={MIN_PASSWORD} autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />
        </label>
        <button disabled={busy}>Set new password</button>
        <button type="button" onClick={onCancel}>Back to sign in</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}
