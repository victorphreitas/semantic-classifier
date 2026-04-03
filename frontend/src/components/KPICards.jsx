// KPICards.jsx
// Renders the executive KPI row on the dashboard:
//   - Total Records Processed
//   - Automation Rate (% classified with > 80% confidence)
//   - Exceptions (% requiring human review)
//   - Est. Hours Saved (ROI metric — hero card)

export default function KPICards({ dashboardData }) {
  const totalRecords   = (dashboardData?.total_records ?? 0).toLocaleString()
  const automationRate = ((dashboardData?.automation_rate ?? 0) * 100).toFixed(1) + '%'
  const exceptionRate  = ((dashboardData?.exception_rate  ?? 0) * 100).toFixed(1) + '%'
  const hoursSaved     = (dashboardData?.hours_saved ?? 0).toLocaleString(undefined, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">

      {/* Total Records */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Total Records
        </p>
        <p className="text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
          {totalRecords}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          processed in this upload
        </p>
      </div>

      {/* Automation Rate */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Automation Rate
        </p>
        <p className="text-4xl font-bold tracking-tight text-emerald-600 dark:text-emerald-400">
          {automationRate}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          classified without human review
        </p>
      </div>

      {/* Exceptions */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Exceptions
        </p>
        <p className="text-4xl font-bold tracking-tight text-amber-500 dark:text-amber-400">
          {exceptionRate}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          require human review
        </p>
      </div>

      {/* Est. Hours Saved — Hero Card */}
      <div className="relative rounded-xl border border-indigo-200 dark:border-indigo-800 shadow-sm p-6 overflow-hidden bg-gradient-to-br from-indigo-50 to-white dark:from-indigo-950 dark:to-slate-900">
        {/* Subtle glow accent */}
        <div className="absolute -top-6 -right-6 h-24 w-24 rounded-full bg-indigo-400/10 dark:bg-indigo-500/10 blur-2xl pointer-events-none" />
        <p className="text-xs font-medium uppercase tracking-widest text-indigo-400 dark:text-indigo-400 mb-3">
          Est. Hours Saved
        </p>
        <p className="text-4xl font-bold tracking-tight text-indigo-600 dark:text-indigo-300">
          {hoursSaved}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          manual review hours eliminated
        </p>
      </div>

    </div>
  )
}
