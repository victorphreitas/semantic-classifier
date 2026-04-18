// ExplorePage.jsx
// Secondary "Explorar" view: top categories by volume, timeline chart,
// searchable DataTable of redacted complaints with classification metadata.

import { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
  BarChart, Bar,
} from 'recharts'
import { Search, RefreshCw } from 'lucide-react'
import FeedbackButton from './FeedbackButton'

const RANGE_OPTIONS = [
  { value: '24h', label: '24h' },
  { value: '7d',  label: '7 dias' },
  { value: '30d', label: '30 dias' },
]

const CAT_COLORS = [
  '#6366f1', '#f59e0b', '#ef4444', '#10b981', '#8b5cf6',
]

export default function ExplorePage({ isDarkMode }) {
  const [range,    setRange]    = useState('7d')
  const [search,   setSearch]   = useState('')
  const [query,    setQuery]    = useState('')
  const [page,     setPage]     = useState(1)
  const [data,     setData]     = useState(null)
  const [loading,  setLoading]  = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const { data: res } = await axios.get('/api/insights/explore', {
        params: { range, page, page_size: 20, search: query },
      })
      setData(res)
    } catch {
      setData(null)
    } finally {
      setLoading(false)
    }
  }, [range, page, query])

  useEffect(() => { load() }, [load])

  // Reset page when range/search changes
  useEffect(() => { setPage(1) }, [range, query])

  const top5 = data?.top_categories?.slice(0, 5).map(c => c.category) ?? []
  const axisColor = isDarkMode ? '#475569' : '#cbd5e1'
  const tooltipStyle = isDarkMode
    ? { backgroundColor: '#1e293b', border: '1px solid #334155', color: '#f1f5f9' }
    : { backgroundColor: '#fff', border: '1px solid #e2e8f0', color: '#1e293b' }

  return (
    <div className="space-y-6">

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
          {RANGE_OPTIONS.map(opt => (
            <button
              key={opt.value}
              onClick={() => setRange(opt.value)}
              className={[
                'px-3 py-1.5 text-xs font-semibold transition-colors',
                range === opt.value
                  ? 'bg-indigo-600 text-white'
                  : 'bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-700',
              ].join(' ')}
            >
              {opt.label}
            </button>
          ))}
        </div>
        <div className="relative flex-1 min-w-[180px] max-w-xs">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && setQuery(search)}
            placeholder="Buscar reclamações…"
            className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <button
          onClick={() => { setQuery(search); load() }}
          className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
        >
          <RefreshCw className={['h-3.5 w-3.5', loading ? 'animate-spin' : ''].join(' ')} />
        </button>
      </div>

      {/* Top categories bar chart */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-3">
          Top categorias — {RANGE_OPTIONS.find(o => o.value === range)?.label}
        </p>
        {loading ? (
          <div className="h-36 flex items-center justify-center text-xs text-slate-400">Carregando…</div>
        ) : (
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={data?.top_categories ?? []} layout="vertical" margin={{ left: 0, right: 8 }}>
              <CartesianGrid horizontal={false} stroke={axisColor} strokeDasharray="3 3" />
              <XAxis type="number" tick={{ fontSize: 10, fill: axisColor }} />
              <YAxis dataKey="category" type="category" width={130} tick={{ fontSize: 10, fill: axisColor }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Timeline */}
      {!loading && data?.timeline?.length > 0 && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest mb-3">
            Volume ao longo do tempo
          </p>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={data.timeline} margin={{ left: -20, right: 8 }}>
              <CartesianGrid stroke={axisColor} strokeDasharray="3 3" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 9, fill: axisColor }}
                tickFormatter={v => v.slice(5)} // MM-DD
              />
              <YAxis tick={{ fontSize: 9, fill: axisColor }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              {top5.map((cat, i) => (
                <Line
                  key={cat}
                  type="monotone"
                  dataKey={cat}
                  stroke={CAT_COLORS[i % CAT_COLORS.length]}
                  strokeWidth={1.5}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Complaints table */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-100 dark:border-slate-800">
          <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-widest">
            Reclamações — {data?.total?.toLocaleString('pt-BR') ?? '…'} total
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left border-b border-slate-100 dark:border-slate-800">
                <th className="px-4 py-2.5 font-semibold text-slate-500 dark:text-slate-400 w-1/2">Reclamação</th>
                <th className="px-4 py-2.5 font-semibold text-slate-500 dark:text-slate-400">Categoria</th>
                <th className="px-4 py-2.5 font-semibold text-slate-500 dark:text-slate-400 text-right">Score</th>
                <th className="px-4 py-2.5 font-semibold text-slate-500 dark:text-slate-400"></th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b border-slate-50 dark:border-slate-800/50">
                    <td colSpan={4} className="px-4 py-3">
                      <div className="h-3 bg-slate-100 dark:bg-slate-800 rounded animate-pulse" />
                    </td>
                  </tr>
                ))
              ) : (data?.items ?? []).map(item => (
                <tr
                  key={item.id}
                  className="border-b border-slate-50 dark:border-slate-800/50 hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                >
                  <td className="px-4 py-2.5 text-slate-700 dark:text-slate-300 max-w-xs">
                    <p className="truncate">{item.text}</p>
                    <p className="text-[10px] text-slate-400 mt-0.5">
                      {new Date(item.ingested_at).toLocaleDateString('pt-BR')}
                    </p>
                  </td>
                  <td className="px-4 py-2.5">
                    <span className="inline-block max-w-[130px] truncate px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/50 text-indigo-700 dark:text-indigo-400 text-[10px] font-medium">
                      {item.category ?? '—'}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                    {item.score != null ? (item.score * 100).toFixed(0) + '%' : '—'}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    {item.classification_id && (
                      <FeedbackButton
                        classificationId={item.classification_id}
                        category={item.category}
                      />
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {data && data.total > data.page_size && (
          <div className="px-4 py-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <span className="text-[10px] text-slate-400">
              Página {page} de {Math.ceil(data.total / data.page_size)}
            </span>
            <div className="flex gap-2">
              <button
                disabled={page === 1}
                onClick={() => setPage(p => p - 1)}
                className="px-2.5 py-1 text-[11px] rounded border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                Anterior
              </button>
              <button
                disabled={page >= Math.ceil(data.total / data.page_size)}
                onClick={() => setPage(p => p + 1)}
                className="px-2.5 py-1 text-[11px] rounded border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                Próxima
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
