import { useCallback, useEffect, useMemo, useState } from 'react'
import { Check } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { apiClient, apiErrorMessage } from '../api/client'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { GameFrame } from '../components/GameFrame'
import { LoadingScreen } from '../components/LoadingScreen'
import { useAssessmentSecurity } from '../hooks/useAssessmentSecurity'
import { useFinishAssessment } from '../hooks/useFinishAssessment'
import { useTimer } from '../hooks/useTimer'
import { useAssessmentStore } from '../store/assessmentStore'
import { useGameStore } from '../store/gameStore'
import type { WordPlacement, WordSearchPuzzle } from '../types'

type Cell = [number, number]
const key = ([row, col]: Cell) => `${row}-${col}`
const cellsFor = (word: WordPlacement): Cell[] => Array.from({ length: word.word.length }, (_, index) => [word.row + word.d_row * index, word.col + word.d_col * index])

function lineBetween(start: Cell, end: Cell): Cell[] {
  const rowDelta = end[0] - start[0]; const colDelta = end[1] - start[1]
  if (rowDelta !== 0 && colDelta !== 0 && Math.abs(rowDelta) !== Math.abs(colDelta)) return [start]
  const length = Math.max(Math.abs(rowDelta), Math.abs(colDelta)); const dr = Math.sign(rowDelta); const dc = Math.sign(colDelta)
  return Array.from({ length: length + 1 }, (_, index) => [start[0] + dr * index, start[1] + dc * index])
}

export function WordSearchGame() {
  const { game, difficulty, sessionId } = useAssessmentStore(); const timer = useTimer(); const finish = useFinishAssessment(); const setAnswers = useGameStore((state) => state.setAnswers)
  const [puzzle, setPuzzle] = useState<WordSearchPuzzle | null>(null); const [found, setFound] = useState<string[]>([]); const [start, setStart] = useState<Cell | null>(null); const [selection, setSelection] = useState<Cell[]>([])
  const [loading, setLoading] = useState(true); const [error, setError] = useState<string | null>(null); const [confirm, setConfirm] = useState(false)
  useEffect(() => { if (!difficulty) return; apiClient.nextWordSearch(difficulty).then((data) => setPuzzle(data.puzzle)).catch((e: unknown) => setError(apiErrorMessage(e))).finally(() => setLoading(false)) }, [difficulty])
  useEffect(() => setAnswers({ found }), [found, setAnswers])
  const foundCells = useMemo(() => new Set(puzzle?.words.filter((word) => found.includes(word.word)).flatMap(cellsFor).map(key) ?? []), [found, puzzle])
  const submit = useCallback((reason = 'submitted') => { const total = puzzle?.words.length ?? 0; void finish({ answers: { found }, correct: found.length, total, reason, completed: total > 0 && found.length === total }) }, [finish, found, puzzle])
  useAssessmentSecurity(Boolean(puzzle), (reason) => submit(`security_${reason}`))
  const release = () => {
    if (!puzzle) return
    const selectedKeys = selection.map(key); const reversed = [...selectedKeys].reverse()
    const match = puzzle.words.find((word) => { const cells = cellsFor(word).map(key); return cells.join('|') === selectedKeys.join('|') || cells.join('|') === reversed.join('|') })
    if (match && !found.includes(match.word)) setFound((items) => [...items, match.word])
    setStart(null); setSelection([])
  }
  if (game !== 'word-search' || !difficulty || !sessionId) return <Navigate to="/games" replace />
  if (loading) return <LoadingScreen />; if (error || !puzzle) return <main className="p-8 text-rose-200">{error ?? 'Puzzle unavailable.'}</main>
  const selected = new Set(selection.map(key)); const cellSize = `minmax(32px, ${Math.max(38, Math.min(56, 650 / puzzle.grid.length))}px)`
  const side = <section className="panel p-5"><h2 className="text-lg font-extrabold">Words</h2><p className="mt-1 text-sm text-slate-500">Found {found.length} of {puzzle.words.length}</p><div className="mt-5 grid gap-2 sm:grid-cols-2 xl:grid-cols-1">{puzzle.words.map((word) => <div key={word.word} className={`flex items-center justify-between border-b border-line py-2 text-sm font-semibold ${found.includes(word.word) ? 'text-emerald-300 line-through' : 'text-slate-300'}`}><span>{word.word}</span>{found.includes(word.word) && <Check size={16} />}</div>)}</div></section>
  return <><GameFrame game={game} difficulty={difficulty} seconds={timer.seconds} onFinish={() => setConfirm(true)} side={side}><div className="panel overflow-auto p-3 sm:p-5"><div className="mx-auto grid w-fit select-none gap-1 bg-[#53617b] p-1" style={{ gridTemplateColumns: `repeat(${puzzle.grid[0].length}, ${cellSize})`, borderRadius: 8 }} onPointerUp={release} onPointerLeave={() => { if (start) release() }}>{puzzle.grid.map((row, r) => row.map((letter, c) => { const coordinate: Cell = [r, c]; const cellKey = key(coordinate); return <button key={cellKey} onPointerDown={(event) => { event.preventDefault(); setStart(coordinate); setSelection([coordinate]) }} onPointerEnter={() => { if (start) setSelection(lineBetween(start, coordinate)) }} className={`aspect-square text-lg font-black text-[#07111f] sm:text-xl ${foundCells.has(cellKey) ? 'bg-[#bbf7d0]' : selected.has(cellKey) ? 'bg-[#bcd4ff]' : 'bg-[#f8fbff]'}`} style={{ borderRadius: 4 }}>{letter}</button> }))}</div></div></GameFrame><ConfirmDialog open={confirm} onCancel={() => setConfirm(false)} onConfirm={() => submit()} /></>
}
