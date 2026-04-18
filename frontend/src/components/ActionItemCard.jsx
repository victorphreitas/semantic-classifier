// ActionItemCard.jsx
// Ranked action item card for the "Ações desta semana" primary view.
// Shows one Portuguese action sentence + three CTA buttons.

import { useState } from 'react'
import { Search, UserPlus, CheckCircle2, ChevronUp, AlertTriangle } from 'lucide-react'
import EvidencePanel from './EvidencePanel'

const RANK_COLORS = [
  'from-rose-500 to-pink-600',
  'from-amber-500 to-orange-600',
  'from-violet-500 to-purple-600',
  'from-blue-500 to-cyan-600',
  'from-emerald-500 to-teal-600',
]

export default function ActionItemCard({ action, rank }) {
  const [evidenceOpen,  setEvidenceOpen]  = useState(false)
  const [assigned,      setAssigned]      = useState(false)
  const [resolved,      setResolved]      = useState(false)

  const gradient = RANK_COLORS[(rank - 1) % RANK_COLORS.length]

  if (resolved) {
    return (
      <div className="rounded-2xl border border-emerald-200 dark:border-emerald-900/60 bg-emerald-50 dark:bg-emerald-950/30 px-5 py-4 flex items-center gap-3 opacity-60">
        <CheckCircle2 className="h-5 w-5 text-emerald-500 flex-shrink-0" />
        <p className="text-sm text-emerald-700 dark:text-emerald-400 line-through">
          {action.sentence}
        </p>
      </div>
    )
  }

  return (
    <>
      <div className="group rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm hover:shadow-md transition-shadow">

        {/* Rank stripe + category label */}
        <div className={`flex items-center gap-3 px-4 py-2.5 bg-gradient-to-r ${gradient}`}>
          <span className="text-[11px] font-black text-white/80 tabular-nums leading-none w-4 text-right flex-shrink-0">
            #{rank}
          </span>
          <span className="text-[11px] font-semibold text-white truncate">
            {action.category_code}
          </span>
          <div className="ml-auto flex items-center gap-1.5">
            <ChevronUp className="h-3 w-3 text-white/70" />
            <span className="text-[10px] font-bold text-white/90">
              +{Math.round(action.percent_increase)}%
            </span>
          </div>
        </div>

        {/* Action sentence */}
        <div className="px-4 pt-3.5 pb-1">
          <p className="text-sm font-semibold text-slate-800 dark:text-slate-100 leading-snug">
            {action.sentence}
          </p>
          <div className="flex items-center gap-3 mt-2">
            <Stat label="7 dias" value={action.vol_7d?.toLocaleString('pt-BR') ?? '—'} />
            <span className="text-slate-200 dark:text-slate-700">·</span>
            <Stat label="z-score" value={action.z_score?.toFixed(1) ?? '—'} highlight={action.z_score > 3} />
            {action.is_alertable && (
              <>
                <span className="text-slate-200 dark:text-slate-700">·</span>
                <span className="flex items-center gap-0.5 text-[10px] font-semibold text-amber-600 dark:text-amber-400">
                  <AlertTriangle className="h-2.5 w-2.5" />
                  Alerta ativo
                </span>
              </>
            )}
          </div>
        </div>

        {/* Action buttons */}
        <div className="px-4 pb-4 pt-3 flex flex-wrap gap-2">
          <ActionBtn
            icon={<Search className="h-3 w-3" />}
            label="Ver evidências"
            onClick={() => setEvidenceOpen(true)}
            variant="primary"
          />
          <ActionBtn
            icon={<UserPlus className="h-3 w-3" />}
            label={assigned ? 'Atribuído ✓' : 'Atribuir responsável'}
            onClick={() => setAssigned(true)}
            variant={assigned ? 'done' : 'secondary'}
          />
          <ActionBtn
            icon={<CheckCircle2 className="h-3 w-3" />}
            label="Marcar como resolvido"
            onClick={() => setResolved(true)}
            variant="ghost"
          />
        </div>
      </div>

      {/* Evidence slide-over */}
      {evidenceOpen && (
        <EvidencePanel action={action} onClose={() => setEvidenceOpen(false)} />
      )}
    </>
  )
}

function Stat({ label, value, highlight = false }) {
  return (
    <div className="flex items-baseline gap-1">
      <span className={[
        'text-xs font-bold tabular-nums',
        highlight ? 'text-rose-600 dark:text-rose-400' : 'text-slate-700 dark:text-slate-300',
      ].join(' ')}>
        {value}
      </span>
      <span className="text-[10px] text-slate-400 dark:text-slate-600">{label}</span>
    </div>
  )
}

function ActionBtn({ icon, label, onClick, variant }) {
  const styles = {
    primary:   'bg-indigo-600 hover:bg-indigo-500 text-white border-transparent',
    secondary: 'bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700',
    done:      'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-900/60 cursor-default',
    ghost:     'bg-transparent hover:bg-rose-50 dark:hover:bg-rose-950/30 text-slate-500 dark:text-slate-500 hover:text-rose-600 dark:hover:text-rose-400 border-slate-200 dark:border-slate-800',
  }
  return (
    <button
      onClick={onClick}
      className={[
        'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-semibold border transition-colors',
        styles[variant],
      ].join(' ')}
    >
      {icon}
      {label}
    </button>
  )
}
