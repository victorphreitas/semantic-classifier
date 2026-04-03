// UploadZone.jsx
// Handles drag-and-drop and click-to-browse file upload (.xlsx / .csv).
// Communicates upload state and progress back to parent via props.

import { useRef, useState } from 'react'
import { UploadCloud, FileSpreadsheet } from 'lucide-react'

export default function UploadZone({ onUpload, isLoading }) {
  const inputRef = useRef(null)
  const [isDragging, setIsDragging] = useState(false)

  function handleDrop(e) {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) onUpload(file)
  }

  function handleDragOver(e) {
    e.preventDefault()
    setIsDragging(true)
  }

  function handleDragLeave() {
    setIsDragging(false)
  }

  function handleChange(e) {
    const file = e.target.files?.[0]
    if (file) onUpload(file)
  }

  if (isLoading) {
    return (
      <div className="min-h-[calc(100vh-56px)] flex items-center justify-center">
        <div className="text-center space-y-6 px-4">
          {/* Pulsing glow ring */}
          <div className="relative mx-auto h-20 w-20">
            <span className="absolute inset-0 rounded-full bg-indigo-500/20 dark:bg-indigo-500/30 animate-ping" />
            <span className="absolute inset-2 rounded-full bg-indigo-500/30 dark:bg-indigo-500/40 animate-ping [animation-delay:0.3s]" />
            <span className="relative flex h-full w-full items-center justify-center rounded-full bg-indigo-600 dark:bg-indigo-500 shadow-lg shadow-indigo-500/40">
              <FileSpreadsheet className="h-8 w-8 text-white" />
            </span>
          </div>

          <div className="space-y-2">
            <p className="text-base font-semibold text-slate-800 dark:text-slate-100 tracking-tight">
              Running semantic classification...
            </p>
            <p className="text-sm text-indigo-500 dark:text-indigo-400 font-medium">
              Vectorizing and classifying 185,000 reference points
            </p>
            <p className="text-xs text-slate-400 dark:text-slate-500 max-w-xs mx-auto">
              The AI engine is computing cosine similarity scores across the full knowledge base.
              This takes 1–3 minutes depending on file size.
            </p>
          </div>

          {/* Animated progress bar */}
          <div className="mx-auto w-48 h-1 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
            <div className="h-full w-full rounded-full bg-indigo-500 origin-left animate-[pulse_1.5s_ease-in-out_infinite]" />
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-[calc(100vh-56px)] flex items-center justify-center p-6">
      <div className="w-full max-w-xl">
        <div className="mb-10 text-center">
          <div className="inline-flex items-center justify-center h-12 w-12 rounded-xl bg-indigo-100 dark:bg-indigo-950 mb-4">
            <FileSpreadsheet className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Semantic AI Insights
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-2 text-sm">
            Upload unstructured data to generate semantic insights.
          </p>
        </div>

        <div
          onClick={() => !isLoading && inputRef.current?.click()}
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          className={[
            'relative flex flex-col items-center justify-center gap-4',
            'rounded-2xl border-2 border-dashed px-10 py-16 cursor-pointer',
            'transition-all duration-200',
            isDragging
              ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40 scale-[1.01]'
              : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:border-indigo-400 dark:hover:border-indigo-600 hover:bg-slate-50 dark:hover:bg-slate-800/50',
          ].join(' ')}
        >
          <div className={[
            'flex items-center justify-center h-14 w-14 rounded-xl transition-colors',
            isDragging
              ? 'bg-indigo-100 dark:bg-indigo-900'
              : 'bg-slate-100 dark:bg-slate-800',
          ].join(' ')}>
            <UploadCloud className={[
              'h-7 w-7 transition-colors',
              isDragging ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-400 dark:text-slate-500',
            ].join(' ')} />
          </div>

          <div className="text-center">
            <p className="text-slate-800 dark:text-slate-200 font-medium">
              Drag &amp; drop your file here
            </p>
            <p className="text-slate-400 dark:text-slate-500 text-sm mt-1">
              or{' '}
              <span className="text-indigo-600 dark:text-indigo-400 underline underline-offset-2">
                browse to upload
              </span>
            </p>
          </div>

          <p className="text-xs text-slate-400 dark:text-slate-600 mt-1">
            Supports .xlsx and .csv
          </p>

          <input
            ref={inputRef}
            type="file"
            accept=".xlsx,.csv"
            className="hidden"
            onChange={handleChange}
          />
        </div>
      </div>
    </div>
  )
}
