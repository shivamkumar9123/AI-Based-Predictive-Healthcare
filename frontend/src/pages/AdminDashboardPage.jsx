import { useEffect, useState } from 'react'
import { ShieldAlert, UserCheck, UserX } from 'lucide-react'
import DashboardLayout from '../layouts/DashboardLayout'
import LoadingSpinner from '../components/LoadingSpinner'
import { patientApi } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function AdminDashboardPage() {
  const { showToast } = useToast()
  const [users, setUsers] = useState([])
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)

  const loadAdminData = () => {
    setLoading(true)
    Promise.all([patientApi.adminListUsers(), patientApi.adminAuditLogs(50)])
      .then(([uRes, lRes]) => {
        setUsers(uRes.data)
        setLogs(lRes.data)
      })
      .catch(() => showToast('Failed to load admin console data', 'error'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadAdminData()
  }, [])

  const toggleStatus = async (userId, currentActive) => {
    try {
      await patientApi.adminToggleUserStatus(userId, !currentActive)
      showToast('User status updated', 'success')
      loadAdminData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Could not update status', 'error')
    }
  }

  const updateRole = async (userId, newRole) => {
    try {
      await patientApi.adminUpdateUserRole(userId, newRole)
      showToast(`Role updated to ${newRole}`, 'success')
      loadAdminData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Could not update role', 'error')
    }
  }

  return (
    <DashboardLayout
      title="Administrator Governance Console"
      subtitle="Manage user accounts, role-based access control, and security audit logs"
    >
      {loading ? (
        <LoadingSpinner label="Loading system governance metrics..." />
      ) : (
        <div className="space-y-6">
          {/* Users Table */}
          <div className="glass-card p-5 space-y-4">
            <h2 className="font-bold text-base">Registered Accounts ({users.length})</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                    <th className="py-2.5 pr-4">ID</th>
                    <th className="py-2.5 pr-4">Full Name</th>
                    <th className="py-2.5 pr-4">Email</th>
                    <th className="py-2.5 pr-4">OTP Verified</th>
                    <th className="py-2.5 pr-4">Role</th>
                    <th className="py-2.5 pr-4">Status</th>
                    <th className="py-2.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2.5 pr-4 font-mono text-xs">#{u.id}</td>
                      <td className="py-2.5 pr-4 font-medium">{u.full_name}</td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">{u.email}</td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                            u.is_verified
                              ? 'bg-sky-100 text-sky-800 dark:bg-sky-950/60 dark:text-sky-300'
                              : 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                          }`}
                        >
                          {u.is_verified ? 'Verified' : 'Pending OTP'}
                        </span>
                      </td>
                      <td className="py-2.5 pr-4">
                        <select
                          value={u.role}
                          onChange={(e) => updateRole(u.id, e.target.value)}
                          className="input-field py-1 px-2 text-xs w-28"
                        >
                          <option value="patient">Patient</option>
                          <option value="doctor">Doctor</option>
                          <option value="admin">Admin</option>
                        </select>
                      </td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                            u.is_active
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                          }`}
                        >
                          {u.is_active ? 'Active' : 'Disabled'}
                        </span>
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          onClick={() => toggleStatus(u.id, u.is_active)}
                          className="btn-secondary py-1 px-2.5 text-xs"
                        >
                          {u.is_active ? (
                            <>
                              <UserX className="w-3.5 h-3.5 text-rose-600" /> Deactivate
                            </>
                          ) : (
                            <>
                              <UserCheck className="w-3.5 h-3.5 text-emerald-600" /> Activate
                            </>
                          )}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Audit Logs */}
          <div className="glass-card p-5 space-y-4">
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-sky-600" />
              <h2 className="font-bold text-base">Security & HIPAA-Style Audit Logs</h2>
            </div>
            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                    <th className="py-2 pr-3">Timestamp</th>
                    <th className="py-2 pr-3">Actor</th>
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {logs.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2 pr-3 text-slate-500 whitespace-nowrap">
                        {new Date(l.created_at).toLocaleString()}
                      </td>
                      <td className="py-2 pr-3">{l.user_email || 'anonymous'}</td>
                      <td className="py-2 pr-3 font-mono font-semibold text-sky-700 dark:text-sky-400">
                        {l.action}
                      </td>
                      <td className="py-2 pr-3 font-mono">{l.resource}</td>
                      <td className="py-2 text-slate-500">{l.details}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  )
}
