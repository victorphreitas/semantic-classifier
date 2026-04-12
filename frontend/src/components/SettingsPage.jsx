// SettingsPage.jsx
// Product settings stub — shows configurable parameters in read-only form for demo.
// Displays workspace config, classification thresholds, integrations, and model info.

import { Building2, SlidersHorizontal, Plug, Cpu, Lock } from 'lucide-react'

function Section({ icon: Icon, title, children }) {
  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
      <div className="flex items-center gap-3 px-6 py-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
        <div className="flex items-center justify-center h-7 w-7 rounded-lg bg-indigo-50 dark:bg-indigo-950/50">
          <Icon className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
        </div>
        <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200">{title}</h2>
      </div>
      <div className="px-6 py-5">{children}</div>
    </div>
  )
}

function Field({ label, value, badge }) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-slate-100 dark:border-slate-800/60 last:border-0">
      <p className="text-sm text-slate-500 dark:text-slate-400">{label}</p>
      <div className="flex items-center gap-2">
        {badge && (
          <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 border border-indigo-200 dark:border-indigo-800/50 uppercase tracking-wide">
            {badge}
          </span>
        )}
        <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{value}</p>
      </div>
    </div>
  )
}

const INTEGRATIONS = [
  { name: 'Salesforce',   logo: 'SF',  color: 'bg-blue-600'  },
  { name: 'ServiceNow',   logo: 'SN',  color: 'bg-green-600' },
  { name: 'Zendesk',      logo: 'ZD',  color: 'bg-amber-500' },
  { name: 'Excel Import', logo: 'XL',  color: 'bg-emerald-600' },
  { name: 'REST API',     logo: 'API', color: 'bg-slate-600' },
  { name: 'Webhook',      logo: 'WH',  color: 'bg-violet-600' },
]

export default function SettingsPage() {
  return (
    <div className="max-w-3xl mx-auto px-6 py-8 space-y-6">

      {/* Page title */}
      <div>
        <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-50">Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Workspace configuration and platform preferences
        </p>
      </div>

      {/* ── Workspace ─────────────────────────────────────────────── */}
      <Section icon={Building2} title="Workspace">
        <Field label="Workspace name"       value="Demo Workspace" />
        <Field label="Industry vertical"    value="Telecommunications" badge="Telecom" />
        <Field label="Primary region"       value="Middle East / Europe" />
        <Field label="Default language"     value="Portuguese (BR)" />
        <Field label="Plan"                 value="Enterprise" badge="Active" />
      </Section>

      {/* ── Classification Thresholds ─────────────────────────────── */}
      <Section icon={SlidersHorizontal} title="Classification Thresholds">
        <div className="space-y-4">
          <div className="flex items-center justify-between rounded-lg bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/50 px-4 py-3">
            <div>
              <p className="text-sm font-semibold text-emerald-700 dark:text-emerald-300">High confidence</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Fully automated — no human review</p>
            </div>
            <p className="text-lg font-bold text-emerald-600 dark:text-emerald-400 tabular-nums">≥ 0.80</p>
          </div>
          <div className="flex items-center justify-between rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/50 px-4 py-3">
            <div>
              <p className="text-sm font-semibold text-amber-700 dark:text-amber-300">Medium confidence</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Automated with spot-check flag</p>
            </div>
            <p className="text-lg font-bold text-amber-600 dark:text-amber-400 tabular-nums">0.70 – 0.79</p>
          </div>
          <div className="flex items-center justify-between rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800/50 px-4 py-3">
            <div>
              <p className="text-sm font-semibold text-red-700 dark:text-red-300">Human review required</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Flagged as BAIXA CONFIANÇA</p>
            </div>
            <p className="text-lg font-bold text-red-600 dark:text-red-400 tabular-nums">&lt; 0.70</p>
          </div>
        </div>
        <p className="text-xs text-slate-400 dark:text-slate-600 mt-4 flex items-center gap-1.5">
          <Lock className="h-3 w-3" />
          Threshold adjustments require an Enterprise admin. Contact your account manager.
        </p>
      </Section>

      {/* ── Integrations ──────────────────────────────────────────── */}
      <Section icon={Plug} title="Integrations">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {INTEGRATIONS.map(({ name, logo, color }) => (
            <div
              key={name}
              className="flex items-center gap-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/50 px-3 py-3 opacity-60 cursor-not-allowed"
              title="Coming soon"
            >
              <div className={`flex items-center justify-center h-8 w-8 rounded-md ${color} flex-shrink-0`}>
                <span className="text-[10px] font-bold text-white">{logo}</span>
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-slate-700 dark:text-slate-200 truncate">{name}</p>
                <p className="text-[10px] text-slate-400 dark:text-slate-500">Coming soon</p>
              </div>
            </div>
          ))}
        </div>
      </Section>

      {/* ── Model Info ────────────────────────────────────────────── */}
      <Section icon={Cpu} title="AI Model">
        <Field label="Embedding model"         value="all-MiniLM-L6-v2" badge="Active" />
        <Field label="Vector dimensions"        value="384-dimensional" />
        <Field label="Knowledge base size"      value="185,440 labeled examples" />
        <Field label="Index type"               value="FAISS IndexFlatIP (cosine)" />
        <Field label="Training data range"      value="Jan 2024 – Sep 2025" />
        <Field label="Inference"                value="CPU-only · Fully offline" />
        <Field label="Privacy"                  value="Raw complaints never leave backend" />
      </Section>

    </div>
  )
}
