// UploadZone.jsx
// Handles drag-and-drop and click-to-browse file upload (.xlsx / .csv).
// Communicates upload state and progress back to parent via props.

import { useRef, useState } from 'react'
import { UploadCloud, FileSpreadsheet, Loader2 } from 'lucide-react'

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
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center space-y-4">
          <Loader2 className="mx-auto h-10 w-10 text-blue-600 animate-spin" />
          <p className="text-gray-700 font-medium text-lg">Analyzing semantic data...</p>
          <p className="text-gray-400 text-sm">This may take a moment.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-6">
      <div className="w-full max-w-xl">
        <div className="mb-8 text-center">
          <FileSpreadsheet className="mx-auto h-10 w-10 text-blue-600 mb-3" />
          <h1 className="text-2xl font-semibold text-gray-900">Semantic Classifier</h1>
          <p className="text-gray-500 mt-1 text-sm">
            Upload a CSV or Excel file to begin automated classification.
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
            'transition-colors duration-150',
            isDragging
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-300 bg-white hover:border-blue-400 hover:bg-gray-50',
          ].join(' ')}
        >
          <UploadCloud className="h-10 w-10 text-blue-500" />
          <div className="text-center">
            <p className="text-gray-700 font-medium">
              Drag & drop your file here
            </p>
            <p className="text-gray-400 text-sm mt-1">
              or <span className="text-blue-600 underline">browse to upload</span>
            </p>
          </div>
          <p className="text-xs text-gray-400 mt-2">Supports .xlsx and .csv</p>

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
