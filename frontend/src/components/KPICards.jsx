// KPICards.jsx
// Executive KPI row with trend delta badges vs. the previous analysis batch.
// Cards: Total Records · Automation Rate · Exceptions · Est. Hours Saved

import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

function Delta({ current, previous, format, lowerIsBetter = false }) {
  if (previous == null) return null

  const diff = current - previous
  if (Math.abs(diff) < 0.001) {
    return (
      <span className="inline-flex items-center gap-0.5 text-[11px] font-medium text-slate-400 dark:text-slate-500">
        <Minus className="h-3 w-3" />
        No change
      </span>
    )
  }

  const positive = lowerIsBetter ? diff < 0 : diff > 0
  const color = positive
    ? 'text-emerald-600 dark:text-emerald-400'
    : 'text-red-500 dark:text-red-400'
  const Icon = diff > 0 ? TrendingUp : TrendingDown

  return (
    <span className={`inline-flex items-center gap-0.5 text-[11px] font-semibold ${color}`}>
      <Icon className="h-3 w-3" />
      {diff > 0 ? '+' : ''}{format(diff)} vs prev
    </span>
  )
}

export default function KPICards({ dashboardData, previousData }) {
  const totalRecords   = dashboardData?.total_records   ?? 0
  const automationRate = dashboardData?.automation_rate ?? 0
  const exceptionRate  = dashboardData?.exception_rate  ?? 0
  const hoursSaved     = dashboardData?.hours_saved     ?? 0

  const prevTotal      = previousData?.total_records   ?? null
  const prevAuto       = previousData?.automation_rate ?? null
  const prevException  = previousData?.exception_rate  ?? null
  const prevHours      = previousData?.hours_saved     ?? null

  const formatPP  = v => `${(v * 100).toFixed(1)}pp`
  const formatHrs = v => `${Math.abs(v).toFixed(1)}h`
  const formatK   = v => {
    const abs = Math.abs(v)
    return abs >= 1000 ? `${(v / 1000).toFixed(1)}k` : `${v > 0 ? '+' : ''}${Math.round(v)}`
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">

      {/* Total Records */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Total Records
        </p>
        <p className="text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
          {totalRecords.toLocaleString()}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          processed this batch
        </p>
        {prevTotal !== null && (
          <div className="mt-2">
            <Delta
              current={totalRecords}
              previous={prevTotal}
              format={formatK}
            />
          </div>
        )}
      </div>

      {/* Automation Rate */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Automation Rate
        </p>
        <p className="text-4xl font-bold tracking-tight text-emerald-600 dark:text-emerald-400">
          {(automationRate * 100).toFixed(1)}%
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          classified without human review
        </p>
        {prevAuto !== null && (
          <div className="mt-2">
            <Delta
              current={automationRate}
              previous={prevAuto}
              format={formatPP}
            />
          </div>
        )}
      </div>

      {/* Exceptions */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
        <p className="text-xs font-medium uppercase tracking-widest text-slate-400 dark:text-slate-500 mb-3">
          Exceptions
        </p>
        <p className="text-4xl font-bold tracking-tight text-amber-500 dark:text-amber-400">
          {(exceptionRate * 100).toFixed(1)}%
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          require human review
        </p>
        {prevException !== null && (
          <div className="mt-2">
            <Delta
              current={exceptionRate}
              previous={prevException}
              format={formatPP}
              lowerIsBetter
            />
          </div>
        )}
      </div>

      {/* Est. Hours Saved — Hero Card */}
      <div className="relative rounded-xl border border-indigo-200 dark:border-indigo-800 shadow-sm p-6 overflow-hidden bg-gradient-to-br from-indigo-50 to-white dark:from-indigo-950 dark:to-slate-900">
        <div className="absolute -top-6 -right-6 h-24 w-24 rounded-full bg-indigo-400/10 dark:bg-indigo-500/10 blur-2xl pointer-events-none" />
        <p className="text-xs font-medium uppercase tracking-widest text-indigo-400 mb-3">
          Est. Hours Saved
        </p>
        <p className="text-4xl font-bold tracking-tight text-indigo-600 dark:text-indigo-300">
          {hoursSaved.toLocaleString(undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 })}
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1.5">
          manual review hours eliminated
        </p>
        {prevHours !== null && (
          <div className="mt-2">
            <Delta
              current={hoursSaved}
              previous={prevHours}
              format={formatHrs}
            />
          </div>
        )}
      </div>

    </div>
  )
}
