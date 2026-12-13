import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, HeartPulse, Lock, Mail } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { extractApiError } from '../services/api'
import DisclaimerBanner from '../components/DisclaimerBanner'

export default function LoginPage() {
  const { login } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [rememberMe, setRememberMe] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const user = await login(email.trim(), password, rememberMe)
      showToast(`Welcome back, ${user.full_name}`, 'success')
      if (user.role === 'admin') navigate('/admin')
      else if (user.role === 'doctor') navigate('/doctor')
      else navigate('/dashboard')
    } catch (err) {
      const detail = err.response?.data?.detail
      if (err.response?.status === 403 && detail?.code === 'EMAIL_NOT_VERIFIED') {
        sessionStorage.setItem('medipredict_pending_email', detail.email)
        if (detail.dev_otp) {
          sessionStorage.setItem('medipredict_pending_dev_otp', detail.dev_otp)
        }
        showToast('Account not yet verified. Enter the 6-digit OTP to continue.', 'info')
        navigate('/verify-otp', { state: { email: detail.email, devOtp: detail.dev_otp } })
        return
      }
      const msg = extractApiError(err, 'Invalid email or password.')
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const fillDemo = (demoEmail, demoPass) => {
    setEmail(demoEmail)
    setPassword(demoPass)
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-50 dark:bg-slate-950">
      <div className="max-w-md w-full space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center gap-2">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-600 to-teal-500 flex items-center justify-center text-white">
              <HeartPulse className="w-6 h-6" />
            </div>
            <span className="font-bold text-xl">MediPredict AI</span>
          </Link>
          <h1 className="text-2xl font-bold">Sign in to your account</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Access predictive risk analytics, SHAP/LIME explanations, and reports
          </p>
        </div>

        <div className="glass-card p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="input-field pl-10"
                  placeholder="you@example.com"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="input-field pl-10 pr-10"
                  placeholder="••••••••"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((p) => !p)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 text-slate-600 dark:text-slate-300 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-slate-300 text-sky-600 focus:ring-sky-500"
                />
                <span>Remember Me</span>
              </label>
              <Link to="/forgot-password" className="text-sky-600 dark:text-sky-400 font-medium hover:underline">
                Forgot Password?
              </Link>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full">
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
            <p className="text-xs font-medium text-slate-500 text-center">Quick Demo Credentials</p>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => fillDemo('patient@medipredict.ai', 'Patient@12345')}
                className="btn-secondary py-1.5 px-2 text-xs"
              >
                Patient
              </button>
              <button
                type="button"
                onClick={() => fillDemo('doctor@medipredict.ai', 'Doctor@12345')}
                className="btn-secondary py-1.5 px-2 text-xs"
              >
                Doctor
              </button>
              <button
                type="button"
                onClick={() => fillDemo('admin@medipredict.ai', 'Admin@12345')}
                className="btn-secondary py-1.5 px-2 text-xs"
              >
                Admin
              </button>
            </div>
          </div>

          <p className="text-center text-sm text-slate-500">
            New to MediPredict AI?{' '}
            <Link to="/register" className="text-sky-600 dark:text-sky-400 font-semibold hover:underline">
              Create an account
            </Link>
          </p>
        </div>

        <DisclaimerBanner compact />
      </div>
    </div>
  )
}
