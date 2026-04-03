// DataTable.jsx
// Renders the paginated data preview table:
//   Columns: Original Text | AI Categorization | Confidence Score
//   Confidence badges: Green (High ≥ 0.80) | Yellow (Medium 0.70–0.79) | Red (Review < 0.70)

function ConfidenceBadge({ score }) {
  let classes, label
  if (score >= 0.8) {
    classes = 'bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800'
    label = 'High'
  } else if (score >= 0.7) {
    classes = 'bg-amber-50 dark:bg-amber-950 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-800'
    label = 'Medium'
  } else {
    classes = 'bg-red-50 dark:bg-red-950 text-red-700 dark:text-red-400 border border-red-200 dark:border-red-900'
    label = 'Review'
  }

  return (
    <div className="flex items-center gap-2">
      <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${classes}`}>
        {label}
      </span>
      <span className="text-slate-400 dark:text-slate-500 text-xs tabular-nums">{score.toFixed(2)}</span>
    </div>
  )
}

export default function DataTable({ dashboardData }) {
  const rows = dashboardData?.preview ?? []

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-800">
        <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200">Data Preview</h2>
        <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">{rows.length} records shown</p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-100 dark:border-slate-800">
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500 w-1/2 bg-slate-50/50 dark:bg-slate-800/30">
                Original Text
              </th>
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500 bg-slate-50/50 dark:bg-slate-800/30">
                AI Category
              </th>
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500 bg-slate-50/50 dark:bg-slate-800/30">
                Confidence
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-50 dark:divide-slate-800/60">
            {rows.map((row, idx) => (
              <tr
                key={idx}
                className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors duration-75"
              >
                <td
                  className="px-6 py-3.5 text-slate-600 dark:text-slate-300 max-w-xs truncate text-sm"
                  title={row.text}
                >
                  {row.text}
                </td>
                <td className="px-6 py-3.5 text-slate-800 dark:text-slate-100 font-medium text-sm">
                  {row.category}
                </td>
                <td className="px-6 py-3.5">
                  <ConfidenceBadge score={row.score} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
