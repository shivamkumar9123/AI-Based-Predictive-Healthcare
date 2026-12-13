import { useEffect, useState } from 'react'
import { Lock, Save, ShieldCheck, User } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import LoadingSpinner from '../components/LoadingSpinner'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'
import { authApi, extractApiError, patientApi } from '../services/api'

export default function SettingsPage() {
  const { user } = useAuth()
  const { darkMode, toggleTheme } = useTheme()
  const { showToast } = useToast()

  const [loading, setLoading] = useState(true)
  const [profile, setProfile] = useState({
    age: '',
    gender: '',
    phone: '',
    blood_group: '',
    height_cm: '',
    weight_kg: '',
    allergies: '',
    medical_history_notes: '',
  })
  const [doctors, setDoctors] = useState([])
  const [authorizations, setAuthorizations] = useState([])
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })

  const loadSettings = () => {
    setLoading(true)
    Promise.all([
      patientApi.getProfile(),
      patientApi.listDoctors(),
      patientApi.listAuthorizations(),
    ])
      .then(([pRes, dRes, aRes]) => {
        const p = pRes.data
        setProfile({
          age: p.age ?? '',
          gender: p.gender ?? '',
          phone: p.phone ?? '',
          blood_group: p.blood_group ?? '',
          height_cm: p.height_cm ?? '',
          weight_kg: p.weight_kg ?? '',
          allergies: p.allergies ?? '',
          medical_history_notes: p.medical_history_notes ?? '',
        })
        setDoctors(dRes.data)
        setAuthorizations(aRes.data)
      })
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadSettings()
  }, [])

  const saveProfile = async (e) => {
    e.preventDefault()
    try {
      await patientApi.updateProfile({
        age: profile.age ? parseInt(profile.age, 10) : null,
        gender: profile.gender || null,
        phone: profile.phone || null,
        blood_group: profile.blood_group || null,
        height_cm: profile.height_cm ? parseFloat(profile.height_cm) : null,
        weight_kg: profile.weight_kg ? parseFloat(profile.weight_kg) : null,
        allergies: profile.allergies || null,
        medical_history_notes: profile.medical_history_notes || null,
      })
      showToast('Patient profile saved!', 'success')
    } catch {
      showToast('Could not update profile', 'error')
    }
  }

  const toggleDoctorAuth = async (doctorId, authorize) => {
    try {
      await patientApi.upsertAuthorization({
        doctor_id: doctorId,
        is_authorized: authorize,
        notes: authorize ? 'Authorized via Settings' : 'Revoked via Settings',
      })
      showToast(authorize ? 'Doctor access authorized' : 'Doctor access revoked', 'success')
      loadSettings()
    } catch (err) {
      showToast(extractApiError(err, 'Authorization update failed'), 'error')
    }
  }

  const handlePasswordChange = async (e) => {
    e.preventDefault()
    try {
      await authApi.changePassword(passwords)
      setPasswords({ current_password: '', new_password: '' })
      showToast('Password updated successfully!', 'success')
    } catch (err) {
      showToast(extractApiError(err, 'Password update failed'), 'error')
    }
  }

  return (
    <DashboardLayout
      title="Account Settings & Privacy Controls"
      subtitle="Manage your health profile, doctor access consent, theme, and security"
    >
      {loading ? (
        <LoadingSpinner label="Loading profile and privacy settings..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Patient Health Profile */}
          <form onSubmit={saveProfile} className="glass-card p-6 space-y-4">
            <div className="flex items-center gap-2 font-bold text-base">
              <User className="w-4 h-4 text-sky-600" />
              <span>Health Profile</span>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-semibold text-slate-500">Age</label>
                <input
                  type="number"
                  value={profile.age}
                  onChange={(e) => setProfile({ ...profile, age: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Gender</label>
                <input
                  type="text"
                  value={profile.gender}
                  onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
                  className="input-field mt-1"
                  placeholder="Male / Female / Other"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Blood Group</label>
                <input
                  type="text"
                  value={profile.blood_group}
                  onChange={(e) => setProfile({ ...profile, blood_group: e.target.value })}
                  className="input-field mt-1"
                  placeholder="O+"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Phone</label>
                <input
                  type="text"
                  value={profile.phone}
                  onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Height (cm)</label>
                <input
                  type="number"
                  step="0.1"
                  value={profile.height_cm}
                  onChange={(e) => setProfile({ ...profile, height_cm: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Weight (kg)</label>
                <input
                  type="number"
                  step="0.1"
                  value={profile.weight_kg}
                  onChange={(e) => setProfile({ ...profile, weight_kg: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500">Known Allergies</label>
              <input
                type="text"
                value={profile.allergies}
                onChange={(e) => setProfile({ ...profile, allergies: e.target.value })}
                className="input-field mt-1"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500">Medical History Notes</label>
              <textarea
                rows={3}
                value={profile.medical_history_notes}
                onChange={(e) => setProfile({ ...profile, medical_history_notes: e.target.value })}
                className="input-field mt-1"
              />
            </div>
            <button type="submit" className="btn-primary">
              <Save className="w-4 h-4" /> Save Profile
            </button>
          </form>

          <div className="space-y-6">
            {/* Doctor Consent Management (for Patients) */}
            {user?.role === 'patient' && (
              <div className="glass-card p-6 space-y-4">
                <div className="flex items-center gap-2 font-bold text-base">
                  <ShieldCheck className="w-4 h-4 text-teal-600" />
                  <span>Doctor Access Authorization</span>
                </div>
                <p className="text-xs text-slate-500">
                  Doctors can view your risk history only when you explicitly grant authorization.
                </p>
                <div className="space-y-2.5">
                  {doctors.map((doc) => {
                    const auth = authorizations.find((a) => a.doctor_id === doc.id && a.is_authorized)
                    return (
                      <div
                        key={doc.id}
                        className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800"
                      >
                        <div>
                          <p className="text-sm font-semibold">{doc.full_name}</p>
                          <p className="text-xs text-slate-500">{doc.email}</p>
                        </div>
                        <button
                          onClick={() => toggleDoctorAuth(doc.id, !auth)}
                          className={auth ? 'btn-secondary text-xs py-1.5' : 'btn-primary text-xs py-1.5'}
                        >
                          {auth ? 'Revoke Access' : 'Grant Access'}
                        </button>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Theme & Security */}
            <div className="glass-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-sm">Interface Theme</h3>
                  <p className="text-xs text-slate-500">Switch between clinical light and dark modes</p>
                </div>
                <button type="button" onClick={toggleTheme} className="btn-secondary text-xs">
                  {darkMode ? 'Use Light Mode' : 'Use Dark Mode'}
                </button>
              </div>
            </div>

            <form onSubmit={handlePasswordChange} className="glass-card p-6 space-y-4">
              <div className="flex items-center gap-2 font-bold text-base">
                <Lock className="w-4 h-4 text-sky-600" />
                <span>Update Password</span>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">Current Password</label>
                <input
                  type="password"
                  required
                  value={passwords.current_password}
                  onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-500">New Password (min 8 chars)</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={passwords.new_password}
                  onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
                  className="input-field mt-1"
                />
              </div>
              <button type="submit" className="btn-primary">
                Change Password
              </button>
            </form>
          </div>
        </div>
      )}
    </DashboardLayout>
  )
}
