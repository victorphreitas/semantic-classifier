// App.jsx
// Root component — manages global app state (upload → loading → dashboard).
// Renders UploadZone or the full dashboard depending on state.

import { useState } from 'react'
import axios from 'axios'
import { Download } from 'lucide-react'
import './index.css'
import UploadZone from './components/UploadZone'
import KPICards from './components/KPICards'
import Charts from './components/Charts'
import DataTable from './components/DataTable'

export default function App() {
  const [appState, setAppState] = useState('idle')      // idle | uploading | processing | complete | error
  const [dashboardData, setDashboardData] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')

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
    <div className="min-h-screen bg-gray-50">
      {errorMessage && (
        <div className="bg-red-50 border-b border-red-200 px-6 py-3 text-red-700 text-sm">
          <strong>Error:</strong> {errorMessage}
        </div>
      )}

      {appState !== 'complete' && (
        <UploadZone onUpload={handleFileUpload} isLoading={isLoading} />
      )}

      {appState === 'complete' && dashboardData && (
        <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
          <KPICards dashboardData={dashboardData} />
          <Charts dashboardData={dashboardData} />

          <div className="flex justify-end">
            <a
              href={'http://localhost:8000/api/download/' + dashboardData.download_token}
              download
            >
              <button className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 active:bg-blue-800 transition-colors duration-150">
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
