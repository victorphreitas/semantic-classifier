// FeedbackButton.jsx
// Subtle "Está errado?" link shown on every classification.
// POSTs to /api/insights/feedback/{id} and shows a one-line confirmation.

import { useState } from 'react'
import axios from 'axios'

export default function FeedbackButton({ classificationId, category }) {
  const [state, setState] = useState('idle') // idle | open | sending | done | error

  async function handleSubmit(isCorrect) {
    setState('sending')
    try {
      await axios.post(`/api/insights/feedback/${classificationId}`, {
        is_correct: isCorrect,
        suggested_category_code: isCorrect ? category : null,
        reason: isCorrect ? 'confirmed' : 'incorrect',
      })
      setState('done')
    } catch {
      setState('error')
    }
  }

  if (state === 'done') {
    return (
      <span className="text-[10px] text-emerald-500 dark:text-emerald-400 font-medium">
        Obrigado pelo feedback
      </span>
    )
  }

  if (state === 'error') {
    return (
      <span className="text-[10px] text-red-400 font-medium">Erro — tente novamente</span>
    )
  }

  if (state === 'open') {
    return (
      <span className="inline-flex items-center gap-1.5 text-[10px]">
        <span className="text-slate-400 dark:text-slate-500">Classificação correta?</span>
        <button
          onClick={() => handleSubmit(true)}
          className="text-emerald-600 dark:text-emerald-400 hover:underline font-medium"
        >
          Sim
        </button>
        <span className="text-slate-300 dark:text-slate-700">·</span>
        <button
          onClick={() => handleSubmit(false)}
          className="text-rose-500 dark:text-rose-400 hover:underline font-medium"
        >
          Não
        </button>
      </span>
    )
  }

  return (
    <button
      onClick={() => setState('open')}
      className="text-[10px] text-slate-400 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-400 transition-colors underline underline-offset-2"
    >
      Está errado?
    </button>
  )
}
