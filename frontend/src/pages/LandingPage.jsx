import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  Bot,
  Brain,
  Droplets,
  FileText,
  HeartPulse,
  Lock,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'
import DisclaimerBanner from '../components/DisclaimerBanner'

export default function LandingPage() {
  const { darkMode, toggleTheme } = useTheme()

  const features = [
    {
      icon: Activity,
      title: 'Multi-Disease Risk Models',
      desc: 'Separate validated ML pipelines for Diabetes (XGBoost), Heart Disease (Random Forest), and Chronic Kidney Disease (Random Forest).',
      color: 'text-sky-600 bg-sky-50 dark:bg-sky-950/60 dark:text-sky-400',
    },
    {
      icon: Brain,
      title: 'SHAP & LIME Explainability',
      desc: 'Transparent feature-level attributions showing positive and negative risk drivers for every individual assessment.',
      color: 'text-teal-600 bg-teal-50 dark:bg-teal-950/60 dark:text-teal-400',
    },
    {
      icon: Bot,
      title: 'AI Healthcare Assistant',
      desc: 'Translates clinical biomarkers, SHAP/LIME outputs, and risk tiers into clear, non-diagnostic educational guidance.',
      color: 'text-indigo-600 bg-indigo-50 dark:bg-indigo-950/60 dark:text-indigo-400',
    },
    {
      icon: Lock,
      title: 'RBAC & Consent Privacy',
      desc: 'JWT authentication, bcrypt hashing, audit logs, and patient-controlled doctor record authorization.',
      color: 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950/60 dark:text-emerald-400',
    },
    {
      icon: FileText,
      title: 'Clinical PDF Reports',
      desc: 'Generate downloadable patient health risk reports containing measured labs, reference ranges, and XAI summaries.',
      color: 'text-amber-600 bg-amber-50 dark:bg-amber-950/60 dark:text-amber-400',
    },
    {
      icon: ShieldCheck,
      title: 'Recall-Prioritized Evaluation',
      desc: 'Models tuned via Stratified 5-Fold CV with F2 clinical scoring to minimize false negatives on high-risk profiles.',
      color: 'text-rose-600 bg-rose-50 dark:bg-rose-950/60 dark:text-rose-400',
    },
  ]

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 dark:bg-slate-950">
      <header className="border-b border-slate-200/80 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-600 to-teal-500 flex items-center justify-center text-white">
              <HeartPulse className="w-5 h-5" />
            </div>
            <span className="font-bold text-lg tracking-tight">
              MediPredict <span className="text-sky-600 dark:text-sky-400">AI</span>
            </span>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              aria-label="Toggle theme"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
            </button>
            <Link to="/login" className="btn-secondary py-2">
              Sign In
            </Link>
            <Link to="/register" className="btn-primary py-2">
              Get Started
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* Hero */}
        <section className="relative overflow-hidden py-16 sm:py-24 px-4 sm:px-6">
          <div className="max-w-5xl mx-auto text-center space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-sky-100 dark:bg-sky-950/80 text-sky-700 dark:text-sky-300 text-xs font-semibold border border-sky-200 dark:border-sky-800">
              <Sparkles className="w-3.5 h-3.5" />
              Explainable Machine Learning for Preventive Care
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-tight">
              AI-Based Predictive{' '}
              <span className="bg-gradient-to-r from-sky-600 to-teal-500 bg-clip-text text-transparent">
                Healthcare Analytics
              </span>
            </h1>
            <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto leading-relaxed">
              Analyze clinical biomarkers with real trained Scikit-learn and XGBoost pipelines for
              Diabetes, Heart Disease, and Chronic Kidney Disease—backed by SHAP and LIME
              interpretability, trend analytics, and PDF health reports.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
              <Link to="/register" className="btn-primary px-6 py-3 text-base">
                Create Patient / Doctor Account
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3 text-base">
                Sign In to Dashboard
              </Link>
            </div>

            <div className="max-w-3xl mx-auto pt-4 text-left">
              <DisclaimerBanner compact />
            </div>
          </div>
        </section>

        {/* Disease Modules Strip */}
        <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-12">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div className="glass-card p-6 space-y-2 border-t-4 border-t-sky-500">
              <div className="flex items-center gap-2 text-sky-600 dark:text-sky-400 font-semibold">
                <Activity className="w-5 h-5" /> Diabetes Risk Engine
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Evaluates glucose, blood pressure, BMI, age, serum insulin, and diabetes pedigree
                using NIDDK benchmark cohorts.
              </p>
            </div>
            <div className="glass-card p-6 space-y-2 border-t-4 border-t-rose-500">
              <div className="flex items-center gap-2 text-rose-600 dark:text-rose-400 font-semibold">
                <HeartPulse className="w-5 h-5" /> Cardiovascular Risk Engine
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Evaluates cholesterol, resting BP, max heart rate, chest pain classification, and
                fasting blood sugar on UCI Cleveland data.
              </p>
            </div>
            <div className="glass-card p-6 space-y-2 border-t-4 border-t-teal-500">
              <div className="flex items-center gap-2 text-teal-600 dark:text-teal-400 font-semibold">
                <Droplets className="w-5 h-5" /> Renal (CKD) Risk Engine
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Analyzes serum creatinine, blood urea, hemoglobin, urine albumin, blood glucose, and
                blood pressure on UCI CKD cohorts.
              </p>
            </div>
          </div>
        </section>

        {/* Feature Grid */}
        <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
          <h2 className="text-2xl font-bold text-center mb-8">Platform Capabilities</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((f) => {
              const Icon = f.icon
              return (
                <div key={f.title} className="glass-card p-6 space-y-3 hover:shadow-md transition">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${f.color}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-base">{f.title}</h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{f.desc}</p>
                </div>
              )
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 dark:border-slate-800 py-6 text-center text-xs text-slate-500">
        MediPredict AI &bull; Informational Clinical Risk Analytics &bull; Not a Substitute for Medical Diagnosis
      </footer>
    </div>
  )
}
