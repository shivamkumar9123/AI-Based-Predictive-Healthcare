import { Activity } from 'lucide-react'

export default function LoadingSpinner({ label = 'Analyzing clinical parameters...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 gap-3">
      <div className="relative flex items-center justify-center w-12 h-12 rounded-2xl bg-sky-100 dark:bg-sky-900/50 text-sky-600 dark:text-sky-400">
        <Activity className="w-6 h-6 animate-pulse" />
        <span className="absolute inset-0 rounded-2xl border-2 border-sky-500/40 animate-ping" />
      </div>
      <p className="text-sm font-medium text-slate-600 dark:text-slate-400">{label}</p>
    </div>
  )
}
