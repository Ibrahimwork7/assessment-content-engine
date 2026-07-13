import { ArrowRight, Clock3, Gamepad2, Trophy } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '../components/Button'
import { PageHeader } from '../components/PageHeader'
import { useAuthStore } from '../store/authStore'

export function DashboardPage() {
  const user = useAuthStore((state) => state.user)
  return (
    <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <PageHeader eyebrow="Dashboard" title={`Welcome, ${user?.fullName?.split(' ')[0] ?? 'player'}`} subtitle="Choose an assessment or review your recent results." />
      <section className="grid gap-4 sm:grid-cols-3">
        {[['Assessments', '3', Gamepad2], ['Best score', '--', Trophy], ['Time assessed', '--', Clock3]].map(([label, value, Icon]) => <article key={String(label)} className="panel p-5"><Icon className="mb-5 text-accent-bright" size={23} /><p className="text-sm text-slate-400">{String(label)}</p><p className="mt-1 text-2xl font-extrabold">{String(value)}</p></article>)}
      </section>
      <section className="mt-6 border border-line bg-surface p-6 sm:flex sm:items-center sm:justify-between" style={{ borderRadius: 8 }}><div><h2 className="text-xl font-extrabold">Start an assessment</h2><p className="mt-1 text-sm text-slate-400">Sudoku, Word Search, and Crossword are ready.</p></div><Link to="/games" className="mt-5 inline-flex sm:mt-0"><Button icon={<ArrowRight size={18} />}>Choose game</Button></Link></section>
    </main>
  )
}
