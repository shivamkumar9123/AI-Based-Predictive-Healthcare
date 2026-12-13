import { useEffect, useState } from 'react'
import { Award, FileDown } from 'lucide-react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import DashboardLayout from '../layouts/DashboardLayout'
import LoadingSpinner from '../components/LoadingSpinner'
import { RiskBadge } from '../components/RiskBadge'
import { predictionApi, reportApi } from '../services/api'

const DISEASE_KEYS = [
  { key: 'diabetes', label: 'Diabetes (Pima NIDDK)' },
  { key: 'heart_disease', label: 'Heart Disease (UCI Cleveland)' },
  { key: 'kidney_disease', label: 'Chronic Kidney Disease (UCI CKD)' },
]

export default function ReportsPage() {
  const [history, setHistory] = useState([])
  const [metrics, setMetrics] = useState(null)
  const [selectedDisease, setSelectedDisease] = useState('diabetes')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([predictionApi.getHistory({ limit: 25 }), predictionApi.getModelPerformance()])
      .then(([histRes, metRes]) => {
        setHistory(histRes.data)
        setMetrics(metRes.data)
      })
      .finally(() => setLoading(false))
  }, [])

  const activeDiseaseData = metrics?.[selectedDisease]
  const rocColors = ['#0ea5e9', '#14b8a6', '#f43f5e', '#8b5cf6']

  return (
    <DashboardLayout
      title="PDF Health Reports & ML Model Benchmarks"
      subtitle="Download clinical risk reports and inspect real Cross-Validation, ROC-AUC, and Confusion Matrix metrics"
    >
      {loading ? (
        <LoadingSpinner label="Loading reports and model evaluation benchmarks..." />
      ) : (
        <div className="space-y-6">
          {/* Downloadable Patient PDF Reports */}
          <div className="glass-card p-5 space-y-4">
            <h2 className="font-bold text-base">Downloadable PDF Assessment Reports</h2>
            {history.length === 0 ? (
              <p className="text-sm text-slate-500">
                No assessments yet. Run a prediction to generate downloadable PDF reports.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {history.slice(0, 9).map((r) => (
                  <div
                    key={r.id}
                    className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <p className="font-semibold text-sm capitalize truncate">
                        #{r.id} &bull; {r.disease_type.replace('_', ' ')}
                      </p>
                      <p className="text-xs text-slate-500">
                        {r.risk_percentage.toFixed(1)}% &bull; {new Date(r.created_at).toLocaleDateString()}
                      </p>
                      <div className="mt-1.5">
                        <RiskBadge level={r.risk_level} />
                      </div>
                    </div>
                    <button
                      onClick={() => reportApi.downloadPdf(r.id)}
                      className="btn-primary px-3 py-2 text-xs shrink-0"
                    >
                      <FileDown className="w-4 h-4" /> PDF
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Model Comparison & ROC Curves */}
          <div className="glass-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-4">
              <div>
                <h2 className="font-bold text-base">Real Machine Learning Model Evaluation</h2>
                <p className="text-xs text-slate-500">
                  Models optimized with Stratified 5-Fold CV and F2-score (prioritizing clinical Recall)
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {DISEASE_KEYS.map((d) => (
                  <button
                    key={d.key}
                    onClick={() => setSelectedDisease(d.key)}
                    className={`px-3.5 py-2 rounded-xl text-xs font-semibold transition ${
                      selectedDisease === d.key
                        ? 'bg-sky-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {d.label}
                  </button>
                ))}
              </div>
            </div>

            {activeDiseaseData && (
              <>
                <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600 dark:text-slate-300">
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 font-semibold">
                    <Award className="w-3.5 h-3.5" /> Champion: {activeDiseaseData.champion_model}
                  </span>
                  <span>Train samples: {activeDiseaseData.train_samples}</span>
                  <span>Held-out test samples: {activeDiseaseData.test_samples}</span>
                </div>

                {/* Comparison Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                        <th className="py-2.5 pr-4">Algorithm</th>
                        <th className="py-2.5 pr-4">Recall (Sensitivity)</th>
                        <th className="py-2.5 pr-4">ROC-AUC</th>
                        <th className="py-2.5 pr-4">F1-Score</th>
                        <th className="py-2.5 pr-4">Precision</th>
                        <th className="py-2.5 pr-4">Accuracy</th>
                        <th className="py-2.5">Confusion Matrix [TN,FP / FN,TP]</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {activeDiseaseData.models?.map((m) => {
                        const t = m.test_metrics
                        const cm = t.confusion_matrix
                        const isChamp = m.algorithm === activeDiseaseData.champion_model
                        return (
                          <tr
                            key={m.algorithm}
                            className={isChamp ? 'bg-sky-50/60 dark:bg-sky-950/30 font-medium' : ''}
                          >
                            <td className="py-2.5 pr-4">
                              {m.algorithm} {isChamp && <span className="text-xs text-sky-600 font-bold">(Champion)</span>}
                            </td>
                            <td className="py-2.5 pr-4 text-sky-700 dark:text-sky-300 font-bold">
                              {(t.recall * 100).toFixed(1)}%
                            </td>
                            <td className="py-2.5 pr-4">{t.roc_auc.toFixed(3)}</td>
                            <td className="py-2.5 pr-4">{t.f1_score.toFixed(3)}</td>
                            <td className="py-2.5 pr-4">{t.precision.toFixed(3)}</td>
                            <td className="py-2.5 pr-4">{(t.accuracy * 100).toFixed(1)}%</td>
                            <td className="py-2.5 font-mono text-xs">
                              [[{cm.tn}, {cm.fp}], [{cm.fn}, {cm.tp}]]
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>

                {/* ROC Curves & EDA Plots */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2">
                  <div>
                    <h3 className="font-semibold text-sm mb-3">ROC Curve Comparison</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart>
                          <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                          <XAxis
                            dataKey="fpr"
                            type="number"
                            domain={[0, 1]}
                            label={{ value: 'False Positive Rate', position: 'insideBottom', offset: -4, fontSize: 11 }}
                          />
                          <YAxis
                            dataKey="tpr"
                            type="number"
                            domain={[0, 1]}
                            label={{ value: 'True Positive Rate', angle: -90, position: 'insideLeft', fontSize: 11 }}
                          />
                          <Tooltip />
                          <Legend />
                          {activeDiseaseData.models?.map((m, idx) => (
                            <Line
                              key={m.algorithm}
                              data={m.test_metrics.roc_curve}
                              dataKey="tpr"
                              name={`${m.algorithm} (${m.test_metrics.roc_auc.toFixed(2)})`}
                              stroke={rocColors[idx % rocColors.length]}
                              dot={false}
                              strokeWidth={2}
                            />
                          ))}
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  <div>
                    <h3 className="font-semibold text-sm mb-3">Dataset Correlation Matrix (EDA)</h3>
                    <img
                      src={`/eda-plots/${selectedDisease}_correlation.png`}
                      alt={`${selectedDisease} EDA correlation`}
                      className="rounded-xl border border-slate-200 dark:border-slate-800 max-h-64 mx-auto object-contain bg-white"
                    />
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  )
}
