import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, FileDown } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import DisclaimerBanner from '../components/DisclaimerBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { RiskBadge, RiskGauge } from '../components/RiskBadge'
import { predictionApi, reportApi } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function HealthAssessmentPage() {
  const { showToast } = useToast()
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState(null)

  const [form, setForm] = useState({
    age: 45,
    gender: 1,
    glucose: 118,
    blood_pressure: 78,
    bmi: 26.4,
    insulin: 105,
    diabetes_pedigree_function: 0.42,
    cholesterol: 215,
    resting_bp: 128,
    max_heart_rate: 152,
    chest_pain_type: 1,
    fasting_blood_sugar: 0,
    serum_creatinine: 1.1,
    blood_urea: 32,
    hemoglobin: 13.8,
    albumin: 0,
  })

  const setField = (k, v) => setForm((prev) => ({ ...prev, [k]: v }))

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const payload = {
        diabetes: {
          glucose: parseFloat(form.glucose),
          blood_pressure: parseFloat(form.blood_pressure),
          bmi: parseFloat(form.bmi),
          age: parseInt(form.age, 10),
          insulin: parseFloat(form.insulin),
          diabetes_pedigree_function: parseFloat(form.diabetes_pedigree_function),
        },
        heart_disease: {
          age: parseInt(form.age, 10),
          gender: parseInt(form.gender, 10),
          cholesterol: parseFloat(form.cholesterol),
          resting_bp: parseFloat(form.resting_bp),
          max_heart_rate: parseFloat(form.max_heart_rate),
          chest_pain_type: parseInt(form.chest_pain_type, 10),
          fasting_blood_sugar: parseInt(form.fasting_blood_sugar, 10),
        },
        kidney_disease: {
          blood_pressure: parseFloat(form.blood_pressure),
          blood_glucose: parseFloat(form.glucose),
          serum_creatinine: parseFloat(form.serum_creatinine),
          blood_urea: parseFloat(form.blood_urea),
          hemoglobin: parseFloat(form.hemoglobin),
          albumin: parseInt(form.albumin, 10),
        },
      }
      const res = await predictionApi.predictComprehensive(payload)
      setResults(res.data)
      showToast('Comprehensive 3-disease risk assessment completed!', 'success')
    } catch (err) {
      showToast(err.response?.data?.detail || 'Assessment failed', 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <DashboardLayout
      title="Comprehensive Health Assessment"
      subtitle="Simultaneously evaluate Diabetes, Heart Disease, and Chronic Kidney Disease risk with SHAP & LIME"
    >
      <DisclaimerBanner />

      {loading ? (
        <div className="glass-card p-8">
          <LoadingSpinner label="Running all 3 ML pipelines and generating SHAP & LIME explanations..." />
        </div>
      ) : results ? (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-semibold text-sm">
              <CheckCircle2 className="w-5 h-5" /> Multi-Disease Screening Complete
            </div>
            <button onClick={() => setResults(null)} className="btn-secondary text-xs">
              Run Another Assessment
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {results.map((item) => (
              <div key={item.id} className="glass-card p-6 flex flex-col items-center text-center space-y-4">
                <div className="space-y-1">
                  <h3 className="font-bold text-lg capitalize">{item.disease_type.replace('_', ' ')}</h3>
                  <p className="text-xs text-slate-500">Model: {item.model_name}</p>
                </div>
                <RiskGauge percentage={item.risk_percentage} level={item.risk_level} />
                <RiskBadge level={item.risk_level} />
                <p className="text-xs text-slate-600 dark:text-slate-400 line-clamp-3">
                  {item.shap_explanation?.summary}
                </p>
                <div className="flex gap-2 w-full pt-2">
                  <Link to={`/results/${item.id}`} className="btn-primary flex-1 text-xs py-2">
                    SHAP & LIME Details <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                  <button
                    onClick={() => reportApi.downloadPdf(item.id)}
                    className="btn-secondary px-3 py-2 text-xs"
                    title="Download PDF"
                  >
                    <FileDown className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="glass-card p-6 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ['age', 'Age (years)', 18, 115, 1],
              ['glucose', 'Glucose (mg/dL)', 30, 500, 1],
              ['blood_pressure', 'Diastolic BP (mm Hg)', 20, 200, 1],
              ['bmi', 'BMI (kg/m²)', 10, 80, 0.1],
              ['insulin', '2-Hr Insulin (µU/mL)', 1, 1000, 1],
              ['diabetes_pedigree_function', 'Diabetes Pedigree', 0.01, 3.5, 0.01],
              ['cholesterol', 'Cholesterol (mg/dL)', 60, 700, 1],
              ['resting_bp', 'Resting BP (mm Hg)', 60, 250, 1],
              ['max_heart_rate', 'Max Heart Rate (bpm)', 40, 230, 1],
              ['serum_creatinine', 'Serum Creatinine (mg/dL)', 0.1, 30, 0.1],
              ['blood_urea', 'Blood Urea (mg/dL)', 2, 500, 1],
              ['hemoglobin', 'Hemoglobin (g/dL)', 2, 22, 0.1],
            ].map(([key, label, min, max, step]) => (
              <div key={key} className="space-y-1">
                <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">{label}</label>
                <input
                  type="number"
                  required
                  min={min}
                  max={max}
                  step={step}
                  value={form[key]}
                  onChange={(e) => setField(key, e.target.value)}
                  className="input-field"
                />
              </div>
            ))}

            <div className="space-y-1">
              <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">Biological Sex</label>
              <select value={form.gender} onChange={(e) => setField('gender', e.target.value)} className="input-field">
                <option value={1}>Male</option>
                <option value={0}>Female</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">Chest Pain Type</label>
              <select
                value={form.chest_pain_type}
                onChange={(e) => setField('chest_pain_type', e.target.value)}
                className="input-field"
              >
                <option value={0}>0 — Typical Angina</option>
                <option value={1}>1 — Atypical Angina</option>
                <option value={2}>2 — Non-anginal Pain</option>
                <option value={3}>3 — Asymptomatic</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">Fasting Sugar &gt; 120</label>
              <select
                value={form.fasting_blood_sugar}
                onChange={(e) => setField('fasting_blood_sugar', e.target.value)}
                className="input-field"
              >
                <option value={0}>No (&lt;= 120 mg/dL)</option>
                <option value={1}>Yes (&gt; 120 mg/dL)</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">Urine Albumin (0–5)</label>
              <select value={form.albumin} onChange={(e) => setField('albumin', e.target.value)} className="input-field">
                {[0, 1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>
                    Level {n}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex justify-end">
            <button type="submit" className="btn-primary px-6 py-3">
              Analyze All Three Disease Risks <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      )}
    </DashboardLayout>
  )
}
