// Sidebar.jsx
// Left navigation rail for Auris Intelligence.
// Handles page routing, dark mode toggle, and workspace badge.

import { LayoutDashboard, Upload, Clock, Settings2, Waves, Sun, Moon, Building2, Sparkles } from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview',  label: 'Overview',      Icon: LayoutDashboard },
  { id: 'insights',  label: 'Insights',      Icon: Sparkles, badge: 'novo' },
  { id: 'analyze',   label: 'Nova Análise',  Icon: Upload           },
  { id: 'history',   label: 'Histórico',     Icon: Clock            },
  { id: 'settings',  label: 'Configurações', Icon: Settings2        },
]

export default function Sidebar({ currentPage, onNavigate, isDarkMode, onToggleDarkMode }) {
  return (
    <aside className="flex flex-col w-[220px] min-h-screen bg-white dark:bg-slate-950 border-r border-slate-200 dark:border-slate-800 flex-shrink-0 sticky top-0">

      {/* ── Logo ─────────────────────────────────────────────────── */}
      <div className="flex items-center gap-3 px-5 h-14 border-b border-slate-200 dark:border-slate-800 flex-shrink-0">
        <div className="flex items-center justify-center h-7 w-7 rounded-lg bg-indigo-600 shadow-sm shadow-indigo-500/30">
          <Waves className="h-3.5 w-3.5 text-white" />
        </div>
        <div>
          <p className="text-sm font-bold tracking-tight text-slate-900 dark:text-slate-50 leading-none">
            Auris
          </p>
          <p className="text-[9px] text-indigo-500 font-bold tracking-[0.18em] uppercase leading-tight mt-0.5">
            Intelligence
          </p>
        </div>
      </div>

      {/* ── Navigation ───────────────────────────────────────────── */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-400 dark:text-slate-600">
          Platform
        </p>
        {NAV_ITEMS.map(({ id, label, Icon, badge }) => {
          const isActive = currentPage === id
          return (
            <button
              key={id}
              onClick={() => onNavigate(id)}
              className={[
                'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150',
                isActive
                  ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900 hover:text-slate-900 dark:hover:text-slate-100',
              ].join(' ')}
            >
              <Icon
                className={[
                  'h-4 w-4 flex-shrink-0 transition-colors',
                  isActive ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-400 dark:text-slate-600',
                ].join(' ')}
              />
              <span className="flex-1 text-left">{label}</span>
              {badge && (
                <span className="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wide bg-violet-100 dark:bg-violet-900/50 text-violet-700 dark:text-violet-300">
                  {badge}
                </span>
              )}
              {id === 'analyze' && !badge && (
                <span className="flex items-center justify-center h-4 w-4 rounded-full bg-indigo-600 text-[9px] font-bold text-white leading-none">
                  +
                </span>
              )}
            </button>
          )
        })}
      </nav>

      {/* ── Bottom ───────────────────────────────────────────────── */}
      <div className="px-3 pb-4 space-y-1 border-t border-slate-200 dark:border-slate-800 pt-3 flex-shrink-0">

        {/* Dark mode toggle */}
        <button
          onClick={onToggleDarkMode}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900 hover:text-slate-900 dark:hover:text-slate-100 transition-all duration-150 font-medium"
        >
          {isDarkMode
            ? <Sun className="h-4 w-4 text-slate-400 flex-shrink-0" />
            : <Moon className="h-4 w-4 text-slate-400 flex-shrink-0" />
          }
          {isDarkMode ? 'Light mode' : 'Dark mode'}
        </button>

        {/* Workspace badge */}
        <div className="flex items-center gap-2.5 px-3 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-center h-7 w-7 rounded-md bg-indigo-100 dark:bg-indigo-900/50 flex-shrink-0">
            <Building2 className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-semibold text-slate-700 dark:text-slate-200 truncate leading-none">
              Demo Workspace
            </p>
            <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
              Telecom · Enterprise
            </p>
          </div>
        </div>
      </div>
    </aside>
  )
}
