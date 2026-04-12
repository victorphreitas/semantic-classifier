// AlertFeed.jsx
// Auto-generated alerts comparing current analysis batch vs. previous batch.
// No API calls — all logic derived from data deltas in-browser.

import { AlertTriangle, TrendingUp, TrendingDown, CheckCircle2, Bell } from 'lucide-react'

function buildAlerts(current, previous) {
  if (!current) return []

  const alerts = []

  // ── Automation rate change ──────────────────────────────────────
  if (previous) {
    const delta = (current.automation_rate - previous.automation_rate) * 100
    if (Math.abs(delta) >= 1) {
      alerts.push({
        type: delta > 0 ? 'success' : 'warning',
        icon: delta > 0 ? TrendingUp : TrendingDown,
        message: `Automation rate ${delta > 0 ? 'improved' : 'dropped'} ${Math.abs(delta).toFixed(1)}pp vs. last batch`,
        sub: `${(previous.automation_rate * 100).toFixed(1)}% → ${(current.automation_rate * 100).toFixed(1)}%`,
      })
    }
  }

  // ── Critical churn volume ───────────────────────────────────────
  const critCurrent  = current.risk_distribution?.find(r => r.tier === 'Critical Churn Risk')?.count ?? 0
  const critPrevious = previous?.risk_distribution?.find(r => r.tier === 'Critical Churn Risk')?.count ?? 0

  if (critCurrent > 0) {
    const pct = current.total_records > 0 ? ((critCurrent / current.total_records) * 100).toFixed(1) : 0
    alerts.push({
      type: critCurrent > critPrevious ? 'critical' : 'info',
      icon: critCurrent > critPrevious ? AlertTriangle : Bell,
      message: `${critCurrent.toLocaleString()} critical churn-risk tickets detected`,
      sub: `${pct}% of total batch${previous ? (critCurrent > critPrevious ? ` · up ${critCurrent - critPrevious} vs. last` : ` · down ${critPrevious - critCurrent} vs. last`) : ''}`,
    })
  }

  // ── Top category spike ─────────────────────────────────────────
  if (previous && current.top_categories?.length && previous.top_categories?.length) {
    const prevMap = Object.fromEntries(previous.top_categories.map(c => [c.category, c.count]))
    for (const cat of current.top_categories.slice(0, 5)) {
      const prev = prevMap[cat.category]
      if (prev && prev > 0) {
        const change = ((cat.count - prev) / prev) * 100
        if (change >= 20) {
          alerts.push({
            type: 'warning',
            icon: AlertTriangle,
            message: `${cat.category} volume up ${change.toFixed(0)}% vs. last batch`,
            sub: `${prev.toLocaleString()} → ${cat.count.toLocaleString()} tickets`,
          })
          break // Only show the biggest spike
        }
      }
    }
  }

  // ── Exception rate check ────────────────────────────────────────
  const exceptionRate = current.exception_rate ?? 0
  if (exceptionRate > 0.15) {
    alerts.push({
      type: 'warning',
      icon: AlertTriangle,
      message: `${(exceptionRate * 100).toFixed(1)}% of records require human review`,
      sub: `${Math.round((current.total_records ?? 0) * exceptionRate).toLocaleString()} tickets flagged above threshold`,
    })
  } else if (exceptionRate <= 0.10) {
    alerts.push({
      type: 'success',
      icon: CheckCircle2,
      message: `Exception rate within target — ${(exceptionRate * 100).toFixed(1)}% flagged`,
      sub: 'Below 10% threshold — model performing well on this dataset',
    })
  }

  return alerts.slice(0, 4)
}

const TYPE_STYLES = {
  critical: {
    wrap:  'bg-red-50    dark:bg-red-950/30    border-red-200    dark:border-red-800/50',
    icon:  'text-red-600    dark:text-red-400',
    title: 'text-red-800    dark:text-red-200',
    sub:   'text-red-600/70 dark:text-red-400/70',
  },
  warning: {
    wrap:  'bg-amber-50  dark:bg-amber-950/30  border-amber-200  dark:border-amber-800/50',
    icon:  'text-amber-600  dark:text-amber-400',
    title: 'text-amber-800  dark:text-amber-200',
    sub:   'text-amber-600/70 dark:text-amber-400/70',
  },
  success: {
    wrap:  'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-200 dark:border-emerald-800/50',
    icon:  'text-emerald-600 dark:text-emerald-400',
    title: 'text-emerald-800 dark:text-emerald-200',
    sub:   'text-emerald-600/70 dark:text-emerald-400/70',
  },
  info: {
    wrap:  'bg-blue-50   dark:bg-blue-950/30   border-blue-200   dark:border-blue-800/50',
    icon:  'text-blue-600   dark:text-blue-400',
    title: 'text-blue-800   dark:text-blue-200',
    sub:   'text-blue-600/70 dark:text-blue-400/70',
  },
}

export default function AlertFeed({ dashboardData, previousData }) {
  const alerts = buildAlerts(dashboardData, previousData)

  if (alerts.length === 0) return null

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 mb-1">
        <Bell className="h-3.5 w-3.5 text-slate-400 dark:text-slate-500" />
        <p className="text-xs font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-500">
          Batch Alerts
        </p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {alerts.map((alert, i) => {
          const s = TYPE_STYLES[alert.type] ?? TYPE_STYLES.info
          const Icon = alert.icon
          return (
            <div
              key={i}
              className={`flex items-start gap-3 rounded-xl border px-4 py-3 ${s.wrap}`}
            >
              <Icon className={`h-4 w-4 flex-shrink-0 mt-0.5 ${s.icon}`} />
              <div className="min-w-0">
                <p className={`text-xs font-semibold leading-snug ${s.title}`}>
                  {alert.message}
                </p>
                <p className={`text-[10px] mt-1 leading-snug ${s.sub}`}>
                  {alert.sub}
                </p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
