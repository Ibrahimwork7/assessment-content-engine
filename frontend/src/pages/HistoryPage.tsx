import { useEffect, useState } from 'react'
import { apiClient, apiErrorMessage } from '../api/client'
import { LoadingScreen } from '../components/LoadingScreen'
import { PageHeader } from '../components/PageHeader'
import type { AssessmentSession } from '../types'
import { formatTime, titleCase } from '../utils/format'

export function HistoryPage() {
  const [rows, setRows] = useState<AssessmentSession[]>([]); const [loading, setLoading] = useState(true); const [error, setError] = useState<string | null>(null)
  useEffect(() => { apiClient.history().then(setRows).catch((e: unknown) => setError(apiErrorMessage(e))).finally(() => setLoading(false)) }, [])
  if (loading) return <LoadingScreen label="Loading history" />
  return <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8"><PageHeader eyebrow="Results" title="Assessment history" />{error && <p className="panel p-5 text-rose-200">{error}</p>}{!error && rows.length === 0 && <p className="panel p-8 text-slate-400">No assessments recorded yet.</p>}<div className="space-y-3">{rows.map((row) => <article key={row.id} className="panel grid gap-3 p-5 sm:grid-cols-[1fr_auto_auto_auto] sm:items-center"><div><h2 className="font-extrabold">{titleCase(row.game)}</h2><p className="text-sm text-slate-500">{titleCase(row.difficulty)}</p></div><span className="text-sm text-slate-300">{row.score}/10</span><span className="text-sm text-slate-300">{Math.round(row.completionPercentage)}%</span><span className="text-sm text-slate-400">{formatTime(row.elapsedSeconds)}</span></article>)}</div></main>
}
