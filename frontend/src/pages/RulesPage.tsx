import { ArrowRight, ChevronLeft } from 'lucide-react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Button } from '../components/Button'
import { PageHeader } from '../components/PageHeader'
import { useAssessmentStore } from '../store/assessmentStore'
import { useGameStore } from '../store/gameStore'
import { titleCase } from '../utils/format'

const rules = {
  sudoku: ['Fill every empty cell.', 'Each row must contain 1-9.', 'Each column must contain 1-9.', 'Each 3x3 box must contain 1-9.', 'Notes mode is available.', 'Leaving the game ends the attempt.'],
  'word-search': ['Drag across letters in a straight line.', 'Words may be horizontal, vertical, or diagonal.', 'Found words remain highlighted.', 'Leaving the game ends the attempt.'],
  crossword: ['Select a clue, then type one letter in each cell.', 'Across and Down answers share intersecting letters.', 'Use the clue list to switch direction.', 'Leaving the game ends the attempt.'],
}

export function RulesPage() {
  const navigate = useNavigate(); const { game, difficulty, start } = useAssessmentStore(); const resetGame = useGameStore((state) => state.reset)
  if (!game || !difficulty) return <Navigate to="/games" replace />
  const enter = () => { resetGame(); start(); navigate(`/games/${game}`) }
  return <main className="mx-auto max-w-3xl px-4 py-10 sm:px-6"><PageHeader eyebrow={titleCase(difficulty)} title={`${titleCase(game)} rules`} /><section className="panel p-6 sm:p-8"><ul className="space-y-4">{rules[game].map((rule) => <li key={rule} className="flex gap-3 text-slate-300"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />{rule}</li>)}</ul></section><div className="mt-6 flex gap-3"><Button variant="secondary" icon={<ChevronLeft size={18} />} onClick={() => navigate('/games/difficulty')}>Back</Button><Button className="flex-1" icon={<ArrowRight size={18} />} onClick={enter}>Enter to start</Button></div></main>
}
