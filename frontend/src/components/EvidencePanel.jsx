// EvidencePanel.jsx
// Slide-over panel showing 5–10 redacted sample complaints for one action item.
// Triggered by "Ver evidências" button on ActionItemCard.

import { X, MessageSquare } from 'lucide-react'
import FeedbackButton from './FeedbackButton'

export default function EvidencePanel({ action, onClose }) {
  if (!action) return null

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40 transition-opacity"
        onClick={onClose}
      />

      {/* Panel — slides in from right, full height, 375px+ wide */}
      <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md flex flex-col bg-white dark:bg-slate-900 shadow-2xl">

        {/* Header */}
        <div className="flex items-start justify-between px-5 pt-5 pb-4 border-b border-slate-200 dark:border-slate-800">
          <div className="min-w-0 pr-3">
            <p className="text-[10px] font-semibold uppercase tracking-widest text-indigo-500 dark:text-indigo-400 mb-1">
              Evidências
            </p>
            <h2 className="text-sm font-bold text-slate-900 dark:text-slate-50 leading-snug">
              {action.category_code}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              {action.samples?.length ?? 0} reclamações selecionadas · texto anonimizado
            </p>
          </div>
          <button
            onClick={onClose}
            className="flex-shrink-0 rounded-lg p-1.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Complaint list */}
        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3">
          {(action.samples ?? []).map((sample, i) => (
            <div
              key={sample.id ?? i}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 p-3.5"
            >
              <div className="flex items-start gap-2 mb-2">
                <div className="flex-shrink-0 mt-0.5 flex items-center justify-center h-5 w-5 rounded-full bg-indigo-100 dark:bg-indigo-900/60">
                  <MessageSquare className="h-2.5 w-2.5 text-indigo-600 dark:text-indigo-400" />
                </div>
                <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed flex-1">
                  {sample.text}
                </p>
              </div>
              <div className="flex items-center justify-between pl-7">
                <span className={[
                  'text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded',
                  sample.score >= 0.85
                    ? 'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-400'
                    : sample.score >= 0.75
                    ? 'bg-amber-100 dark:bg-amber-900/40 text-amber-700 dark:text-amber-400'
                    : 'bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400',
                ].join(' ')}>
                  {sample.score >= 0.85 ? 'Alta' : sample.score >= 0.75 ? 'Média' : 'Baixa'} confiança
                  {' · '}{(sample.score * 100).toFixed(0)}%
                </span>
                <FeedbackButton
                  classificationId={sample.classification_id ?? sample.id}
                  category={sample.category_code}
                />
              </div>
            </div>
          ))}
        </div>

        {/* Footer stat */}
        <div className="px-5 py-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/80">
          <p className="text-xs text-slate-500 dark:text-slate-400 text-center">
            Todas as reclamações passam por anonimização automática antes do armazenamento.
          </p>
        </div>
      </div>
    </>
  )
}
