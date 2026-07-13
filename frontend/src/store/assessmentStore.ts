import { create } from 'zustand'
import type { AssessmentResult, Difficulty, GameName } from '../types'

interface AssessmentState {
  game: GameName | null
  difficulty: Difficulty | null
  sessionId: string | null
  result: AssessmentResult | null
  selectGame: (game: GameName) => void
  selectDifficulty: (difficulty: Difficulty) => void
  start: () => string
  finish: (result: AssessmentResult) => void
  reset: () => void
}

export const useAssessmentStore = create<AssessmentState>((set) => ({
  game: null, difficulty: null, sessionId: null, result: null,
  selectGame: (game) => set({ game, difficulty: null, result: null }),
  selectDifficulty: (difficulty) => set({ difficulty }),
  start: () => {
    const sessionId = crypto.randomUUID()
    set({ sessionId, result: null })
    return sessionId
  },
  finish: (result) => set({ result, sessionId: null }),
  reset: () => set({ game: null, difficulty: null, sessionId: null, result: null }),
}))
