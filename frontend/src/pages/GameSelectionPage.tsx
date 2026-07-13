import { Grid3X3, Hash, Search } from 'lucide-react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { useAssessmentStore } from '../store/assessmentStore'
import type { GameName } from '../types'

const games = [
  { id: 'sudoku' as const, name: 'Sudoku', detail: 'Number logic grid', icon: Hash, color: 'text-blue-300' },
  { id: 'crossword' as const, name: 'Crossword', detail: 'Clue-based word puzzle', icon: Grid3X3, color: 'text-amber-300' },
  { id: 'word-search' as const, name: 'Word Search', detail: 'Find hidden words', icon: Search, color: 'text-emerald-300' },
]

export function GameSelectionPage() {
  const navigate = useNavigate(); const select = useAssessmentStore((state) => state.selectGame)
  const choose = (game: GameName) => { select(game); navigate('/games/difficulty') }
  return <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8"><PageHeader eyebrow="Game library" title="Select game" subtitle="Choose one assessment type." /><section className="grid gap-5 md:grid-cols-3">{games.map(({ id, name, detail, icon: Icon, color }, index) => <motion.button key={id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.06 }} onClick={() => choose(id)} className="panel group min-h-52 p-6 text-left transition hover:-translate-y-1 hover:border-slate-500"><Icon size={34} className={color} /><h2 className="mt-9 text-xl font-extrabold">{name}</h2><p className="mt-2 text-sm text-slate-400">{detail}</p></motion.button>)}</section></main>
}
