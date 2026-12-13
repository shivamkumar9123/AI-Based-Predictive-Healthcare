import { useEffect, useState } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import { Bot, CheckCircle, FileDown, Info, TrendingDown, TrendingUp } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import DisclaimerBanner from '../components/DisclaimerBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { RiskBadge, RiskGauge } from '../components/RiskBadge'
import ExplainabilityChart from '../charts/ExplainabilityChart'
import AssistantWidget from '../components/AssistantWidget'
import { predictionApi, reportApi } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function PredictionResultPage() {
  const { id } = useParams()
  const location = useLocation()
  const { showToast } = useToast()
  const [record, setRecord] = useState(location.state?.prediction || null)
  const [loading, setLoading] = useState(!location.state?.prediction)
  const [xaiTab, setXaiTab] = useState('shap')
  const [assistantOpen, setAssistantOpen] = useState(false)

  useEffect(() => {
    if (!id) {
      predictionApi
        .getHistory({ limit: 1 })
        .then((res) => setRecord(res.data[0] || null))
        .finally(() => setLoading(false))
      return
    }
    if (!record || String(record.id) !== String(id)) {
      setLoading(true)
      predictionApi
        .getById(id)
        .then((res) => setRecord(res.data))
        .catch(() => showToast('Could not load prediction details', 'error'))
        .finally(() => setLoading(false))
    }
  }, [id])

  const handleDownloadPdf = async () => {
    try {
      await reportApi.downloadPdf(record.id)
      showToast('PDF report downloaded!', 'success')
    } catch {
      showToast('Failed to download PDF report', 'error')
    }
  }

  const activeExplanation =
    xaiTab === 'shap' ? record?.shap_explanation : record?.lime_explanation

  return (
    <DashboardLayout
      title="Prediction Results & Explainable AI"
      subtitle={record ? `Assessment #${record.id} — ${record.disease_type.replace('_', ' ').toUpperCase()}` : 'Explainability Analysis'}
      activePredictionId={record?.id || null}
    >
      <DisclaimerBanner />

      {loading ? (
        <LoadingSpinner label="Loading prediction report and XAI explanations..." />
      ) : !record ? (
        <div className="glass-card p-8 text-center text-slate-500">
          No prediction record found. Run an assessment from the sidebar to view results.
        </div>
      ) : (
        <div className="space-y-6">
          {/* Top Summary */}
          <div className="glass-card p-6 flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="flex flex-col sm:flex-row items-center gap-6">
              <RiskGauge percentage={record.risk_percentage} level={record.risk_level} />
              <div className="space-y-2 text-center sm:text-left">
                <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2.5">
                  <h2 className="text-xl font-bold capitalize">
                    {record.disease_type.replace('_', ' ')} Risk Estimate
                  </h2>
                  <RiskBadge level={record.risk_level} />
                </div>
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  Champion ML Model: <span className="font-semibold text-slate-800 dark:text-slate-200">{record.model_name}</span>
                  {' '}&bull; Patient: <span className="font-semibold">{record.patient_name || 'Self'}</span>
                </p>
                <p className="text-xs text-slate-500">
                  Recorded: {new Date(record.created_at).toLocaleString()}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-3">
              <button onClick={() => setAssistantOpen(true)} className="btn-secondary">
                <Bot className="w-4 h-4 text-sky-600" />
                Ask AI Assistant
              </button>
              <button onClick={handleDownloadPdf} className="btn-primary">
                <FileDown className="w-4 h-4" />
                Download PDF Report
              </button>
            </div>
          </div>

          {/* SHAP & LIME Panel */}
          <div className="glass-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-4">
              <div>
                <h3 className="font-bold text-base">Explainable AI (SHAP & LIME) Feature Contributions</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Red bars pushed the statistical risk estimate upward; teal bars shifted it downward.
                </p>
              </div>
              <div className="inline-flex p-1 rounded-xl bg-slate-100 dark:bg-slate-800">
                <button
                  onClick={() => setXaiTab('shap')}
                  className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition ${
                    xaiTab === 'shap'
                      ? 'bg-white dark:bg-slate-900 text-sky-600 shadow-sm'
                      : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
                  }`}
                >
                  SHAP (KernelSHAP)
                </button>
                <button
                  onClick={() => setXaiTab('lime')}
                  className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition ${
                    xaiTab === 'lime'
                      ? 'bg-white dark:bg-slate-900 text-sky-600 shadow-sm'
                      : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
                  }`}
                >
                  LIME (Local Surrogate)
                </button>
              </div>
            </div>

            <div className="p-3.5 rounded-xl bg-sky-50/70 dark:bg-sky-950/30 border border-sky-200/70 dark:border-sky-800/60 text-sm text-slate-700 dark:text-slate-200">
              {activeExplanation?.summary}
            </div>

            <ExplainabilityChart explanation={activeExplanation} />

            {/* Detailed Parameter Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                    <th className="py-2.5 pr-4">Health Parameter</th>
                    <th className="py-2.5 pr-4">Entered Value</th>
                    <th className="py-2.5 pr-4">Reference Range</th>
                    <th className="py-2.5 pr-4">Attribution</th>
                    <th className="py-2.5">Direction</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                  {activeExplanation?.contributions?.map((c) => (
                    <tr key={c.feature}>
                      <td className="py-2.5 pr-4 font-medium">{c.label}</td>
                      <td className="py-2.5 pr-4">
                        {c.value} <span className="text-xs text-slate-400">{c.unit}</span>
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">{c.normal_range}</td>
                      <td className="py-2.5 pr-4 font-mono text-xs">
                        {c.contribution > 0 ? '+' : ''}
                        {c.contribution.toFixed(4)}
                      </td>
                      <td className="py-2.5">
                        {c.direction === 'increases_risk' ? (
                          <span className="inline-flex items-center gap-1 text-xs font-medium text-rose-600">
                            <TrendingUp className="w-3.5 h-3.5" /> Increases Risk
                          </span>
                        ) : c.direction === 'decreases_risk' ? (
                          <span className="inline-flex items-center gap-1 text-xs font-medium text-teal-600">
                            <TrendingDown className="w-3.5 h-3.5" /> Decreases Risk
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">Neutral</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex items-start gap-2 text-xs text-slate-500 dark:text-slate-400 pt-1">
              <Info className="w-4 h-4 shrink-0 mt-0.5 text-sky-500" />
              <span>{activeExplanation?.disclaimer}</span>
            </div>
          </div>

          {/* Recommendations */}
          <div className="glass-card p-6 space-y-3">
            <h3 className="font-bold text-base">Personalized Informational Recommendations</h3>
            <ul className="space-y-2.5">
              {record.recommendations?.map((rec, i) => (
                <li key={i} className="flex items-start gap-2.5 text-sm text-slate-700 dark:text-slate-300">
                  <CheckCircle className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      <AssistantWidget
        isOpen={assistantOpen}
        onClose={() => setAssistantOpen(false)}
        activePredictionId={record?.id || null}
      />
    </DashboardLayout>
  )
}
