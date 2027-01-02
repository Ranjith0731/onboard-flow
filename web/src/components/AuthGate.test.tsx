import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import type { AuthApi } from '../api/authApi'
import { AuthGate } from './AuthGate'

afterEach(cleanup)

const api: AuthApi = {
  current: async () => null,
  login: async (email, password) => {
    if (password !== 'right') throw new Error('Wrong email or password')
    return { email, role: 'member' }
  },
  logout: async () => {},
  onSignedOut: () => {},
}

async function signIn(password: string) {
  render(<AuthGate api={api}>{(user) => <p>Welcome {user.email}</p>}</AuthGate>)
  fireEvent.change(await screen.findByLabelText('Email'), { target: { value: 'a@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: password } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
}

test('shows the app after sign in, and the form again after sign out', async () => {
  await signIn('right')
  expect(await screen.findByText('Welcome a@example.com')).toBeTruthy()
  fireEvent.click(screen.getByText('Sign out'))
  expect(await screen.findByLabelText('Password')).toBeTruthy()
})

test('explains a failed sign in', async () => {
  await signIn('wrong')
  expect((await screen.findByRole('alert')).textContent).toBe('Wrong email or password')
})
