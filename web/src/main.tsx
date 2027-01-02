import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { httpImportApi } from './api/importApi'
import { App } from './App'
import './styles.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App api={httpImportApi} />
  </StrictMode>,
)
