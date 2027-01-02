import { json, request } from './http'

export interface TargetField {
  name: string
  required: boolean
}

export interface Rejected {
  row: number
  problems: string[]
}

export interface Review {
  id: string
  status: 'waiting'
  suggestion: Record<string, { column: string; confidence: number }>
  columns: string[]
  ready: number
  rejected: Rejected[]
  problem: string | null
}

export interface Done {
  id: string
  status: 'done'
  created: number
  updated: number
  rejected: Rejected[]
}

export type ImportState = Review | Done | { id: string; status: 'retry' }

export interface Pending {
  id: string
  rows: number
  columns: string[]
}

export type Mapping = Record<string, string>

/** Components depend on this interface, not on fetch, so tests can pass a fake. */
export interface ImportApi {
  fields(): Promise<TargetField[]>
  upload(csv: string): Promise<ImportState>
  pending(): Promise<Pending[]>
  open(id: string): Promise<ImportState>
  confirm(id: string, mapping: Mapping): Promise<ImportState>
}

export const httpImportApi: ImportApi = {
  fields: () => request('/fields'),
  upload: (csv) => request('/imports', { method: 'POST', headers: { 'content-type': 'text/csv' }, body: csv }),
  pending: () => request('/imports'),
  open: (id) => request(`/imports/${id}`),
  confirm: (id, mapping) => request(`/imports/${id}/mapping`, json(mapping)),
}
