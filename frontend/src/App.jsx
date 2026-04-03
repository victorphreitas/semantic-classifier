// App.jsx
// Root component — manages global app state (upload → loading → dashboard).
// Renders UploadZone or the full dashboard depending on state.

import { useState, useEffect } from 'react'
import axios from 'axios'
import { Download, Sun, Moon, BrainCircuit } from 'lucide-react'
import './index.css'
import UploadZone from './components/UploadZone'
import KPICards from './components/KPICards'
import Charts from './components/Charts'
import DataTable from './components/DataTable'
import ExecutiveWarRoom from './components/ExecutiveWarRoom'

export default function App() {
  const [appState, setAppState] = useState('idle')      // idle | uploading | processing | complete | error
  const [dashboardData, setDashboardData] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [isDarkMode, setIsDarkMode] = useState(true)

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [isDarkMode])

  async function handleFileUpload(file) {
    setAppState('uploading')
    setErrorMessage('')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await axios.post('http://localhost:8000/api/analyze', formData)
      setDashboardData(response.data)
      setAppState('complete')
    } catch (error) {
      const msg =
        error.response?.data?.error ||
        error.message ||
        'An unexpected error occurred.'
      setErrorMessage(msg)
      setAppState('error')
    }
  }

  const isLoading = appState === 'uploading' || appState === 'processing'

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-300">

      {/* ── Header ────────────────────────────────────────────── */}
      <header className="sticky top-0 z-50 border-b border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-950/80 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <BrainCircuit className="h-5 w-5 text-indigo-500" />
            <span className="text-sm font-semibold tracking-tight text-slate-800 dark:text-slate-100">
              Semantic AI Insights
            </span>
          </div>
          <button
            onClick={() => setIsDarkMode(!isDarkMode)}
            className="flex items-center justify-center h-8 w-8 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 transition-colors"
            aria-label="Toggle dark mode"
          >
            {isDarkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>

      {/* ── Error Banner ──────────────────────────────────────── */}
      {errorMessage && (
        <div className="border-b border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/50 px-6 py-3 text-red-700 dark:text-red-400 text-sm">
          <strong>Error:</strong> {errorMessage}
        </div>
      )}

      {/* ── Upload / Loading ──────────────────────────────────── */}
      {appState !== 'complete' && (
        <UploadZone onUpload={handleFileUpload} isLoading={isLoading} isDarkMode={isDarkMode} />
      )}

      {/* ── Dashboard ─────────────────────────────────────────── */}
      {appState === 'complete' && dashboardData && (
        <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
          <KPICards dashboardData={dashboardData} />
          <Charts dashboardData={dashboardData} isDarkMode={isDarkMode} />

          <ExecutiveWarRoom dashboardData={dashboardData} />

          <div className="flex justify-end">
            <a
              href={'http://localhost:8000/api/download/' + dashboardData.download_token}
              download
            >
              <button className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors duration-150">
                <Download className="h-4 w-4" />
                Download Processed Data
              </button>
            </a>
          </div>

          <DataTable dashboardData={dashboardData} />
        </div>
      )}
    </div>
  )
}
