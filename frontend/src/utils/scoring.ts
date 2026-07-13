import type { Difficulty, GameName } from '../types'

const benchmarks: Record<GameName, Record<Difficulty, number>> = {
  sudoku: { easy: 120, medium: 240, hard: 420, expert: 600 },
  'word-search': { easy: 180, medium: 300, hard: 420, expert: 600 },
  crossword: { easy: 300, medium: 480, hard: 720, expert: 900 },
}

export function calculateScore(game: GameName, difficulty: Difficulty, correct: number, total: number, seconds: number): number {
  if (correct <= 0 || total <= 0) return 0
  const accuracy = Math.min(correct / total, 1)
  const timeRatio = Math.min(benchmarks[game][difficulty] / Math.max(seconds, 1), 1)
  return Math.max(0, Math.min(10, Math.round(accuracy * 7 + accuracy * timeRatio * 3)))
}
