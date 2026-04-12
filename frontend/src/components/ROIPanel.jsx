// ROIPanel.jsx
// Business value panel — translates ML metrics into dollar-denominated ROI.
// Shows labor cost savings, annual projection, and industry benchmark comparison.

import { TrendingUp, DollarSign, Target, Award } from 'lucide-react'

const HOURLY_RATE = 35          // USD per manual review hour
const INDUSTRY_AVG_RATE = 0.73  // 73% industry average automation rate

export default function ROIPanel({ dashboardData }) {
  const automationRate = dashboardData?.automation_rate ?? 0
  const hoursSaved     = dashboardData?.hours_saved ?? 0
  const totalRecords   = dashboardData?.total_records ?? 0

  const batchSavings   = Math.round(hoursSaved * HOURLY_RATE)
  const annualRunRate  = Math.round(batchSavings * 12)
  const isAbove        = automationRate > INDUSTRY_AVG_RATE
  const deltaPP        = ((automationRate - INDUSTRY_AVG_RATE) * 100).toFixed(1)

  function usd(n) {
    return n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })
  }

  const rows = [
    {
      Icon: DollarSign,
      label: 'Labor savings — this batch',
      value: usd(batchSavings),
      sub: `${hoursSaved.toFixed(1)} hrs × $${HOURLY_RATE}/hr`,
      color: 'text-emerald-600 dark:text-emerald-400',
      iconBg: 'bg-emerald-50 dark:bg-emerald-950/50',
      iconColor: 'text-emerald-600 dark:text-emerald-400',
    },
    {
      Icon: TrendingUp,
      label: 'Annual run-rate projection',
      value: usd(annualRunRate),
      sub: 'Extrapolated at current batch cadence',
      color: 'text-indigo-600 dark:text-indigo-300',
      iconBg: 'bg-indigo-50 dark:bg-indigo-950/50',
      iconColor: 'text-indigo-600 dark:text-indigo-400',
    },
    {
      Icon: Target,
      label: 'Records auto-classified',
      value: Math.round(totalRecords * automationRate).toLocaleString(),
      sub: `of ${totalRecords.toLocaleString()} total records`,
      color: 'text-slate-800 dark:text-slate-100',
      iconBg: 'bg-slate-100 dark:bg-slate-800',
      iconColor: 'text-slate-500 dark:text-slate-400',
    },
  ]

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6 flex flex-col gap-5">
      <div>
        <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200">Business Impact</h2>
        <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">Cost savings and efficiency metrics</p>
      </div>

      {/* Metric rows */}
      <div className="space-y-4">
        {rows.map(({ Icon, label, value, sub, color, iconBg, iconColor }) => (
          <div key={label} className="flex items-center gap-3">
            <div className={`flex items-center justify-center h-9 w-9 rounded-lg flex-shrink-0 ${iconBg}`}>
              <Icon className={`h-4 w-4 ${iconColor}`} />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-none mb-1">{label}</p>
              <p className={`text-lg font-bold leading-none ${color}`}>{value}</p>
              <p className="text-[10px] text-slate-400 dark:text-slate-600 mt-1">{sub}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Industry benchmark */}
      <div className={[
        'mt-auto rounded-lg border px-4 py-3 flex items-center gap-3',
        isAbove
          ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800/50'
          : 'bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800/50',
      ].join(' ')}>
        <Award className={`h-4 w-4 flex-shrink-0 ${isAbove ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-500 dark:text-amber-400'}`} />
        <div className="min-w-0">
          <p className={`text-xs font-semibold leading-none ${isAbove ? 'text-emerald-700 dark:text-emerald-300' : 'text-amber-700 dark:text-amber-300'}`}>
            {isAbove
              ? `${deltaPP}pp above industry average`
              : `${Math.abs(Number(deltaPP))}pp below industry average`
            }
          </p>
          <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-1">
            Industry avg: 73% · Your rate: {(automationRate * 100).toFixed(1)}%
          </p>
        </div>
      </div>
    </div>
  )
}
