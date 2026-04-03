// DataTable.jsx
// Renders the paginated data preview table:
//   Columns: Original Text | AI Categorization | Confidence Score
//   Confidence badges: Green (High ≥ 0.80) | Yellow (Medium 0.70–0.79) | Red (Review < 0.70)

function ConfidenceBadge({ score }) {
  let classes, label
  if (score >= 0.8) {
    classes = 'bg-green-100 text-green-800'
    label = 'High'
  } else if (score >= 0.7) {
    classes = 'bg-yellow-100 text-yellow-800'
    label = 'Medium'
  } else {
    classes = 'bg-red-100 text-red-800'
    label = 'Review'
  }

  return (
    <div className="flex items-center gap-2">
      <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${classes}`}>
        {label}
      </span>
      <span className="text-gray-500 text-sm tabular-nums">{score.toFixed(2)}</span>
    </div>
  )
}

export default function DataTable({ dashboardData }) {
  const rows = dashboardData?.preview ?? []

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-100">
        <h2 className="text-sm font-semibold text-gray-700">Data Preview</h2>
        <p className="text-xs text-gray-400 mt-0.5">{rows.length} records shown</p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-wider text-gray-500 w-1/2">
                Original Text
              </th>
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-wider text-gray-500">
                AI Category
              </th>
              <th className="text-left px-6 py-3 text-xs font-semibold uppercase tracking-wider text-gray-500">
                Confidence
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {rows.map((row, idx) => (
              <tr key={idx} className="hover:bg-gray-50 transition-colors duration-75">
                <td className="px-6 py-4 text-gray-700 max-w-xs truncate" title={row.text}>
                  {row.text}
                </td>
                <td className="px-6 py-4 text-gray-900 font-medium">{row.category}</td>
                <td className="px-6 py-4">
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
