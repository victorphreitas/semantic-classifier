// App.jsx
// Auris Intelligence — Enterprise Complaint Analytics Platform
// Shell component: sidebar routing, analysis history, dark mode, API orchestration.

import { useState, useEffect } from 'react'
import axios from 'axios'
import { Download } from 'lucide-react'
import './index.css'

import Sidebar          from './components/Sidebar'
import UploadZone       from './components/UploadZone'
import KPICards         from './components/KPICards'
import Charts           from './components/Charts'
import DataTable        from './components/DataTable'
import ExecutiveWarRoom from './components/ExecutiveWarRoom'
import TrendChart       from './components/TrendChart'
import AlertFeed        from './components/AlertFeed'
import ROIPanel         from './components/ROIPanel'
import HistoryPage      from './components/HistoryPage'
import SettingsPage     from './components/SettingsPage'
import InsightsPage     from './components/InsightsPage'

// ── Demo seed data (pre-populates history on first load) ──────────
const DEMO_HISTORY = [
  {
    id: 'demo-mar-2025',
    date: '2025-03-28',
    filename: 'Base_Marco_2025.xlsx',
    total_records: 10893,
    automation_rate: 0.893,
    exception_rate: 0.107,
    hours_saved: 544.7,
    top_categories: [
      { category: 'Cancelamento',          count: 1876 },
      { category: 'Inadimplência',          count: 1432 },
      { category: 'Quebra de Fidelização',  count: 987  },
      { category: 'Contestação de Fatura',  count: 876  },
      { category: 'CRC',                    count: 654  },
      { category: 'GRE',                    count: 521  },
      { category: 'Outbound',               count: 498  },
      { category: 'Price Up',               count: 387  },
      { category: 'Churn Pré Pago',         count: 312  },
      { category: 'Network Issue',          count: 276  },
    ],
    confidence_distribution: { high: 7625, medium: 1098, low: 1170 },
    risk_distribution: [
      { tier: 'Critical Churn Risk', count: 3175 },
      { tier: 'Revenue Risk',        count: 2364 },
      { tier: 'CX Friction',         count: 3268 },
      { tier: 'Standard Inquiry',    count: 2086 },
    ],
    preview: [],
    download_token: null,
  },
  {
    id: 'demo-feb-2025',
    date: '2025-02-24',
    filename: 'Base_Fevereiro_2025.xlsx',
    total_records: 12107,
    automation_rate: 0.861,
    exception_rate: 0.139,
    hours_saved: 520.6,
    top_categories: [
      { category: 'Cancelamento',          count: 1654 },
      { category: 'Inadimplência',          count: 1387 },
      { category: 'Quebra de Fidelização',  count: 1123 },
      { category: 'Contestação de Fatura',  count: 943  },
      { category: 'CRC',                    count: 732  },
      { category: 'GRE',                    count: 598  },
      { category: 'Outbound',               count: 554  },
      { category: 'Price Up',               count: 421  },
      { category: 'Churn Pré Pago',         count: 398  },
      { category: 'Network Issue',          count: 287  },
    ],
    confidence_distribution: { high: 7865, medium: 1558, low: 1684 },
    risk_distribution: [
      { tier: 'Critical Churn Risk', count: 3175 },
      { tier: 'Revenue Risk',        count: 2751 },
      { tier: 'CX Friction',         count: 3678 },
      { tier: 'Standard Inquiry',    count: 2503 },
    ],
    preview: [],
    download_token: null,
  },
  {
    id: 'demo-jan-2025',
    date: '2025-01-28',
    filename: 'Base_Janeiro_2025.xlsx',
    total_records: 8432,
    automation_rate: 0.840,
    exception_rate: 0.160,
    hours_saved: 354.1,
    top_categories: [
      { category: 'Cancelamento',          count: 1243 },
      { category: 'Inadimplência',          count: 987  },
      { category: 'Quebra de Fidelização',  count: 756  },
      { category: 'Contestação de Fatura',  count: 621  },
      { category: 'CRC',                    count: 498  },
      { category: 'GRE',                    count: 412  },
      { category: 'Outbound',               count: 387  },
      { category: 'Price Up',               count: 245  },
      { category: 'Churn Pré Pago',         count: 298  },
      { category: 'Network Issue',          count: 198  },
    ],
    confidence_distribution: { high: 5219, medium: 868, low: 1351 },
    risk_distribution: [
      { tier: 'Critical Churn Risk', count: 2297 },
      { tier: 'Revenue Risk',        count: 1855 },
      { tier: 'CX Friction',         count: 2697 },
      { tier: 'Standard Inquiry',    count: 1583 },
    ],
    preview: [],
    download_token: null,
  },
]

// ── Persistence helpers ───────────────────────────────────────────
const LS_KEY = 'auris_history_v1'

function loadHistory() {
  try {
    const raw = localStorage.getItem(LS_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed) && parsed.length > 0) return parsed
    }
  } catch {}
  return DEMO_HISTORY
}

function saveHistory(history) {
  try { localStorage.setItem(LS_KEY, JSON.stringify(history)) } catch {}
}

// ─────────────────────────────────────────────────────────────────
export default function App() {
  const [currentPage,    setCurrentPage]    = useState('overview')
  const [analysisHistory, setAnalysisHistory] = useState(loadHistory)
  const [dashboardData,  setDashboardData]  = useState(() => loadHistory()[0] ?? null)
  const [uploadState,    setUploadState]    = useState('idle')   // idle | uploading | error
  const [errorMessage,   setErrorMessage]   = useState('')
  const [isDarkMode,     setIsDarkMode]     = useState(true)

  // ── Dark mode ─────────────────────────────────────────────────
  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDarkMode)
  }, [isDarkMode])

  // ── File upload ───────────────────────────────────────────────
  async function handleFileUpload(file) {
    setUploadState('uploading')
    setErrorMessage('')

    const formData = new FormData()
    formData.append('file', file)

    try {
      const { data } = await axios.post('/api/analyze', formData)

      const newEntry = {
        id:       `run-${Date.now()}`,
        date:     new Date().toISOString().split('T')[0],
        filename: file.name,
        ...data,
      }

      const updated = [newEntry, ...analysisHistory]
      setAnalysisHistory(updated)
      saveHistory(updated)

      setDashboardData(newEntry)
      setUploadState('idle')
      setCurrentPage('overview')
    } catch (err) {
      setErrorMessage(err.response?.data?.error || err.message || 'An unexpected error occurred.')
      setUploadState('error')
    }
  }

  // ── History "View" ────────────────────────────────────────────
  function handleViewAnalysis(item) {
    setDashboardData(item)
    setCurrentPage('overview')
  }

  // ── Previous analysis (for delta comparisons) ─────────────────
  // Most recent history item that is NOT the currently displayed one.
  const currentId  = dashboardData?.id ?? null
  const prevData   = analysisHistory.find(h => h.id !== currentId) ?? null

  // ─────────────────────────────────────────────────────────────
  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-300">

      {/* ── Sidebar ────────────────────────────────────────────── */}
      <Sidebar
        currentPage={currentPage}
        onNavigate={setCurrentPage}
        isDarkMode={isDarkMode}
        onToggleDarkMode={() => setIsDarkMode(d => !d)}
      />

      {/* ── Main content area ──────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0 overflow-auto">

        {/* ── New Analysis page ──────────────────────────────── */}
        {currentPage === 'analyze' && (
          <div className="flex-1">
            {errorMessage && (
              <div className="border-b border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/50 px-6 py-3 text-red-700 dark:text-red-400 text-sm">
                <strong>Error:</strong> {errorMessage}
              </div>
            )}
            <UploadZone
              onUpload={handleFileUpload}
              isLoading={uploadState === 'uploading'}
            />
          </div>
        )}

        {/* ── Overview (dashboard) ───────────────────────────── */}
        {currentPage === 'overview' && (
          <>
            {dashboardData ? (
              <div className="max-w-7xl w-full mx-auto px-6 py-8 space-y-6">

                {/* Page title */}
                <div className="flex items-center justify-between">
                  <div>
                    <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
                      Overview
                    </h1>
                    <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
                      {dashboardData.filename ?? 'Latest analysis'} ·{' '}
                      {(dashboardData.total_records ?? 0).toLocaleString()} records
                    </p>
                  </div>
                  {dashboardData.download_token && (
                    <a
                      href={'/api/download/' + dashboardData.download_token}
                      download
                    >
                      <button className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors">
                        <Download className="h-4 w-4" />
                        Export
                      </button>
                    </a>
                  )}
                </div>

                {/* KPI Cards with trend deltas */}
                <KPICards dashboardData={dashboardData} previousData={prevData} />

                {/* Alert feed */}
                <AlertFeed dashboardData={dashboardData} previousData={prevData} />

                {/* Charts: top categories + confidence + risk tiers */}
                <Charts dashboardData={dashboardData} isDarkMode={isDarkMode} />

                {/* Trend chart + ROI panel */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <TrendChart history={analysisHistory} />
                  <ROIPanel   dashboardData={dashboardData} />
                </div>

                {/* Executive War Room */}
                <ExecutiveWarRoom dashboardData={dashboardData} />

                {/* Data preview table (only for real uploads with actual preview rows) */}
                {dashboardData.preview?.length > 0 && (
                  <DataTable dashboardData={dashboardData} />
                )}

              </div>
            ) : (
              /* Empty state */
              <div className="flex-1 flex flex-col items-center justify-center text-center px-6 py-20">
                <div className="h-12 w-12 rounded-xl bg-indigo-100 dark:bg-indigo-950 flex items-center justify-center mb-4">
                  <Download className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />
                </div>
                <h2 className="text-lg font-semibold text-slate-800 dark:text-slate-100">No analysis loaded</h2>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 max-w-xs">
                  Upload a complaint file to generate insights, or view a previous analysis from History.
                </p>
                <button
                  onClick={() => setCurrentPage('analyze')}
                  className="mt-6 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 transition-colors"
                >
                  Start New Analysis
                </button>
              </div>
            )}
          </>
        )}

        {/* ── History page ───────────────────────────────────── */}
        {currentPage === 'history' && (
          <HistoryPage
            history={analysisHistory}
            onViewAnalysis={handleViewAnalysis}
          />
        )}

        {/* ── Insights page ──────────────────────────────────── */}
        {currentPage === 'insights' && (
          <InsightsPage isDarkMode={isDarkMode} />
        )}

        {/* ── Settings page ──────────────────────────────────── */}
        {currentPage === 'settings' && <SettingsPage />}

      </div>
    </div>
  )
}
