// App.jsx
// Root component — manages global app state (upload → loading → dashboard).
// Renders UploadZone or the full dashboard depending on state.

import './index.css'
import UploadZone from './components/UploadZone'
import KPICards from './components/KPICards'
import Charts from './components/Charts'
import DataTable from './components/DataTable'

export default function App() {
  return (
    <div>
      {/* TODO: Phase 3 — implement view-state machine (upload | loading | dashboard) */}
      <UploadZone />
      <KPICards />
      <Charts />
      <DataTable />
    </div>
  )
}
