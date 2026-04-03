// ExecutiveWarRoom.jsx
// Module 5 — Multi-Agent Executive Strategy Board
// Sends ML output to GPT-4o-mini; renders three C-suite directives as terminal cards.

import { useState } from 'react'
import axios from 'axios'
import { Users, Server, Landmark, Zap, Loader2, AlertTriangle } from 'lucide-react'

const AGENTS = [
  {
    key: 'retention_strategy',
    title: 'Chief Retention Officer',
    subtitle: 'Churn Prevention & Customer Communication',
    Icon: Users,
    gradient: 'from-rose-950/60 to-slate-900/80',
    border: 'border-rose-500/30',
    glow: 'shadow-rose-500/10',
    iconBg: 'bg-rose-500/10',
    iconColor: 'text-rose-400',
    badgeColor: 'text-rose-400 bg-rose-500/10 border-rose-500/20',
    accent: 'bg-rose-500',
    label: 'AGENT 01 — CRO',
  },
  {
    key: 'engineering_strategy',
    title: 'VP of Network Engineering',
    subtitle: 'Technical Root Causes & Outage Response',
    Icon: Server,
    gradient: 'from-blue-950/60 to-slate-900/80',
    border: 'border-blue-500/30',
    glow: 'shadow-blue-500/10',
    iconBg: 'bg-blue-500/10',
    iconColor: 'text-blue-400',
    badgeColor: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    accent: 'bg-blue-500',
    label: 'AGENT 02 — VPE',
  },
  {
    key: 'finance_strategy',
    title: 'Director of Regulatory & Finance',
    subtitle: 'Anatel Fines, SLA Breaches & Revenue Leaks',
    Icon: Landmark,
    gradient: 'from-emerald-950/60 to-slate-900/80',
    border: 'border-emerald-500/30',
    glow: 'shadow-emerald-500/10',
    iconBg: 'bg-emerald-500/10',
    iconColor: 'text-emerald-400',
    badgeColor: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
    accent: 'bg-emerald-500',
    label: 'AGENT 03 — DRF',
  },
]

export default function ExecutiveWarRoom({ dashboardData }) {
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [briefing, setBriefing] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')

  async function summonAgents() {
    setStatus('loading')
    setErrorMsg('')
    setBriefing(null)

    try {
      const payload = {
        total_records: dashboardData.total_records,
        automation_rate: dashboardData.automation_rate,
        risk_distribution: dashboardData.risk_distribution,
        top_categories: dashboardData.top_categories,
      }
      const { data } = await axios.post('http://localhost:8000/api/generate-briefing', payload)
      setBriefing(data)
      setStatus('success')
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || err.message || 'Unknown error')
      setStatus('error')
    }
  }

  return (
    <section className="rounded-xl border border-slate-700/50 bg-slate-900/50 backdrop-blur-sm overflow-hidden">
      {/* ── Header bar ─────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-700/50 bg-slate-800/40">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center h-8 w-8 rounded-lg bg-indigo-500/10 border border-indigo-500/20">
            <Zap className="h-4 w-4 text-indigo-400" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-100 tracking-tight">
              Multi-Agent Executive War Room
            </p>
            <p className="text-xs text-slate-500 font-mono">
              GPT-4o-mini · 3 autonomous C-suite agents · Anatel telemetry synthesis
            </p>
          </div>
        </div>

        <button
          onClick={summonAgents}
          disabled={status === 'loading'}
          className={[
            'relative inline-flex items-center gap-2 rounded-lg px-5 py-2.5 text-sm font-semibold transition-all duration-200',
            'border shadow-lg',
            status === 'loading'
              ? 'cursor-not-allowed border-indigo-500/30 bg-indigo-500/10 text-indigo-400'
              : [
                  'border-indigo-500/50 bg-indigo-600 text-white',
                  'hover:bg-indigo-500 hover:border-indigo-400 hover:shadow-indigo-500/25',
                  'active:bg-indigo-700',
                  'shadow-indigo-500/20',
                  // Glow pulse on idle
                  status === 'idle' ? 'animate-pulse-glow' : '',
                ].join(' '),
          ].join(' ')}
          style={
            status === 'idle'
              ? { boxShadow: '0 0 20px rgba(99,102,241,0.35), 0 0 8px rgba(99,102,241,0.2)' }
              : {}
          }
        >
          {status === 'loading' ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Zap className="h-4 w-4" />
          )}
          {status === 'loading' ? 'Synthesizing…' : 'Summon Multi-Agent Strategy Board'}
        </button>
      </div>

      {/* ── Loading state ───────────────────────────────────────── */}
      {status === 'loading' && (
        <div className="px-6 py-10 flex flex-col items-center gap-4">
          <div className="flex items-center gap-3 text-slate-400">
            <Loader2 className="h-5 w-5 animate-spin text-indigo-400" />
            <span className="text-sm font-mono tracking-wide">
              Agents synthesizing cross-functional telemetry...
            </span>
          </div>
          <div className="w-full max-w-md h-1 rounded-full bg-slate-800 overflow-hidden">
            <div className="h-full bg-indigo-500 rounded-full animate-loading-bar" />
          </div>
          <div className="flex gap-6 text-xs font-mono text-slate-600">
            <span className="text-rose-500/70">● CRO analyzing churn vectors</span>
            <span className="text-blue-500/70">● VPE mapping outage topology</span>
            <span className="text-emerald-500/70">● DRF auditing SLA exposure</span>
          </div>
        </div>
      )}

      {/* ── Error state ─────────────────────────────────────────── */}
      {status === 'error' && (
        <div className="m-6 rounded-lg border border-red-500/40 bg-red-950/30 p-5">
          <div className="flex items-start gap-3">
            <div className="flex-shrink-0 flex items-center justify-center h-8 w-8 rounded-lg bg-red-500/10 border border-red-500/30 mt-0.5">
              <AlertTriangle className="h-4 w-4 text-red-400" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-red-300 mb-1">Strategy Board Unavailable</p>
              <p className="text-xs font-mono text-red-400/80 break-words leading-relaxed">{errorMsg}</p>
            </div>
          </div>
          <div className="mt-4 flex justify-end">
            <button
              onClick={summonAgents}
              className="inline-flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-xs font-semibold text-red-300 hover:bg-red-500/20 transition-colors"
            >
              Retry
            </button>
          </div>
        </div>
      )}

      {/* ── Idle placeholder ────────────────────────────────────── */}
      {status === 'idle' && (
        <div className="px-6 py-8 flex flex-col items-center gap-2 text-center">
          <p className="text-sm text-slate-500">
            Activate the strategy board to generate AI-powered executive directives
          </p>
          <p className="text-xs font-mono text-slate-600">
            Powered by GPT-4o-mini · Based on current ML classification output
          </p>
        </div>
      )}

      {/* ── Briefing cards ──────────────────────────────────────── */}
      {status === 'success' && briefing && (
        <div className="p-6 grid grid-cols-1 md:grid-cols-3 gap-4">
          {AGENTS.map(({ key, title, subtitle, Icon, gradient, border, glow, iconBg, iconColor, badgeColor, accent, label }) => (
            <div
              key={key}
              className={[
                'relative rounded-xl border p-5 flex flex-col gap-4',
                `bg-gradient-to-br ${gradient}`,
                border,
                `shadow-xl ${glow}`,
                'backdrop-blur-sm',
              ].join(' ')}
            >
              {/* Accent top bar */}
              <div className={`absolute top-0 left-6 right-6 h-px ${accent} opacity-60 rounded-full`} />

              {/* Agent badge */}
              <div className="flex items-center justify-between">
                <span className={`text-[10px] font-mono font-semibold tracking-widest px-2 py-0.5 rounded border ${badgeColor}`}>
                  {label}
                </span>
                <div className={`flex items-center justify-center h-8 w-8 rounded-lg border ${iconBg} ${border}`}>
                  <Icon className={`h-4 w-4 ${iconColor}`} />
                </div>
              </div>

              {/* Title */}
              <div>
                <p className="text-sm font-semibold text-slate-100 leading-snug">{title}</p>
                <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>
              </div>

              {/* Directive */}
              <div className="flex-1 rounded-lg bg-slate-950/50 border border-slate-700/30 p-3">
                <p className="text-xs font-mono text-slate-300 leading-relaxed whitespace-pre-wrap">
                  {briefing[key] ?? 'No directive received for this agent.'}
                </p>
              </div>

              {/* Footer */}
              <div className="flex items-center gap-1.5">
                <div className={`h-1.5 w-1.5 rounded-full ${accent} animate-pulse`} />
                <span className="text-[10px] font-mono text-slate-600">DIRECTIVE ACTIVE</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
