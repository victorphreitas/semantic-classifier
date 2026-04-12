// TrendChart.jsx
// Area chart showing complaint volume trend across analysis batches over time.
// Data source: analysis history (newest-last order for left-to-right chronology).

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from 'recharts'

const TOOLTIP_STYLE = {
  backgroundColor: '#0f172a',
  border: '1px solid #1e293b',
  borderRadius: 8,
  fontSize: 12,
  color: '#e2e8f0',
  boxShadow: '0 4px 16px rgba(0,0,0,0.4)',
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('en-US', { month: 'short', year: '2-digit' })
}

export default function TrendChart({ history }) {
  // Build chart data from history (reverse = oldest first = left side of chart)
  const chartData = [...history]
    .filter(h => h.total_records > 0)
    .reverse()
    .map(item => {
      const criticalCount = item.risk_distribution?.find(r => r.tier === 'Critical Churn Risk')?.count ?? 0
      const automated = Math.round((item.total_records ?? 0) * (item.automation_rate ?? 0))
      return {
        label: item.filename ? item.filename.replace(/\.xlsx$/, '').replace(/_/g, ' ') : formatDate(item.date),
        date: item.date,
        total: item.total_records ?? 0,
        automated,
        critical: criticalCount,
        automationPct: Math.round((item.automation_rate ?? 0) * 100),
      }
    })

  if (chartData.length === 0) return null

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
      <div className="mb-4">
        <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200">Complaint Volume Trend</h2>
        <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">
          Batch-over-batch volume and critical churn exposure
        </p>
      </div>

      <div className="h-56">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="gradTotal" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor="#6366f1" stopOpacity={0.25} />
                <stop offset="95%" stopColor="#6366f1" stopOpacity={0.02} />
              </linearGradient>
              <linearGradient id="gradCritical" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor="#ef4444" stopOpacity={0.30} />
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0.02} />
              </linearGradient>
              <linearGradient id="gradAutomated" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor="#34d399" stopOpacity={0.20} />
                <stop offset="95%" stopColor="#34d399" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#1e293b"
              strokeOpacity={0.4}
              vertical={false}
            />
            <XAxis
              dataKey="label"
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 11, fill: '#64748b' }}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 11, fill: '#64748b' }}
              allowDecimals={false}
              tickFormatter={v => v >= 1000 ? `${(v / 1000).toFixed(0)}k` : v}
            />
            <Tooltip
              contentStyle={TOOLTIP_STYLE}
              labelStyle={{ color: '#94a3b8', marginBottom: 6, fontWeight: 600 }}
              itemStyle={{ color: '#e2e8f0' }}
              formatter={(value, name) => {
                const labels = {
                  total: 'Total records',
                  automated: 'Auto-classified',
                  critical: 'Critical churn',
                }
                return [value.toLocaleString(), labels[name] ?? name]
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: 11, paddingTop: 12 }}
              formatter={(value) => {
                const labels = { total: 'Total records', automated: 'Auto-classified', critical: 'Critical churn' }
                return <span style={{ color: '#94a3b8' }}>{labels[value] ?? value}</span>
              }}
            />
            <Area
              type="monotone"
              dataKey="total"
              stroke="#6366f1"
              strokeWidth={2}
              fill="url(#gradTotal)"
              dot={{ r: 3, fill: '#6366f1', strokeWidth: 0 }}
              activeDot={{ r: 5, fill: '#6366f1' }}
            />
            <Area
              type="monotone"
              dataKey="automated"
              stroke="#34d399"
              strokeWidth={2}
              fill="url(#gradAutomated)"
              dot={{ r: 3, fill: '#34d399', strokeWidth: 0 }}
              activeDot={{ r: 5, fill: '#34d399' }}
            />
            <Area
              type="monotone"
              dataKey="critical"
              stroke="#ef4444"
              strokeWidth={2}
              fill="url(#gradCritical)"
              dot={{ r: 3, fill: '#ef4444', strokeWidth: 0 }}
              activeDot={{ r: 5, fill: '#ef4444' }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
