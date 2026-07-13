import { create } from 'zustand'

interface GameState {
  answers: unknown
  mistakes: number
  setAnswers: (answers: unknown) => void
  addMistake: () => void
  reset: () => void
}

export const useGameStore = create<GameState>((set) => ({
  answers: null, mistakes: 0,
  setAnswers: (answers) => set({ answers }),
  addMistake: () => set((state) => ({ mistakes: state.mistakes + 1 })),
  reset: () => set({ answers: null, mistakes: 0 }),
}))
