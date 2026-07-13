import { useEffect, useState, type FormEvent } from 'react'
import { Save } from 'lucide-react'
import { apiClient, apiErrorMessage } from '../api/client'
import { Button } from '../components/Button'
import { PageHeader } from '../components/PageHeader'
import { useAuthStore } from '../store/authStore'

export function ProfilePage() {
  const user = useAuthStore((state) => state.user); const [name, setName] = useState(user?.fullName ?? ''); const [message, setMessage] = useState<string | null>(null)
  useEffect(() => { apiClient.profile().then((profile) => setName(profile.fullName ?? '')).catch(() => undefined) }, [])
  const save = async (event: FormEvent) => { event.preventDefault(); try { await apiClient.updateProfile({ fullName: name }); setMessage('Profile saved.') } catch (error) { setMessage(apiErrorMessage(error)) } }
  return <main className="mx-auto max-w-3xl px-4 py-10 sm:px-6"><PageHeader eyebrow="Account" title="Profile" /><form onSubmit={save} className="panel space-y-5 p-6 sm:p-8"><label className="block text-sm font-semibold text-slate-300">Email<input className="field mt-2 opacity-70" value={user?.email ?? ''} disabled /></label><label className="block text-sm font-semibold text-slate-300">Full name<input className="field mt-2" value={name} onChange={(e) => setName(e.target.value)} /></label>{message && <p className="text-sm text-slate-300">{message}</p>}<Button icon={<Save size={18} />}>Save profile</Button></form></main>
}
