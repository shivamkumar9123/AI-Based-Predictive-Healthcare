import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  ClipboardList,
  Droplets,
  HeartPulse,
  Users,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import DashboardLayout from '../layouts/DashboardLayout'
import DisclaimerBanner from '../components/DisclaimerBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { RiskBadge } from '../components/RiskBadge'
import { predictionApi } from '../services/api'
import { useAuth } from '../context/AuthContext'

const RISK_COLORS = { Low: '#10b981', Moderate: '#f59e0b', High: '#f43f5e' }

export default function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    predictionApi
      .getDashboardStats()
      .then((res) => setStats(res.data))
      .finally(() => setLoading(false))
  }, [])

  return (
    <DashboardLayout
      title={`Welcome, ${user?.full_name || 'Patient'}`}
      subtitle="Predictive health analytics, model performance metrics, and recent risk assessments"
    >
      <DisclaimerBanner compact />

      {loading ? (
        <LoadingSpinner label="Loading clinical dashboard..." />
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="glass-card p-5">
              <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
                <span>Registered Patients</span>
                <Users className="w-4 h-4 text-sky-600" />
              </div>
              <p className="text-2xl font-bold mt-2">{stats?.total_registered_patients ?? 0}</p>
              <p className="text-xs text-slate-400 mt-1">Platform total</p>
            </div>

            <div className="glass-card p-5">
              <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
                <span>Total Assessments</span>
                <ClipboardList className="w-4 h-4 text-indigo-600" />
              </div>
              <p className="text-2xl font-bold mt-2">{stats?.total_platform_assessments ?? 0}</p>
              <p className="text-xs text-slate-400 mt-1">
                Your scope: {stats?.scoped_total_assessments ?? 0}
              </p>
            </div>

            <div className="glass-card p-5">
              <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
                <span>Diabetes Checks</span>
                <Activity className="w-4 h-4 text-sky-500" />
              </div>
              <p className="text-2xl font-bold mt-2">{stats?.disease_counts?.diabetes ?? 0}</p>
              <Link to="/predict/diabetes" className="text-xs text-sky-600 hover:underline mt-1 inline-block">
                Run assessment &rarr;
              </Link>
            </div>

            <div className="glass-card p-5">
              <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
                <span>Heart Disease Checks</span>
                <HeartPulse className="w-4 h-4 text-rose-500" />
              </div>
              <p className="text-2xl font-bold mt-2">{stats?.disease_counts?.heart_disease ?? 0}</p>
              <Link to="/predict/heart" className="text-xs text-rose-600 hover:underline mt-1 inline-block">
                Run assessment &rarr;
              </Link>
            </div>

            <div className="glass-card p-5">
              <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
                <span>Kidney (CKD) Checks</span>
                <Droplets className="w-4 h-4 text-teal-500" />
              </div>
              <p className="text-2xl font-bold mt-2">{stats?.disease_counts?.kidney_disease ?? 0}</p>
              <Link to="/predict/kidney" className="text-xs text-teal-600 hover:underline mt-1 inline-block">
                Run assessment &rarr;
              </Link>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="glass-card p-5 flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-sky-50/80 to-teal-50/80 dark:from-sky-950/30 dark:to-teal-950/30">
            <div>
              <h2 className="font-semibold text-base">Comprehensive Multi-Disease Health Assessment</h2>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Evaluate Diabetes, Heart Disease, and Chronic Kidney Disease risks together with SHAP & LIME explanations.
              </p>
            </div>
            <Link to="/assessment" className="btn-primary">
              Start Full Assessment <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Risk Trend Chart */}
            <div className="glass-card p-5 lg:col-span-2">
              <h3 className="font-semibold text-sm mb-4">Risk Score Trajectory Over Assessments</h3>
              {stats?.risk_trends?.length > 0 ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={stats.risk_trends}>
                      <defs>
                        <linearGradient id="riskGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.35} />
                          <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(v) => [`${v}%`, 'Est. Risk']} />
                      <Area
                        type="monotone"
                        dataKey="risk_percentage"
                        stroke="#0284c7"
                        strokeWidth={2.5}
                        fill="url(#riskGrad)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-64 flex flex-col items-center justify-center text-sm text-slate-500 gap-2">
                  <p>No assessments recorded yet.</p>
                  <Link to="/assessment" className="text-sky-600 font-medium hover:underline">
                    Run your first prediction &rarr;
                  </Link>
                </div>
              )}
            </div>

            {/* Risk Distribution Pie */}
            <div className="glass-card p-5">
              <h3 className="font-semibold text-sm mb-4">Risk Tier Distribution</h3>
              {stats?.scoped_total_assessments > 0 ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={stats.risk_distribution}
                        dataKey="count"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius={52}
                        outerRadius={82}
                        paddingAngle={4}
                      >
                        {stats.risk_distribution.map((entry) => (
                          <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#64748b'} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-64 flex items-center justify-center text-sm text-slate-500">
                  Run assessments to visualize risk distribution
                </div>
              )}
            </div>
          </div>

          {/* Model Performance & Parameter Trends */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="glass-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-sm">Champion Model Clinical Metrics</h3>
                <Link to="/reports" className="text-xs text-sky-600 hover:underline">
                  Full benchmarks &rarr;
                </Link>
              </div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={(stats?.model_summary || []).map((m) => ({
                      name: m.disease_label,
                      Recall: Number(((m.metrics?.recall || 0) * 100).toFixed(1)),
                      ROC_AUC: Number(((m.metrics?.roc_auc || 0) * 100).toFixed(1)),
                      F1: Number(((m.metrics?.f1_score || 0) * 100).toFixed(1)),
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="Recall" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="ROC_AUC" fill="#14b8a6" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="F1" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Recent Prediction History */}
            <div className="glass-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-sm">Recent Assessments</h3>
                <Link to="/history" className="text-xs text-sky-600 hover:underline">
                  View all &rarr;
                </Link>
              </div>
              {stats?.recent_predictions?.length > 0 ? (
                <div className="space-y-2.5">
                  {stats.recent_predictions.slice(0, 5).map((item) => (
                    <Link
                      key={item.id}
                      to={`/results/${item.id}`}
                      className="flex items-center justify-between p-3 rounded-xl border border-slate-200/80 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition"
                    >
                      <div>
                        <p className="text-sm font-semibold capitalize">
                          {item.disease_type.replace('_', ' ')}
                        </p>
                        <p className="text-xs text-slate-500">
                          {item.model_name} &bull; {new Date(item.created_at).toLocaleDateString()}
                        </p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-sm font-bold">{item.risk_percentage.toFixed(1)}%</span>
                        <RiskBadge level={item.risk_level} />
                      </div>
                    </Link>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500 py-10 text-center">No recent predictions found.</p>
              )}
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  )
}
