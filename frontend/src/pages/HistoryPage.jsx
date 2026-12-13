import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Eye, FileDown, Filter } from 'lucide-react'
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
import { useToast } from '../context/ToastContext'

export default function HistoryPage() {
  const { showToast } = useToast()
  const [records, setRecords] = useState([])
  const [trends, setTrends] = useState([])
  const [loading, setLoading] = useState(true)
  const [diseaseFilter, setDiseaseFilter] = useState('')
  const [riskFilter, setRiskFilter] = useState('')

  const loadData = () => {
    setLoading(true)
    Promise.all([
      predictionApi.getHistory({
        disease_type: diseaseFilter || undefined,
        risk_level: riskFilter || undefined,
      }),
      predictionApi.getDashboardStats(),
    ])
      .then(([histRes, statsRes]) => {
        setRecords(histRes.data)
        setTrends(statsRes.data.parameter_trends || [])
      })
      .catch(() => showToast('Failed to load prediction history', 'error'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadData()
  }, [diseaseFilter, riskFilter])

  return (
    <DashboardLayout
      title="Patient Prediction History & Health Trends"
      subtitle="Track historical risk assessments and clinical parameter changes over time"
    >
      {/* Filters */}
      <div className="glass-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-600 dark:text-slate-300">
          <Filter className="w-4 h-4 text-sky-600" />
          <span>Filter Assessments</span>
        </div>
        <div className="flex flex-wrap gap-3">
          <select
            value={diseaseFilter}
            onChange={(e) => setDiseaseFilter(e.target.value)}
            className="input-field w-48 py-2"
          >
            <option value="">All Conditions</option>
            <option value="diabetes">Diabetes</option>
            <option value="heart_disease">Heart Disease</option>
            <option value="kidney_disease">Kidney Disease</option>
          </select>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="input-field w-44 py-2"
          >
            <option value="">All Risk Levels</option>
            <option value="Low">Low Risk</option>
            <option value="Moderate">Moderate Risk</option>
            <option value="High">High Risk</option>
          </select>
        </div>
      </div>

      {/* Health Parameter Trends */}
      {trends.length > 0 && (
        <div className="glass-card p-5">
          <h3 className="font-semibold text-sm mb-4">Biomarker Parameter Trends Across Assessments</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="glucose" name="Glucose (mg/dL)" stroke="#0ea5e9" connectNulls />
                <Line type="monotone" dataKey="blood_pressure" name="BP (mm Hg)" stroke="#14b8a6" connectNulls />
                <Line type="monotone" dataKey="cholesterol" name="Cholesterol (mg/dL)" stroke="#f43f5e" connectNulls />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* History Table */}
      <div className="glass-card p-5">
        {loading ? (
          <LoadingSpinner label="Loading prediction records..." />
        ) : records.length === 0 ? (
          <div className="py-12 text-center text-sm text-slate-500">
            No matching assessments found. Try clearing filters or running a new prediction.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                  <th className="py-3 pr-4">ID</th>
                  <th className="py-3 pr-4">Date</th>
                  <th className="py-3 pr-4">Patient</th>
                  <th className="py-3 pr-4">Condition</th>
                  <th className="py-3 pr-4">Model</th>
                  <th className="py-3 pr-4">Risk Score</th>
                  <th className="py-3 pr-4">Tier</th>
                  <th className="py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="py-3 pr-4 font-mono text-xs">#{r.id}</td>
                    <td className="py-3 pr-4 text-xs text-slate-500">
                      {new Date(r.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 pr-4 font-medium">{r.patient_name || 'Self'}</td>
                    <td className="py-3 pr-4 capitalize">{r.disease_type.replace('_', ' ')}</td>
                    <td className="py-3 pr-4 text-xs text-slate-500">{r.model_name}</td>
                    <td className="py-3 pr-4 font-bold">{r.risk_percentage.toFixed(1)}%</td>
                    <td className="py-3 pr-4">
                      <RiskBadge level={r.risk_level} />
                    </td>
                    <td className="py-3 text-right">
                      <div className="inline-flex gap-2">
                        <Link
                          to={`/results/${r.id}`}
                          className="btn-secondary py-1.5 px-2.5 text-xs"
                          title="View SHAP & LIME Details"
                        >
                          <Eye className="w-3.5 h-3.5" /> View
                        </Link>
                        <button
                          onClick={() => reportApi.downloadPdf(r.id)}
                          className="btn-primary py-1.5 px-2.5 text-xs"
                          title="Download PDF"
                        >
                          <FileDown className="w-3.5 h-3.5" /> PDF
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  )
}
