import { Award, Clock3, Grid2x2Check } from 'lucide-react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Button } from '../components/Button'
import { useAssessmentStore } from '../store/assessmentStore'
import { formatTime, titleCase } from '../utils/format'

export function ResultPage() {
  const navigate = useNavigate(); const result = useAssessmentStore((state) => state.result)
  if (!result) return <Navigate to="/dashboard" replace />
  return <main className="app-bg grid min-h-[calc(100vh-64px)] place-items-center p-4"><section className="panel w-full max-w-2xl p-6 sm:p-9"><p className="eyebrow">Assessment result</p><h1 className="mt-2 text-3xl font-extrabold">{titleCase(result.game)}</h1><p className="mt-2 text-slate-400">{titleCase(result.difficulty)} · {titleCase(result.endReason)}</p><div className="my-8 grid gap-4 sm:grid-cols-3">{[[Award, 'Score', `${result.score}/10`], [Grid2x2Check, 'Completion', `${Math.round(result.completionPercentage)}%`], [Clock3, 'Time', formatTime(result.elapsedSeconds)]].map(([Icon, label, value]) => <article key={String(label)} className="border border-line bg-surface p-4" style={{ borderRadius: 8 }}><Icon size={20} className="text-accent-bright" /><p className="mt-4 text-xs font-bold uppercase text-slate-500">{String(label)}</p><p className="mt-1 text-xl font-extrabold">{String(value)}</p></article>)}</div><Button className="w-full" onClick={() => navigate('/dashboard')}>Return to dashboard</Button></section></main>
}
