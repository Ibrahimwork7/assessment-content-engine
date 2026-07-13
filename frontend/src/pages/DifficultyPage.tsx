import { ChevronLeft } from 'lucide-react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Button } from '../components/Button'
import { PageHeader } from '../components/PageHeader'
import { useAssessmentStore } from '../store/assessmentStore'
import type { Difficulty } from '../types'
import { titleCase } from '../utils/format'

const levels: { id: Difficulty; label: string }[] = [{ id: 'easy', label: 'Easy' }, { id: 'medium', label: 'Medium' }, { id: 'hard', label: 'Hard' }, { id: 'expert', label: 'Expert' }]

export function DifficultyPage() {
  const navigate = useNavigate(); const game = useAssessmentStore((state) => state.game); const select = useAssessmentStore((state) => state.selectDifficulty)
  if (!game) return <Navigate to="/games" replace />
  return <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8"><PageHeader eyebrow={titleCase(game)} title="Select difficulty" /><section className="grid gap-4 sm:grid-cols-2">{levels.map(({ id, label }) => <button key={id} onClick={() => { select(id); navigate('/games/rules') }} className="panel flex min-h-28 items-center justify-between p-5 text-left transition hover:border-accent"><span className="text-lg font-extrabold">{label}</span><span className="text-sm font-bold text-accent-bright">Select</span></button>)}</section><Button className="mt-6" variant="secondary" icon={<ChevronLeft size={18} />} onClick={() => navigate('/games')}>Back</Button></main>
}
