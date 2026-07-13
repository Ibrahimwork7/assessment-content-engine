export type GameName = 'sudoku' | 'word-search' | 'crossword'
export type Difficulty = 'easy' | 'medium' | 'hard' | 'expert'

export interface UserProfile {
  id: string
  email: string
  fullName: string | null
}

export interface AuthSession {
  accessToken: string
  refreshToken?: string
  user: UserProfile
}

export interface SudokuPuzzle {
  grid: number[][]
}

export interface WordPlacement {
  word: string
  row: number
  col: number
  d_row: number
  d_col: number
}

export interface WordSearchPuzzle {
  grid: string[][]
  words: WordPlacement[]
}

export interface CrosswordClue {
  number: number
  direction: 'across' | 'down'
  text: string
  answer: string
  row: number
  col: number
}

export interface CrosswordPuzzle {
  rows: number
  cols: number
  clues: CrosswordClue[]
}

export interface GeneratedPuzzle<T> {
  puzzle: T
  statistics: Record<string, number | string>
  difficulty: Difficulty
}

export interface AssessmentResult {
  id: string
  game: GameName
  difficulty: Difficulty
  score: number
  completionPercentage: number
  elapsedSeconds: number
  completed: boolean
  endReason: string
  mistakes: number
}

export interface AssessmentSession extends AssessmentResult {
  startedAt: string
  endedAt: string | null
}

export interface SubmissionPayload {
  game: GameName
  difficulty: Difficulty
  puzzleId?: string
  elapsedSeconds: number
  answers: unknown
  endReason: string
  securityViolation?: string
}

export interface ProgressPayload {
  sessionId: string
  elapsedSeconds: number
  answers: unknown
}

export interface LeaderboardEntry {
  rank: number
  player: string
  score: number
}
