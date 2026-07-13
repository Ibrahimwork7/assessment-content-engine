import { create } from 'zustand'

interface UIState {
  navigationOpen: boolean
  setNavigationOpen: (open: boolean) => void
}

export const useUIStore = create<UIState>((set) => ({
  navigationOpen: false,
  setNavigationOpen: (navigationOpen) => set({ navigationOpen }),
}))
