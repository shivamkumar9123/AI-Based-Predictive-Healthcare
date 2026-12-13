import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Eye, FileDown, ShieldCheck, Users } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import DisclaimerBanner from '../components/DisclaimerBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { RiskBadge } from '../components/RiskBadge'
import { patientApi, predictionApi, reportApi } from '../services/api'

export default function DoctorDashboardPage() {
  const [patients, setPatients] = useState([])
  const [selectedPatient, setSelectedPatient] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    patientApi
      .getAuthorizedPatients()
      .then((res) => {
        setPatients(res.data)
        if (res.data.length > 0) {
          setSelectedPatient(res.data[0])
        }
      })
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (!selectedPatient) return
    predictionApi
      .getHistory({ patient_user_id: selectedPatient.id })
      .then((res) => setHistory(res.data))
      .catch(() => setHistory([]))
  }, [selectedPatient])

  return (
    <DashboardLayout
      title="Doctor Clinical Portal"
      subtitle="Review authorized patients, clinical risk history, and explainable AI attributions"
    >
      <DisclaimerBanner compact />

      {loading ? (
        <LoadingSpinner label="Loading authorized patient roster..." />
      ) : patients.length === 0 ? (
        <div className="glass-card p-8 text-center space-y-2">
          <ShieldCheck className="w-8 h-8 text-sky-600 mx-auto" />
          <h3 className="font-semibold">No Authorized Patients Yet</h3>
          <p className="text-sm text-slate-500 max-w-md mx-auto">
            For patient privacy, doctors can access records only after a patient (or administrator) grants
            explicit authorization in Settings.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Authorized Patient Roster */}
          <div className="glass-card p-5 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Users className="w-4 h-4 text-sky-600" />
              <span>Authorized Patients ({patients.length})</span>
            </div>
            <div className="space-y-2">
              {patients.map((p) => (
                <button
                  key={p.id}
                  onClick={() => setSelectedPatient(p)}
                  className={`w-full text-left p-3 rounded-xl border transition ${
                    selectedPatient?.id === p.id
                      ? 'border-sky-500 bg-sky-50/70 dark:bg-sky-950/40'
                      : 'border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                  }`}
                >
                  <p className="font-semibold text-sm">{p.full_name}</p>
                  <p className="text-xs text-slate-500">
                    {p.age ? `${p.age} yrs` : 'Age N/A'} &bull; {p.gender || 'Gender N/A'} &bull;{' '}
                    {p.blood_group || 'Blood N/A'}
                  </p>
                </button>
              ))}
            </div>
          </div>

          {/* Selected Patient History */}
          <div className="glass-card p-5 lg:col-span-2 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-3">
              <div>
                <h3 className="font-bold text-base">{selectedPatient?.full_name}</h3>
                <p className="text-xs text-slate-500">Authorized clinical risk assessments</p>
              </div>
              <Link
                to={`/predict/diabetes${selectedPatient ? `?patientId=${selectedPatient.id}` : ''}`}
                className="btn-primary py-2 text-xs"
              >
                Run New Patient Screening
              </Link>
            </div>

            {history.length === 0 ? (
              <p className="text-sm text-slate-500 py-8 text-center">
                No assessments recorded for this patient yet.
              </p>
            ) : (
              <div className="space-y-3">
                {history.map((r) => (
                  <div
                    key={r.id}
                    className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3"
                  >
                    <div>
                      <p className="font-semibold text-sm capitalize">
                        {r.disease_type.replace('_', ' ')} ({r.risk_percentage.toFixed(1)}%)
                      </p>
                      <p className="text-xs text-slate-500">
                        {r.model_name} &bull; {new Date(r.created_at).toLocaleString()}
                      </p>
                    </div>
                    <div className="flex items-center gap-2.5">
                      <RiskBadge level={r.risk_level} />
                      <Link to={`/results/${r.id}`} className="btn-secondary py-1.5 px-2.5 text-xs">
                        <Eye className="w-3.5 h-3.5" /> XAI
                      </Link>
                      <button
                        onClick={() => reportApi.downloadPdf(r.id)}
                        className="btn-primary py-1.5 px-2.5 text-xs"
                      >
                        <FileDown className="w-3.5 h-3.5" /> PDF
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  )
}
