// KPICards.jsx
// Renders the executive KPI row on the dashboard:
//   - Total Records Processed
//   - Automation Rate (% classified with > 80% confidence)
//   - Exceptions (% requiring human review)

export default function KPICards({ dashboardData }) {
  const totalRecords = (dashboardData?.total_records ?? 0).toLocaleString()
  const automationRate = ((dashboardData?.automation_rate ?? 0) * 100).toFixed(1) + '%'
  const exceptionRate = ((dashboardData?.exception_rate ?? 0) * 100).toFixed(1) + '%'

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
          Total Records
        </p>
        <p className="text-4xl font-bold text-gray-900">{totalRecords}</p>
        <p className="text-sm text-gray-500 mt-1">processed in this upload</p>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
          Automation Rate
        </p>
        <p className="text-4xl font-bold text-green-600">{automationRate}</p>
        <p className="text-sm text-gray-500 mt-1">classified at high confidence</p>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">
          Exceptions
        </p>
        <p className="text-4xl font-bold text-yellow-500">{exceptionRate}</p>
        <p className="text-sm text-gray-500 mt-1">require human review</p>
      </div>
    </div>
  )
}
