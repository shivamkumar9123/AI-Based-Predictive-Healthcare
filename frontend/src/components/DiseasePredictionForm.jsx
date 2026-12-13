import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowRight, RotateCcw } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import DisclaimerBanner from '../components/DisclaimerBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { patientApi } from '../services/api'

export default function DiseasePredictionForm({
  title,
  subtitle,
  fields,
  defaultValues,
  presets,
  submitFn,
  badgeText,
}) {
  const { user } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [values, setValues] = useState(defaultValues)
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [authorizedPatients, setAuthorizedPatients] = useState([])
  const [targetPatientId, setTargetPatientId] = useState(() => searchParams.get('patientId') || '')

  useEffect(() => {
    if (user?.role === 'doctor' || user?.role === 'admin') {
      patientApi.getAuthorizedPatients().then((res) => setAuthorizedPatients(res.data)).catch(() => {})
    }
  }, [user])

  const validate = () => {
    const errs = {}
    for (const f of fields) {
      const val = Number(values[f.name])
      if (values[f.name] === '' || Number.isNaN(val)) {
        errs[f.name] = `${f.label} is required`
      } else if (f.min !== undefined && val < f.min) {
        errs[f.name] = `Must be at least ${f.min}`
      } else if (f.max !== undefined && val > f.max) {
        errs[f.name] = `Must be at most ${f.max}`
      }
    }
    setErrors(errs)
    return Object.keys(errs).length === 0
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!validate()) {
      showToast('Please fix validation errors before running prediction.', 'error')
      return
    }
    setLoading(true)
    try {
      const payload = {}
      for (const f of fields) {
        payload[f.name] = f.integer ? parseInt(values[f.name], 10) : parseFloat(values[f.name])
      }
      if (targetPatientId) {
        payload.patient_user_id = parseInt(targetPatientId, 10)
      }
      const res = await submitFn(payload)
      showToast('ML prediction & SHAP/LIME analysis complete!', 'success')
      navigate(`/results/${res.data.id}`, { state: { prediction: res.data } })
    } catch (err) {
      const msg = err.response?.data?.detail || 'Prediction failed. Check input values.'
      showToast(msg, 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <DashboardLayout title={title} subtitle={subtitle}>
      <DisclaimerBanner />

      {loading ? (
        <div className="glass-card p-8">
          <LoadingSpinner label="Running trained ML pipeline and computing SHAP & LIME explanations..." />
        </div>
      ) : (
        <div className="glass-card p-6 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
            <div>
              <span className="inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold bg-sky-100 dark:bg-sky-950 text-sky-700 dark:text-sky-300 mb-1">
                {badgeText}
              </span>
              <h2 className="text-base font-semibold">Clinical Parameters Input</h2>
            </div>

            {presets?.length > 0 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-500">Sample profiles:</span>
                {presets.map((p) => (
                  <button
                    key={p.label}
                    type="button"
                    onClick={() => {
                      setValues(p.values)
                      setErrors({})
                    }}
                    className="btn-secondary py-1.5 px-3 text-xs"
                  >
                    {p.label}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setValues(defaultValues)}
                  className="btn-secondary py-1.5 px-2.5 text-xs"
                  title="Reset"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {(user?.role === 'doctor' || user?.role === 'admin') && authorizedPatients.length > 0 && (
              <div className="p-4 rounded-xl bg-sky-50/70 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800">
                <label className="block text-xs font-semibold uppercase tracking-wider text-sky-800 dark:text-sky-300 mb-1.5">
                  Assess Authorized Patient (Optional — leave blank for self)
                </label>
                <select
                  value={targetPatientId}
                  onChange={(e) => setTargetPatientId(e.target.value)}
                  className="input-field max-w-md"
                >
                  <option value="">Self ({user.full_name})</option>
                  {authorizedPatients.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.full_name} ({p.email})
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {fields.map((f) => (
                <div key={f.name} className="space-y-1.5">
                  <label className="flex items-center justify-between text-xs font-semibold text-slate-700 dark:text-slate-300">
                    <span>{f.label}</span>
                    {f.unit && <span className="text-slate-400 font-normal">{f.unit}</span>}
                  </label>
                  {f.options ? (
                    <select
                      value={values[f.name]}
                      onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
                      className="input-field"
                    >
                      {f.options.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="number"
                      step={f.step || 'any'}
                      min={f.min}
                      max={f.max}
                      value={values[f.name]}
                      onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
                      className={`input-field ${errors[f.name] ? 'border-rose-500' : ''}`}
                    />
                  )}
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-400">Ref: {f.normal}</span>
                    {errors[f.name] && <span className="text-rose-500">{errors[f.name]}</span>}
                  </div>
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-2">
              <button type="submit" className="btn-primary px-6 py-3">
                Run ML Risk Prediction & Explainability
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>
      )}
    </DashboardLayout>
  )
}
