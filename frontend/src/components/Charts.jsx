// Charts.jsx
// Renders two Recharts visualizations:
//   - BarChart: Top 10 identified categories/issues
//   - PieChart (donut): Confidence distribution (High / Medium / Low)

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts'

const CONFIDENCE_COLORS = {
  High: '#22c55e',
  Medium: '#eab308',
  Low: '#ef4444',
}

export default function Charts({ dashboardData }) {
  const barData = dashboardData?.top_categories ?? []

  const confidenceDist = dashboardData?.confidence_distribution ?? {}
  const pieData = [
    { name: 'High', value: confidenceDist.high ?? 0, color: CONFIDENCE_COLORS.High },
    { name: 'Medium', value: confidenceDist.medium ?? 0, color: CONFIDENCE_COLORS.Medium },
    { name: 'Low', value: confidenceDist.low ?? 0, color: CONFIDENCE_COLORS.Low },
  ]

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
      {/* Bar Chart — Top Categories */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Top Categories</h2>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={barData} margin={{ top: 4, right: 16, left: 0, bottom: 60 }}>
              <XAxis
                dataKey="category"
                tick={{ fontSize: 11, fill: '#6b7280' }}
                angle={-35}
                textAnchor="end"
                interval={0}
              />
              <YAxis tick={{ fontSize: 11, fill: '#6b7280' }} allowDecimals={false} />
              <Tooltip
                contentStyle={{ fontSize: 12, borderRadius: 8 }}
                cursor={{ fill: '#f3f4f6' }}
              />
              <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Donut Chart — Confidence Distribution */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">Confidence Distribution</h2>
        <div className="h-80 flex items-center justify-center">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius="55%"
                outerRadius="75%"
                paddingAngle={3}
                dataKey="value"
              >
                {pieData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ fontSize: 12, borderRadius: 8 }}
                formatter={(value, name) => [value.toLocaleString(), name]}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="flex justify-center gap-6 mt-2">
          {pieData.map((entry) => (
            <div key={entry.name} className="flex items-center gap-1.5 text-xs text-gray-600">
              <span
                className="inline-block h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: entry.color }}
              />
              {entry.name}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
