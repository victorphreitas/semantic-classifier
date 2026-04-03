// Charts.jsx
// Renders three Recharts visualizations:
//   - BarChart:        Top 10 identified categories
//   - PieChart donut:  Confidence distribution (High / Medium / Low)
//   - BarChart horiz:  Churn & Risk Exposure by executive risk tier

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
  High:   '#34d399',   // emerald-400
  Medium: '#fbbf24',   // amber-400
  Low:    '#f87171',   // red-400
}

const RISK_COLORS = {
  'Critical Churn Risk': '#ef4444',
  'Revenue Risk':        '#f97316',
  'CX Friction':         '#3b82f6',
  'Standard Inquiry':    '#64748b',
}

// Shared tooltip style — premium dark look in both light & dark mode
const TOOLTIP_STYLE = {
  backgroundColor: '#0f172a',
  border: '1px solid #1e293b',
  borderRadius: 8,
  fontSize: 12,
  color: '#e2e8f0',
  boxShadow: '0 4px 16px rgba(0,0,0,0.4)',
}

const AXIS_PROPS = {
  stroke: '#64748b',
  fontSize: 12,
  axisLine: false,
  tickLine: false,
}

export default function Charts({ dashboardData, isDarkMode }) {
  const barData  = dashboardData?.top_categories ?? []
  const riskData = dashboardData?.risk_distribution ?? []

  const confidenceDist = dashboardData?.confidence_distribution ?? {}
  const pieData = [
    { name: 'High',   value: confidenceDist.high   ?? 0, color: CONFIDENCE_COLORS.High   },
    { name: 'Medium', value: confidenceDist.medium ?? 0, color: CONFIDENCE_COLORS.Medium },
    { name: 'Low',    value: confidenceDist.low    ?? 0, color: CONFIDENCE_COLORS.Low    },
  ]

  const cardClass = 'bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6'
  const titleClass = 'text-sm font-semibold text-slate-700 dark:text-slate-200 mb-1'
  const subtitleClass = 'text-xs text-slate-400 dark:text-slate-500 mb-4'
  const labelColor = isDarkMode ? '#94a3b8' : '#64748b'

  return (
    <div className="space-y-6">
      {/* Row 1 — Top Categories + Confidence Donut */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Bar Chart — Top Categories */}
        <div className={cardClass}>
          <h2 className={titleClass}>Top Categories</h2>
          <p className={subtitleClass}>Volume by AI-assigned classification</p>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData} margin={{ top: 4, right: 8, left: 0, bottom: 64 }}>
                <XAxis
                  dataKey="category"
                  {...AXIS_PROPS}
                  tick={{ fontSize: 11, fill: labelColor }}
                  angle={-35}
                  textAnchor="end"
                  interval={0}
                />
                <YAxis
                  {...AXIS_PROPS}
                  tick={{ fontSize: 11, fill: labelColor }}
                  allowDecimals={false}
                />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  labelStyle={{ color: '#94a3b8', marginBottom: 4 }}
                  itemStyle={{ color: '#e2e8f0' }}
                  cursor={{ fill: isDarkMode ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.04)' }}
                />
                <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} maxBarSize={40} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Donut Chart — Confidence Distribution */}
        <div className={cardClass}>
          <h2 className={titleClass}>Confidence Distribution</h2>
          <p className={subtitleClass}>Semantic similarity score breakdown</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius="52%"
                  outerRadius="72%"
                  paddingAngle={3}
                  dataKey="value"
                  strokeWidth={0}
                >
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  labelStyle={{ color: '#94a3b8', marginBottom: 4 }}
                  itemStyle={{ color: '#e2e8f0' }}
                  formatter={(value, name) => [value.toLocaleString(), name]}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex justify-center gap-6 mt-3">
            {pieData.map((entry) => (
              <div key={entry.name} className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                <span className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: entry.color }} />
                <span>{entry.name}</span>
                <span className="font-medium text-slate-700 dark:text-slate-300">
                  {entry.value.toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Row 2 — Churn & Risk Exposure (full width) */}
      <div className={cardClass}>
        <h2 className={titleClass}>Churn &amp; Risk Exposure</h2>
        <p className={subtitleClass}>Executive risk stratification by ticket volume</p>
        <div className="h-52">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={riskData}
              layout="vertical"
              margin={{ top: 4, right: 48, left: 160, bottom: 4 }}
            >
              <XAxis
                type="number"
                {...AXIS_PROPS}
                tick={{ fontSize: 11, fill: labelColor }}
                allowDecimals={false}
              />
              <YAxis
                type="category"
                dataKey="tier"
                {...AXIS_PROPS}
                tick={{ fontSize: 12, fill: labelColor, fontWeight: 500 }}
                width={150}
              />
              <Tooltip
                contentStyle={TOOLTIP_STYLE}
                labelStyle={{ color: '#94a3b8', marginBottom: 4 }}
                itemStyle={{ color: '#e2e8f0' }}
                cursor={{ fill: isDarkMode ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.04)' }}
                formatter={(value) => [value.toLocaleString(), 'Tickets']}
              />
              <Bar dataKey="count" radius={[0, 4, 4, 0]} maxBarSize={28} isAnimationActive>
                {riskData.map((entry) => (
                  <Cell
                    key={entry.tier}
                    fill={RISK_COLORS[entry.tier] ?? RISK_COLORS['Standard Inquiry']}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="flex flex-wrap gap-5 mt-4 justify-center">
          {Object.entries(RISK_COLORS).map(([label, color]) => (
            <div key={label} className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: color }} />
              {label}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
