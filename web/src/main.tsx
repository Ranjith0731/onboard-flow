import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { httpAuthApi } from './api/authApi'
import { httpImportApi } from './api/importApi'
import { App } from './App'
import { AuthGate } from './components/AuthGate'
import './styles.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AuthGate api={httpAuthApi}>{() => <App api={httpImportApi} />}</AuthGate>
  </StrictMode>,
)
