import { AlertTriangle } from 'lucide-react'

export default function DisclaimerBanner({ compact = false }) {
  return (
    <div
      className={`flex items-start gap-3 rounded-xl border border-amber-300/80 dark:border-amber-700/60 bg-amber-50/90 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 ${
        compact ? 'px-3.5 py-2.5 text-xs' : 'px-4 py-3 text-sm'
      }`}
    >
      <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
      <p>
        <span className="font-semibold">Informational Risk Estimate Only:</span> Predictions and AI
        explanations are statistical risk indicators for educational decision-support—not a medical
        diagnosis. Always consult a licensed healthcare professional for clinical evaluation.
      </p>
    </div>
  )
}
