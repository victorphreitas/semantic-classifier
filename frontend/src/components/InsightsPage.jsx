// InsightsPage.jsx
// Phase 3 primary screen: "Ações desta semana" + "Explorar" tab.
// Executives open this before 7am on mobile — mobile-first layout.

import { useState, useEffect } from 'react'
import axios from 'axios'
import { Sparkles, Map, ShieldCheck, RefreshCw, AlertTriangle } from 'lucide-react'
import ActionItemCard from './ActionItemCard'
import ExplorePage from './ExplorePage'

// ── Trust strip ──────────────────────────────────────────────────────────────
function TrustStrip({ ratio, isDemo }) {
  const pct = Math.round((ratio ?? 0.97) * 100)
  return (
    <div className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-100 dark:border-emerald-900/50">
      <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400 flex-shrink-0" />
      <p className="text-xs text-emerald-700 dark:text-emerald-300 font-medium">
        <span className="font-bold">{pct}%</span> das classificações confirmadas pela sua equipe
        {isDemo && <span className="ml-1 text-[10px] text-emerald-500 dark:text-emerald-500 opacity-70">(demo)</span>}
      </p>
    </div>
  )
}

// ── Empty state ───────────────────────────────────────────────────────────────
function EmptyActions() {
  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-6 py-12 text-center">
      <div className="mx-auto h-10 w-10 rounded-xl bg-violet-50 dark:bg-violet-950/40 flex items-center justify-center mb-3">
        <Sparkles className="h-5 w-5 text-violet-500" />
      </div>
      <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">
        Nenhuma anomalia detectada esta semana
      </p>
      <p className="text-xs text-slate-400 dark:text-slate-500 mt-1 max-w-xs mx-auto">
        O sistema analisa os dados diariamente às 2h. Faça upload de reclamações para começar.
      </p>
    </div>
  )
}

// ── Skeleton loader ───────────────────────────────────────────────────────────
function ActionSkeleton() {
  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden">
      <div className="h-9 bg-slate-100 dark:bg-slate-800 animate-pulse" />
      <div className="p-4 space-y-2">
        <div className="h-4 bg-slate-100 dark:bg-slate-800 rounded animate-pulse w-4/5" />
        <div className="h-3 bg-slate-100 dark:bg-slate-800 rounded animate-pulse w-2/5" />
        <div className="flex gap-2 pt-1">
          <div className="h-6 w-28 bg-slate-100 dark:bg-slate-800 rounded-lg animate-pulse" />
          <div className="h-6 w-32 bg-slate-100 dark:bg-slate-800 rounded-lg animate-pulse" />
        </div>
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────────────────────────────

export default function InsightsPage({ isDarkMode }) {
  const [tab,     setTab]     = useState('acoes')   // 'acoes' | 'explorar'
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(false)

  async function load() {
    setLoading(true)
    setError(false)
    try {
      const { data: res } = await axios.get('/api/insights/weekly')
      setData(res)
    } catch {
      setError(true)
      setData(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const actions   = data?.actions ?? []
  const trustRatio = data?.trust_ratio ?? 0.97
  const isDemo    = data?.is_demo ?? true

  return (
    <div className="max-w-2xl w-full mx-auto px-4 py-6 space-y-5">

      {/* ── Page header ──────────────────────────────────────── */}
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 mb-0.5">
            <Sparkles className="h-4 w-4 text-violet-500" />
            <h1 className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-50">
              Insights
            </h1>
            {isDemo && (
              <span className="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wide bg-amber-100 dark:bg-amber-900/40 text-amber-700 dark:text-amber-400">
                Demo
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {new Date().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })}
          </p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="flex-shrink-0 p-2 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors disabled:opacity-40"
        >
          <RefreshCw className={['h-3.5 w-3.5', loading ? 'animate-spin' : ''].join(' ')} />
        </button>
      </div>

      {/* ── Trust strip ─────────────────────────────────────── */}
      <TrustStrip ratio={trustRatio} isDemo={isDemo} />

      {/* ── Tab switcher ────────────────────────────────────── */}
      <div className="flex gap-1 p-1 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
        <TabBtn
          active={tab === 'acoes'}
          onClick={() => setTab('acoes')}
          icon={<AlertTriangle className="h-3.5 w-3.5" />}
          label="Ações desta semana"
          count={loading ? null : actions.length}
        />
        <TabBtn
          active={tab === 'explorar'}
          onClick={() => setTab('explorar')}
          icon={<Map className="h-3.5 w-3.5" />}
          label="Explorar"
        />
      </div>

      {/* ── Ações tab ───────────────────────────────────────── */}
      {tab === 'acoes' && (
        <div className="space-y-3">
          {loading ? (
            <>
              <ActionSkeleton />
              <ActionSkeleton />
              <ActionSkeleton />
            </>
          ) : error ? (
            <div className="rounded-2xl border border-rose-200 dark:border-rose-900/60 bg-rose-50 dark:bg-rose-950/30 px-5 py-4 text-sm text-rose-700 dark:text-rose-400">
              Não foi possível carregar os dados. Verifique a conexão com o servidor.
            </div>
          ) : actions.length === 0 ? (
            <EmptyActions />
          ) : (
            actions.map((action, i) => (
              <ActionItemCard key={action.id} action={action} rank={i + 1} />
            ))
          )}
        </div>
      )}

      {/* ── Explorar tab ────────────────────────────────────── */}
      {tab === 'explorar' && (
        <ExplorePage isDarkMode={isDarkMode} />
      )}
    </div>
  )
}

// ── Tab button ────────────────────────────────────────────────────────────────
function TabBtn({ active, onClick, icon, label, count }) {
  return (
    <button
      onClick={onClick}
      className={[
        'flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold transition-all duration-150',
        active
          ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-50 shadow-sm'
          : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300',
      ].join(' ')}
    >
      {icon}
      <span>{label}</span>
      {count != null && count > 0 && (
        <span className={[
          'flex items-center justify-center h-4 min-w-4 px-1 rounded-full text-[9px] font-bold',
          active
            ? 'bg-rose-500 text-white'
            : 'bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-400',
        ].join(' ')}>
          {count}
        </span>
      )}
    </button>
  )
}
