import { useCallback, useEffect, useMemo, useState } from 'react'
import { Eraser, Pencil, RotateCcw } from 'lucide-react'
import { Navigate } from 'react-router-dom'
import { apiClient, apiErrorMessage } from '../api/client'
import { Button } from '../components/Button'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { GameFrame } from '../components/GameFrame'
import { LoadingScreen } from '../components/LoadingScreen'
import { useAssessmentSecurity } from '../hooks/useAssessmentSecurity'
import { useFinishAssessment } from '../hooks/useFinishAssessment'
import { useTimer } from '../hooks/useTimer'
import { useAssessmentStore } from '../store/assessmentStore'
import { useGameStore } from '../store/gameStore'
import type { SudokuPuzzle } from '../types'
import { solveSudoku } from '../utils/sudoku'

type Cell = [number, number]

export function SudokuGame() {
  const { game, difficulty, sessionId } = useAssessmentStore(); const timer = useTimer(); const finish = useFinishAssessment()
  const setAnswers = useGameStore((state) => state.setAnswers); const [puzzle, setPuzzle] = useState<SudokuPuzzle | null>(null); const [grid, setGrid] = useState<number[][]>([])
  const [notes, setNotes] = useState<Record<string, number[]>>({}); const [selected, setSelected] = useState<Cell>([0, 0]); const [noteMode, setNoteMode] = useState(false); const [history, setHistory] = useState<{ grid: number[][]; notes: Record<string, number[]> }[]>([])
  const [loading, setLoading] = useState(true); const [error, setError] = useState<string | null>(null); const [confirm, setConfirm] = useState(false)
  const solution = useMemo(() => puzzle ? solveSudoku(puzzle.grid) : null, [puzzle])
  useEffect(() => { if (!difficulty) return; apiClient.nextSudoku(difficulty).then((data) => { setPuzzle(data.puzzle); setGrid(data.puzzle.grid.map((row) => [...row])) }).catch((e: unknown) => setError(apiErrorMessage(e))).finally(() => setLoading(false)) }, [difficulty])
  useEffect(() => { if (grid.length) setAnswers({ grid, notes }) }, [grid, notes, setAnswers])
  const submit = useCallback((reason = 'submitted') => {
    const editable = puzzle ? puzzle.grid.flat().filter((value) => value === 0).length : 0
    const correct = solution ? grid.flatMap((row, r) => row.map((value, c) => puzzle?.grid[r][c] === 0 && value === solution[r][c])).filter(Boolean).length : 0
    void finish({ answers: { grid, notes }, correct, total: editable, reason, completed: editable > 0 && correct === editable })
  }, [finish, grid, notes, puzzle, solution])
  useAssessmentSecurity(Boolean(puzzle), (reason) => submit(`security_${reason}`))
  const enter = useCallback((value: number) => {
    const [row, col] = selected; if (!puzzle || puzzle.grid[row][col] !== 0) return
    setHistory((items) => [...items, { grid: grid.map((line) => [...line]), notes: structuredClone(notes) }])
    if (noteMode) { const key = `${row}-${col}`; setNotes((current) => ({ ...current, [key]: current[key]?.includes(value) ? current[key].filter((item) => item !== value) : [...(current[key] ?? []), value].sort() })); return }
    setGrid((current) => current.map((line, r) => line.map((cell, c) => r === row && c === col ? value : cell)))
    setNotes((current) => { const next = { ...current }; delete next[`${row}-${col}`]; if (solution?.[row][col] === value) Object.keys(next).forEach((key) => { const [r, c] = key.split('-').map(Number); if (r === row || c === col || (Math.floor(r / 3) === Math.floor(row / 3) && Math.floor(c / 3) === Math.floor(col / 3))) next[key] = next[key].filter((item) => item !== value) }); return next })
  }, [grid, noteMode, notes, puzzle, selected, solution])
  const erase = useCallback(() => { const [row, col] = selected; if (!puzzle || puzzle.grid[row][col] !== 0) return; setGrid((current) => current.map((line, r) => line.map((cell, c) => r === row && c === col ? 0 : cell))); setNotes((current) => ({ ...current, [`${row}-${col}`]: [] })) }, [puzzle, selected])
  useEffect(() => { const keydown = (event: KeyboardEvent) => { const moves: Record<string, Cell> = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }; if (moves[event.key]) { event.preventDefault(); setSelected(([r, c]) => [Math.max(0, Math.min(8, r + moves[event.key][0])), Math.max(0, Math.min(8, c + moves[event.key][1]))]); return } if (/^[1-9]$/.test(event.key)) enter(Number(event.key)); else if (event.key === 'Backspace' || event.key === 'Delete') erase() }; window.addEventListener('keydown', keydown); return () => window.removeEventListener('keydown', keydown) }, [enter, erase])
  if (game !== 'sudoku' || !difficulty || !sessionId) return <Navigate to="/games" replace />
  if (loading) return <LoadingScreen />; if (error || !puzzle) return <main className="p-8 text-rose-200">{error ?? 'Puzzle unavailable.'}</main>
  const selectedValue = grid[selected[0]][selected[1]]
  return <><GameFrame game={game} difficulty={difficulty} seconds={timer.seconds} onFinish={() => setConfirm(true)}><div className="grid gap-6 xl:grid-cols-[minmax(420px,650px)_minmax(280px,1fr)]"><div className="mx-auto grid aspect-square w-full max-w-[650px] grid-cols-9 overflow-hidden border-2 border-[#2f4668] bg-[#2f4668]">{grid.map((row, r) => row.map((value, c) => { const fixed = puzzle.grid[r][c] !== 0; const related = selected[0] === r || selected[1] === c || (Math.floor(selected[0] / 3) === Math.floor(r / 3) && Math.floor(selected[1] / 3) === Math.floor(c / 3)); const active = selected[0] === r && selected[1] === c; const match = selectedValue > 0 && selectedValue === value; return <button key={`${r}-${c}`} onClick={() => setSelected([r, c])} className={`relative aspect-square border border-[#bdc8d8] text-[clamp(16px,3vw,30px)] font-black text-[#07111f] ${(c + 1) % 3 === 0 && c < 8 ? 'border-r-[3px] border-r-[#2f4668]' : ''} ${(r + 1) % 3 === 0 && r < 8 ? 'border-b-[3px] border-b-[#2f4668]' : ''} ${active ? 'bg-[#b9dcff] outline outline-2 outline-[#2d5dbd]' : match ? 'bg-[#c9ddff]' : related ? 'bg-[#e7f0fb]' : fixed ? 'bg-[#dce8ff]' : 'bg-[#f8fbff]'}`}>{value || ''}{!value && notes[`${r}-${c}`]?.length ? <span className="absolute inset-1 grid grid-cols-3 text-[9px] font-bold text-[#5b7099]">{Array.from({ length: 9 }, (_, i) => <span key={i}>{notes[`${r}-${c}`]?.includes(i + 1) ? i + 1 : ''}</span>)}</span> : null}</button> }))}</div><aside className="flex flex-col justify-center gap-5"><div className="grid grid-cols-3 gap-3">{Array.from({ length: 9 }, (_, i) => <button key={i} onClick={() => enter(i + 1)} className="aspect-square bg-[#e9eef6] text-2xl font-medium text-[#2d5dbd] hover:bg-[#dbe7fb]" style={{ borderRadius: 6 }}>{i + 1}</button>)}</div><div className="grid grid-cols-3 gap-3"><Button variant={noteMode ? 'primary' : 'secondary'} icon={<Pencil size={18} />} onClick={() => setNoteMode(!noteMode)}>Notes</Button><Button variant="secondary" icon={<Eraser size={18} />} onClick={erase}>Erase</Button><Button variant="secondary" icon={<RotateCcw size={18} />} disabled={!history.length} onClick={() => { const previous = history.at(-1); if (previous) { setGrid(previous.grid); setNotes(previous.notes); setHistory((items) => items.slice(0, -1)) } }}>Undo</Button></div></aside></div></GameFrame><ConfirmDialog open={confirm} onCancel={() => setConfirm(false)} onConfirm={() => submit()} /></>
}
