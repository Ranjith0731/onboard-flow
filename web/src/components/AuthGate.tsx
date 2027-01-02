import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import type { AuthApi, User } from '../api/authApi'
import { useAction } from '../hooks/useAction'

interface Props {
  api: AuthApi
  children: (user: User) => ReactNode
}

/** Shows the sign-in form until someone is signed in, then shows the app for that user. */
export function AuthGate({ api, children }: Props) {
  const [user, setUser] = useState<User | null>()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { busy, error, run } = useAction()

  useEffect(() => {
    api.onSignedOut(() => setUser(null))
    void api.current().then(setUser)
  }, [api])

  if (user === undefined) return <main>Loading…</main>

  if (user) {
    return (
      <>
        <header>
          <span>{user.email} ({user.role})</span>
          <button onClick={() => void run(async () => { await api.logout(); setUser(null) })}>Sign out</button>
        </header>
        {children(user)}
      </>
    )
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    void run(async () => {
      setUser(await api.login(email, password))
      setPassword('')
    })
  }

  return (
    <main>
      <section>
        <h2>Sign in</h2>
        <form onSubmit={submit}>
          <label>
            Email
            <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label>
            Password
            <input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          <button disabled={busy}>Sign in</button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
      </section>
    </main>
  )
}
