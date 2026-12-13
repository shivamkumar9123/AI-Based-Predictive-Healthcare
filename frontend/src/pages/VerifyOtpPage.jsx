import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, HeartPulse, KeyRound, MailCheck, RefreshCw } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { extractApiError } from '../services/api'

export default function VerifyOtpPage() {
  const { verifyOtp, resendOtp } = useAuth()
  const { showToast } = useToast()
  const location = useLocation()
  const navigate = useNavigate()

  const [email, setEmail] = useState(
    () => location.state?.email || sessionStorage.getItem('medipredict_pending_email') || ''
  )
  const [devOtp, setDevOtp] = useState(
    () => location.state?.devOtp || sessionStorage.getItem('medipredict_pending_dev_otp') || ''
  )
  const [otp, setOtp] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [resending, setResending] = useState(false)
  const [error, setError] = useState('')

  const handleVerify = async (e) => {
    e.preventDefault()
    setError('')
    const cleanOtp = otp.trim()
    if (!email.trim()) {
      setError('Email address is required.')
      return
    }
    if (!/^\d{6}$/.test(cleanOtp)) {
      setError('Please enter the 6-digit numeric OTP code.')
      return
    }

    setSubmitting(true)
    try {
      const user = await verifyOtp({ email: email.trim(), otp: cleanOtp, rememberMe: true })
      sessionStorage.removeItem('medipredict_pending_email')
      sessionStorage.removeItem('medipredict_pending_dev_otp')
      showToast('Account verified and signed in!', 'success')
      if (user.role === 'admin') navigate('/admin')
      else if (user.role === 'doctor') navigate('/doctor')
      else navigate('/dashboard')
    } catch (err) {
      const msg = extractApiError(err, 'Invalid or expired OTP code.')
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const handleResend = async () => {
    if (!email.trim()) {
      setError('Enter your email address to resend the OTP.')
      return
    }
    setError('')
    setResending(true)
    try {
      const data = await resendOtp({ email: email.trim(), purpose: 'email_verification' })
      if (data.dev_otp) {
        setDevOtp(data.dev_otp)
        sessionStorage.setItem('medipredict_pending_dev_otp', data.dev_otp)
      }
      showToast(data.message || 'New OTP sent!', 'success')
    } catch (err) {
      const msg = extractApiError(err, 'Could not resend OTP right now.')
      setError(msg)
      showToast(msg, 'error')
    } finally {
      setResending(false)
    }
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
          <h1 className="text-2xl font-bold">Verify your account (OTP)</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Enter the 6-digit verification code sent to your email address
          </p>
        </div>

        <div className="glass-card p-6 space-y-5">
          <div className="w-12 h-12 rounded-2xl bg-sky-50 dark:bg-sky-950/60 text-sky-600 dark:text-sky-400 flex items-center justify-center mx-auto">
            <MailCheck className="w-6 h-6" />
          </div>

          {devOtp && (
            <div className="p-3 rounded-xl bg-sky-50 dark:bg-sky-950/50 border border-sky-200 dark:border-sky-800 text-xs text-sky-900 dark:text-sky-200 flex items-center justify-between gap-2">
              <span>
                <strong>Local Dev OTP:</strong> <span className="font-mono text-sm font-bold">{devOtp}</span>
              </span>
              <button
                type="button"
                onClick={() => setOtp(devOtp)}
                className="btn-secondary py-1 px-2.5 text-xs"
              >
                Fill Code
              </button>
            </div>
          )}

          {error && (
            <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleVerify} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field"
                placeholder="you@example.com"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                6-Digit OTP Code
              </label>
              <div className="relative">
                <KeyRound className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  required
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  className="input-field pl-10 font-mono tracking-[0.35em] text-center text-base"
                  placeholder="000000"
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full">
              {submitting ? 'Verifying OTP...' : 'Verify OTP & Continue'}
            </button>
          </form>

          <div className="flex items-center justify-between pt-2 border-t border-slate-200 dark:border-slate-800 text-xs">
            <button
              type="button"
              onClick={handleResend}
              disabled={resending}
              className="inline-flex items-center gap-1.5 text-sky-600 dark:text-sky-400 font-semibold hover:underline disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${resending ? 'animate-spin' : ''}`} />
              {resending ? 'Sending...' : 'Resend OTP'}
            </button>
            <Link to="/login" className="inline-flex items-center gap-1 text-slate-500 hover:text-slate-700">
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Login
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
