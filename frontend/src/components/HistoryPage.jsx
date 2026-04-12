// HistoryPage.jsx
// List of all past analysis runs. Pre-seeded with 3 demo batches on first load.
// Each row shows: date, filename, records, automation rate, critical churn, actions.

import { FileSpreadsheet, Eye, Download, Clock, TrendingUp } from 'lucide-react'

function AutomationBadge({ rate }) {
  const pct = (rate * 100).toFixed(1)
  const color = rate >= 0.85
    ? 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800/50'
    : rate >= 0.75
      ? 'bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-800/50'
      : 'bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-400 border-red-200 dark:border-red-800/50'
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${color}`}>
      <TrendingUp className="h-3 w-3" />
      {pct}%
    </span>
  )
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export default function HistoryPage({ history, onViewAnalysis }) {
  const criticalCount = (item) =>
    item.risk_distribution?.find(r => r.tier === 'Critical Churn Risk')?.count ?? 0

  return (
    <div className="max-w-6xl mx-auto px-6 py-8">

      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Analysis History
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {history.length} batch{history.length !== 1 ? 'es' : ''} processed
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-400 dark:text-slate-500">
          <Clock className="h-3.5 w-3.5" />
          Newest first
        </div>
      </div>

      {/* Table */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
              <th className="text-left px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                Date
              </th>
              <th className="text-left px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                File
              </th>
              <th className="text-right px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                Records
              </th>
              <th className="text-center px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                Automation
              </th>
              <th className="text-right px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                Critical Churn
              </th>
              <th className="text-right px-6 py-3.5 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-50 dark:divide-slate-800/60">
            {history.map((item, idx) => (
              <tr
                key={item.id ?? idx}
                className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors duration-75"
              >
                {/* Date */}
                <td className="px-6 py-4 text-slate-500 dark:text-slate-400 text-sm whitespace-nowrap">
                  {formatDate(item.date)}
                </td>

                {/* Filename */}
                <td className="px-6 py-4">
                  <div className="flex items-center gap-2.5">
                    <div className="flex items-center justify-center h-7 w-7 rounded-md bg-emerald-50 dark:bg-emerald-950/50 flex-shrink-0">
                      <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                    </div>
                    <span className="font-medium text-slate-700 dark:text-slate-200 text-sm truncate max-w-[180px]" title={item.filename}>
                      {item.filename ?? 'Unknown file'}
                    </span>
                    {item.download_token === null && (
                      <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 uppercase tracking-wide flex-shrink-0">
                        Demo
                      </span>
                    )}
                  </div>
                </td>

                {/* Records */}
                <td className="px-6 py-4 text-right font-semibold text-slate-800 dark:text-slate-100 tabular-nums">
                  {(item.total_records ?? 0).toLocaleString()}
                </td>

                {/* Automation */}
                <td className="px-6 py-4 text-center">
                  <AutomationBadge rate={item.automation_rate ?? 0} />
                </td>

                {/* Critical churn */}
                <td className="px-6 py-4 text-right tabular-nums">
                  <span className="font-semibold text-red-600 dark:text-red-400">
                    {criticalCount(item).toLocaleString()}
                  </span>
                </td>

                {/* Actions */}
                <td className="px-6 py-4">
                  <div className="flex items-center justify-end gap-2">
                    <button
                      onClick={() => onViewAnalysis(item)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      View
                    </button>
                    {item.download_token ? (
                      <a
                        href={`/api/download/${item.download_token}`}
                        download
                      >
                        <button className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 dark:border-indigo-800/50 bg-indigo-50 dark:bg-indigo-950/50 px-3 py-1.5 text-xs font-medium text-indigo-700 dark:text-indigo-300 hover:bg-indigo-100 dark:hover:bg-indigo-950 transition-colors">
                          <Download className="h-3.5 w-3.5" />
                          Export
                        </button>
                      </a>
                    ) : (
                      <button
                        disabled
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-100 dark:border-slate-800 px-3 py-1.5 text-xs font-medium text-slate-300 dark:text-slate-600 cursor-not-allowed"
                        title="Export not available for demo data"
                      >
                        <Download className="h-3.5 w-3.5" />
                        Export
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {history.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Clock className="h-8 w-8 text-slate-300 dark:text-slate-700 mb-3" />
            <p className="text-sm font-medium text-slate-500 dark:text-slate-400">No analyses yet</p>
            <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
              Upload your first file to get started
            </p>
          </div>
        )}
      </div>

      {/* Summary row */}
      {history.length > 0 && (
        <div className="mt-4 flex items-center justify-between text-xs text-slate-400 dark:text-slate-500 px-1">
          <span>
            Total: {history.reduce((s, h) => s + (h.total_records ?? 0), 0).toLocaleString()} records across all batches
          </span>
          <span>
            Avg automation: {(history.reduce((s, h) => s + (h.automation_rate ?? 0), 0) / history.length * 100).toFixed(1)}%
          </span>
        </div>
      )}
    </div>
  )
}
