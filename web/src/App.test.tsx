import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import type { ImportApi, Review } from './api/importApi'
import { App } from './App'

afterEach(cleanup)

const review: Review = {
  id: 'abc123456',
  status: 'waiting',
  suggestion: { customer_id: { column: 'Cust No', confidence: 0.9 } },
  columns: ['Cust No', 'Full Name'],
  ready: 1,
  rejected: [{ row: 4, problems: ['email: not an email address'] }],
  problem: null,
}

function fakeApi(overrides: Partial<ImportApi> = {}): ImportApi {
  return {
    fields: async () => [{ name: 'customer_id', required: true }, { name: 'name', required: true }],
    upload: async () => review,
    pending: async () => [{ id: review.id, rows: 2, columns: review.columns }],
    open: async () => review,
    confirm: async () => ({ id: review.id, status: 'done', created: 2, updated: 0, rejected: [] }),
    ...overrides,
  }
}

test('lets a person complete the mapping and load', async () => {
  const confirm = vi.fn(fakeApi().confirm)
  render(<App api={fakeApi({ confirm })} />)
  fireEvent.click(await screen.findByText(/Open import/))
  expect(await screen.findByText('email: not an email address')).toBeTruthy()
  fireEvent.change(screen.getByLabelText('name *'), { target: { value: 'Full Name' } })
  fireEvent.click(screen.getByText('Load into target'))
  expect(await screen.findByText('2 created, 0 updated, 0 rejected.')).toBeTruthy()
  expect(confirm).toHaveBeenCalledWith(review.id, { customer_id: 'Cust No', name: 'Full Name' })
})

test('offers a retry when the target system fails', async () => {
  let failed = false
  const api = fakeApi({
    open: async () => (failed ? { id: review.id, status: 'retry' } : review),
    confirm: async () => {
      failed = true
      throw new Error('The target system cannot be reached')
    },
  })
  render(<App api={api} />)
  fireEvent.click(await screen.findByText(/Open import/))
  fireEvent.change(await screen.findByLabelText('name *'), { target: { value: 'Full Name' } })
  fireEvent.click(screen.getByText('Load into target'))
  expect(await screen.findByText('Try loading again')).toBeTruthy()
  expect(screen.getByRole('alert').textContent).toContain('cannot be reached')
})
