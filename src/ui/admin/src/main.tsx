import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { uiText } from './app/ui-text/formatUiText'

document.title = uiText('adminDocumentTitle')

const rootElement = document.getElementById('veratag-admin-root')

if (rootElement !== null) {
  createRoot(rootElement).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
}
