import { create } from 'zustand'

interface TimerState {
  seconds: number
  running: boolean
  start: () => void
  pause: () => void
  tick: () => void
  reset: () => void
}

export const useTimerStore = create<TimerState>((set) => ({
  seconds: 0, running: false,
  start: () => set({ running: true }),
  pause: () => set({ running: false }),
  tick: () => set((state) => ({ seconds: state.running ? state.seconds + 1 : state.seconds })),
  reset: () => set({ seconds: 0, running: false }),
}))
