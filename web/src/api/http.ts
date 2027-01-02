/** One place for calling the backend: adds the sign-in token and turns failures into readable errors. */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

const KEY = 'session-token'
let token = read()
let onSignedOut = () => {}

function read(): string {
  try {
    return sessionStorage.getItem(KEY) ?? ''
  } catch {
    return '' // storage can be blocked; the session then lasts until the page closes
  }
}

export function setToken(next: string) {
  token = next
  try {
    sessionStorage.setItem(KEY, next)
  } catch {
    // see read()
  }
}

export const hasToken = () => token !== ''

export function whenSignedOut(listener: () => void) {
  onSignedOut = listener
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (token) headers.set('authorization', `Bearer ${token}`)
  const response = await fetch(`/api${path}`, { ...init, headers })
  if (!response.ok) {
    if (response.status === 401 && token) {
      setToken('')
      onSignedOut()
    }
    const body = await response.json().catch(() => null)
    const detail = typeof body?.detail === 'string' ? body.detail : `Request failed (${response.status})`
    throw new ApiError(response.status, detail)
  }
  return response.json() as Promise<T>
}

export const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})
