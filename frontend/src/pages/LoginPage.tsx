import { useState, type FormEvent } from 'react'
import { motion } from 'framer-motion'
import { ArrowRight, KeyRound } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { apiClient, apiErrorMessage } from '../api/client'
import { Button } from '../components/Button'
import { useAuthStore } from '../store/authStore'

type Mode = 'login' | 'register' | 'forgot'

export function LoginPage() {
  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [remember, setRemember] = useState(true)
  const [notice, setNotice] = useState<string | null>(null)
  const { login, register, loading, error, clearError } = useAuthStore()
  const navigate = useNavigate()
  const submit = async (event: FormEvent) => {
    event.preventDefault(); clearError(); setNotice(null)
    if (mode === 'forgot') {
      try { await apiClient.forgotPassword(email); setNotice('Check your email for a reset link.') }
      catch (requestError) { setNotice(apiErrorMessage(requestError)) }
      return
    }
    const success = mode === 'login' ? await login(email, password, remember) : await register(email, password, fullName)
    if (success) navigate('/dashboard')
  }
  return (
    <main className="app-bg grid min-h-screen place-items-center p-4 sm:p-8">
      <motion.section initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} className="panel w-full max-w-md p-6 sm:p-9">
        <div className="mb-8 flex items-center gap-3"><span className="grid h-11 w-11 place-items-center bg-accent font-black" style={{ borderRadius: 8 }}><KeyRound size={22} /></span><div><p className="eyebrow">Assessment studio</p><h1 className="text-xl font-extrabold">Assessment Content Engine</h1></div></div>
        <div className="mb-7 flex border-b border-line">
          {(['login', 'register'] as const).map((item) => <button key={item} onClick={() => { setMode(item); clearError(); setNotice(null) }} className={`flex-1 border-b-2 px-2 py-3 text-sm font-bold capitalize ${mode === item ? 'border-accent text-white' : 'border-transparent text-slate-500'}`}>{item}</button>)}
        </div>
        <h2 className="text-2xl font-extrabold">{mode === 'login' ? 'Welcome back' : mode === 'register' ? 'Create account' : 'Reset password'}</h2>
        <form onSubmit={submit} className="mt-6 space-y-4">
          {mode === 'register' && <label className="block text-sm font-semibold text-slate-300">Full name<input className="field mt-2" value={fullName} onChange={(e) => setFullName(e.target.value)} required /></label>}
          <label className="block text-sm font-semibold text-slate-300">Email<input className="field mt-2" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          {mode !== 'forgot' && <label className="block text-sm font-semibold text-slate-300">Password<input className="field mt-2" type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required /></label>}
          {mode === 'login' && <div className="flex items-center justify-between gap-3 text-sm"><label className="flex items-center gap-2 text-slate-400"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />Remember me</label><button type="button" onClick={() => setMode('forgot')} className="font-semibold text-accent-bright">Forgot password?</button></div>}
          {(error || notice) && <p className={`border px-3 py-2 text-sm ${error ? 'border-rose-500/30 bg-rose-500/10 text-rose-200' : 'border-accent/30 bg-accent/10 text-blue-100'}`} style={{ borderRadius: 6 }}>{error ?? notice}</p>}
          <Button className="w-full" disabled={loading} icon={<ArrowRight size={18} />}>{loading ? 'Connecting...' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Register' : 'Send reset link'}</Button>
          {mode === 'forgot' && <button type="button" onClick={() => setMode('login')} className="w-full text-sm font-semibold text-slate-400">Back to sign in</button>}
        </form>
      </motion.section>
    </main>
  )
}
